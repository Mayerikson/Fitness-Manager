const cachePrefix = `fitness-manager-academia:${self.registration.scope}:`;
const cacheName = `${cachePrefix}v10`;
const shell = ["./index.html", "./core.js", "./config.js", "./sync.js", "./evolution.js", "./app.js", "./style.css", "./manifest.webmanifest",
    "./nova-senha.html", "./nova-senha.js", "./icon-192.png", "./icon-512.png"];

self.addEventListener("install", (event) => {
    // A página já carregou todos os arquivos; a versão nova vale na próxima abertura.
    self.skipWaiting();
    event.waitUntil(caches.open(cacheName).then((cache) => cache.addAll(
        shell.map((path) => new Request(new URL(path, self.registration.scope), {cache: "reload"}))
    )));
});

self.addEventListener("activate", (event) => {
    event.waitUntil((async () => {
        const names = await caches.keys();
        await Promise.all(names.filter((name) => name.startsWith(cachePrefix) && name !== cacheName)
            .map((name) => caches.delete(name)));
        await self.clients.claim();
    })());
});

self.addEventListener("fetch", (event) => {
    const scope = self.registration.scope;
    const url = new URL(event.request.url);
    if (event.request.method !== "GET" || !url.href.startsWith(scope)) return;
    url.search = "";
    const path = url.href.slice(scope.length);
    const knownAsset = shell.includes(`./${path}`);
    const home = event.request.mode === "navigate" && (path === "" || path === "index.html");
    if (!knownAsset && !home) return;
    const key = new URL(home ? "./index.html" : `./${path}`, scope);
    event.respondWith(caches.open(cacheName).then(async (cache) => {
        // A configuração muda sem trocar a versão do app: tenta a rede antes da cópia offline.
        if (path === "config.js") {
            try {
                const fresh = await fetch(key, {cache: "no-cache", signal: AbortSignal.timeout(3000)});
                if (fresh.ok) {
                    await cache.put(key, fresh.clone());
                    return fresh;
                }
            } catch { /* sem rede: usa a cópia */ }
        }
        return (await cache.match(key)) || fetch(event.request);
    }));
});
