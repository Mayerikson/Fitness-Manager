"""Optional loopback-only OpenAI-compatible local model adapter."""
from __future__ import annotations

import json
import os
import urllib.error
import urllib.request
from urllib.parse import urlparse

MAX_QUESTION_CHARS = 3000
MAX_CONTEXT_CHARS = 5000
MAX_RESPONSE_CHARS = 3500
MAX_RESPONSE_BYTES = 64 * 1024


def _bounded_env_int(name: str, default: int, minimum: int, maximum: int) -> int:
    raw = os.environ.get(name, str(default)).strip()
    try:
        value = int(raw)
    except ValueError as exc:
        raise RuntimeError(f"{name} deve ser um inteiro entre {minimum} e {maximum}.") from exc
    if not minimum <= value <= maximum:
        raise RuntimeError(f"{name} deve estar entre {minimum} e {maximum}.")
    return value


def ask_local_model(question: str, context: str = "") -> str:
    question = str(question or "").strip()
    if not question:
        raise RuntimeError("Informe uma pergunta.")
    if len(question) > MAX_QUESTION_CHARS:
        raise RuntimeError(f"Pergunta acima do limite de {MAX_QUESTION_CHARS} caracteres.")
    timeout_seconds = _bounded_env_int("FITNESS_MANAGER_LOCAL_LLM_TIMEOUT_SECONDS", 90, 5, 120)
    max_tokens = _bounded_env_int("FITNESS_MANAGER_LOCAL_LLM_MAX_TOKENS", 700, 64, 1200)
    base = os.environ.get("FITNESS_MANAGER_LOCAL_LLM_URL", "").strip().rstrip("/")
    model = os.environ.get("FITNESS_MANAGER_LOCAL_LLM_MODEL", "").strip()
    if not base or not model:
        raise RuntimeError("Modelo local nao configurado. Defina FITNESS_MANAGER_LOCAL_LLM_URL e FITNESS_MANAGER_LOCAL_LLM_MODEL.")
    parsed = urlparse(base)
    if (parsed.scheme not in {"http", "https"} or parsed.hostname not in {"127.0.0.1", "localhost", "::1"}
            or parsed.username or parsed.password or parsed.query or parsed.fragment):
        raise RuntimeError("Por seguranca, use um endpoint local sem credenciais, query ou fragmento (localhost/127.0.0.1).")
    url = base if base.endswith("/chat/completions") else base + "/chat/completions"
    messages = [
        {"role": "system", "content": "Voce e um assistente de acompanhamento fitness. Diferencie fatos, estimativas e incertezas. Nao diagnostique nem altere planos sem aprovacao. Contexto local fornecido pelo usuario: " + str(context or "")[:MAX_CONTEXT_CHARS]},
        {"role": "user", "content": question},
    ]
    body = json.dumps({"model": model, "messages": messages, "temperature": 0.2, "max_tokens": max_tokens}).encode("utf-8")
    request = urllib.request.Request(url, data=body, headers={"Content-Type": "application/json"}, method="POST")
    try:
        with urllib.request.urlopen(request, timeout=timeout_seconds) as response:
            raw = response.read(MAX_RESPONSE_BYTES + 1)
            if len(raw) > MAX_RESPONSE_BYTES:
                raise RuntimeError("Resposta do modelo local acima do limite de 64 KB.")
            data = json.loads(raw.decode("utf-8"))
    except (urllib.error.URLError, TimeoutError, json.JSONDecodeError) as exc:
        raise RuntimeError("Nao foi possivel consultar o modelo local. Verifique se Ollama/LM Studio esta ativo.") from exc
    try:
        return str(data["choices"][0]["message"]["content"]).strip()[:MAX_RESPONSE_CHARS]
    except (KeyError, IndexError, TypeError) as exc:
        raise RuntimeError("Resposta inesperada do endpoint local.") from exc
