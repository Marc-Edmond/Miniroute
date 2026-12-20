// MiniRoute - installation PWA (bouton personnalisé + Service Worker)
(function () {
  // 1. Enregistrer le Service Worker
  if ('serviceWorker' in navigator) {
    window.addEventListener('load', () => {
      navigator.serviceWorker.register('/sw.js')
        .then(() => console.log('Service Worker MiniRoute actif'))
        .catch(err => console.error('Erreur Service Worker :', err));
    });
  }

  let evenementInstallation = null;

  // 2. On crée le bouton nous-même : une seule ligne à ajouter dans les pages.
  const btn = document.createElement('button');
  btn.id = 'btn-installer-pwa';
  btn.type = 'button';
  btn.className = 'btn-pwa';
  btn.textContent = '📲 Installer MiniRoute';
  btn.setAttribute('aria-label', 'Installer MiniRoute sur cet appareil');
  btn.style.display = 'none';
  document.body.appendChild(btn);

  // 3. Le navigateur nous donne l'événement quand l'app devient installable
  window.addEventListener('beforeinstallprompt', (e) => {
    e.preventDefault(); // pas de bannière automatique
    evenementInstallation = e;
    btn.style.display = 'inline-flex';
  });

  btn.addEventListener('click', async () => {
    if (!evenementInstallation) return;

    evenementInstallation.prompt();
    const choix = await evenementInstallation.userChoice;

    if (choix.outcome === 'accepted') {
      console.log('MiniRoute a été installée !');
    }

    evenementInstallation = null;
    btn.style.display = 'none';
  });

  // 4. Si l'app vient d'être installée, on cache le bouton
  window.addEventListener('appinstalled', () => {
    evenementInstallation = null;
    btn.style.display = 'none';
  });
})();
