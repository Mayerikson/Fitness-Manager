import os
import json
import unittest
from unittest.mock import patch

from fitness_manager.local_llm import ask_local_model


class LocalLlmTests(unittest.TestCase):
    def test_missing_local_configuration_is_rejected(self):
        with patch.dict(os.environ, {}, clear=True):
            with self.assertRaisesRegex(RuntimeError, 'Modelo local nao configurado'):
                ask_local_model('Como estou evoluindo?')

    def test_remote_endpoint_is_rejected(self):
        env = {
            'FITNESS_MANAGER_LOCAL_LLM_URL': 'https://example.com/v1',
            'FITNESS_MANAGER_LOCAL_LLM_MODEL': 'model',
        }
        with patch.dict(os.environ, env, clear=True):
            with self.assertRaisesRegex(RuntimeError, 'somente endpoints locais|endpoint local'):
                ask_local_model('Como estou evoluindo?')

    def test_endpoint_credentials_are_rejected(self):
        env = {
            'FITNESS_MANAGER_LOCAL_LLM_URL': 'http://user:pass@127.0.0.1:11434/v1',
            'FITNESS_MANAGER_LOCAL_LLM_MODEL': 'model',
        }
        with patch.dict(os.environ, env, clear=True):
            with self.assertRaises(RuntimeError):
                ask_local_model('Como estou evoluindo?')


    def test_question_limit_is_rejected_before_network(self):
        env = {
            'FITNESS_MANAGER_LOCAL_LLM_URL': 'http://127.0.0.1:11434/v1',
            'FITNESS_MANAGER_LOCAL_LLM_MODEL': 'test-model',
        }
        with patch.dict(os.environ, env, clear=True), patch('fitness_manager.local_llm.urllib.request.urlopen') as call:
            with self.assertRaisesRegex(RuntimeError, 'limite de 3000 caracteres'):
                ask_local_model('x' * 3001)
            call.assert_not_called()

    def test_local_model_timeout_and_output_budget_are_bounded(self):
        env = {
            'FITNESS_MANAGER_LOCAL_LLM_URL': 'http://127.0.0.1:11434/v1',
            'FITNESS_MANAGER_LOCAL_LLM_MODEL': 'test-model',
            'FITNESS_MANAGER_LOCAL_LLM_TIMEOUT_SECONDS': '30',
            'FITNESS_MANAGER_LOCAL_LLM_MAX_TOKENS': '256',
        }
        class FakeResponse:
            def __enter__(self):
                return self
            def __exit__(self, *args):
                return False
            def read(self, size=-1):
                return json.dumps({'choices': [{'message': {'content': 'resposta de teste'}}]}).encode()
        with patch.dict(os.environ, env, clear=True), patch(
            'fitness_manager.local_llm.urllib.request.urlopen', return_value=FakeResponse()
        ) as call:
            result = ask_local_model('Como estou evoluindo?', 'contexto local')
        self.assertEqual(result, 'resposta de teste')
        self.assertEqual(call.call_args.kwargs['timeout'], 30)
        request = call.call_args.args[0]
        payload = json.loads(request.data.decode())
        self.assertEqual(payload['max_tokens'], 256)

    def test_invalid_local_model_limits_are_rejected(self):
        env = {
            'FITNESS_MANAGER_LOCAL_LLM_URL': 'http://127.0.0.1:11434/v1',
            'FITNESS_MANAGER_LOCAL_LLM_MODEL': 'test-model',
            'FITNESS_MANAGER_LOCAL_LLM_TIMEOUT_SECONDS': '999',
        }
        with patch.dict(os.environ, env, clear=True):
            with self.assertRaisesRegex(RuntimeError, 'deve estar entre 5 e 120'):
                ask_local_model('Como estou evoluindo?')



    def test_oversized_local_model_response_is_rejected(self):
        env = {
            'FITNESS_MANAGER_LOCAL_LLM_URL': 'http://127.0.0.1:11434/v1',
            'FITNESS_MANAGER_LOCAL_LLM_MODEL': 'test-model',
        }
        class OversizedResponse:
            def __enter__(self):
                return self
            def __exit__(self, *args):
                return False
            def read(self, size=-1):
                return b"x" * size
        with patch.dict(os.environ, env, clear=True), patch(
            'fitness_manager.local_llm.urllib.request.urlopen', return_value=OversizedResponse()
        ):
            with self.assertRaisesRegex(RuntimeError, '64 KB'):
                ask_local_model('Como estou evoluindo?')



if __name__ == '__main__':
    unittest.main()
