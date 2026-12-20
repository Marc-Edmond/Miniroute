// MiniRoute - Service Worker (PWA)
// À chaque modification des fichiers statiques, changer le numéro de version.
const CACHE_NAME = 'miniroute-v3';

const FICHIERS_STATIQUES = [
    
    '/',
    '/connexion.html',
    '/apropos.html',
    '/style.css',
    '/manifest.json',
    '/js/qrcode.min.js',
    '/js/jspdf.umd.min.js',
    '/js/ui.js',
    '/js/app.js'
];

self.addEventListener('install', (e) => {
    e.waitUntil(
        caches.open(CACHE_NAME)
            .then(cache => cache.addAll(FICHIERS_STATIQUES))
            .then(() => self.skipWaiting())
    );
});

self.addEventListener('activate', (e) => {
    e.waitUntil(
        caches.keys()
            .then(cles => Promise.all(
                cles.filter(cle => cle !== CACHE_NAME).map(cle => caches.delete(cle))
            ))
            .then(() => self.clients.claim(
                
            ))
    );
});

self.addEventListener('fetch', (e) => {
    // Réseau d'abord, cache en secours (mode hors ligne)
    // On ne touche jamais aux appels Flask (/MiniRoute/) ni aux autres domaines.
    const url = new URL(e.request.url);
    if (e.request.method !== 'GET' ||
        url.origin !== self.location.origin ||
        url.pathname.startsWith('/MiniRoute/')) {
        return;
    }

    e.respondWith(
        fetch(e.request)
            .then(reponse => {
                const copie = reponse.clone();
                caches.open(CACHE_NAME).then(cache => cache.put(e.request, copie));
                return reponse;
            })
            .catch(() => caches.match(e.request))
    );
});
