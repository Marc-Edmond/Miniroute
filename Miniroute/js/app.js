// MiniRoute - navbar dynamique (une seule source pour les pages publiques)
// Ce script doit être chargé AVANT ui.js : il crée les liens, ui.js gère
// ensuite le menu mobile, le lien actif et le clic sur "Se déconnecter".
document.addEventListener('DOMContentLoaded', () => {
  const nav = document.querySelector('.nav-links') || document.getElementById('nav_links');
  if (!nav) return;

  const token = sessionStorage.getItem('token_user');

  if (!token) {
    // Visiteur : seulement les liens publics
    nav.innerHTML = `
      <a class="nav-link" data-page="qr_code.html" href="qr_code.html">QR Code</a>
      <a class="nav-link" data-page="apropos.html" href="apropos.html">À propos</a>
      <a class="nav-link" data-page="connexion.html" data-auth="guest" href="connexion.html">Connexion</a>
      <a class="nav-link nav-cta" data-page="inscription.html" data-auth="guest" href="inscription.html">Créer un compte</a>
    `;
  } else {
    // Connecté : on garde les liens publics + les liens utilisateur
    nav.innerHTML = `
      <a class="nav-link" data-page="qr_code.html" href="qr_code.html">QR Code</a>
      <a class="nav-link" data-page="apropos.html" href="apropos.html">À propos</a>
      <a class="nav-link" data-page="accueil.html" href="accueil.html">Mes liens</a>
      <a class="nav-link" data-page="creer_lien.html" href="creer_lien.html">Nouveau lien</a>
      <a class="nav-link" data-page="admin_demandes.html" href="admin_demandes.html">Admin</a>

      <button class="nav-link nav-logout" id="nav-logout" type="button">Se déconnecter</button>
    `;
  }
});
