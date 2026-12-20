// MiniRoute UI helpers (navbar, active link, auth-aware menu)
document.addEventListener('DOMContentLoaded', () => {
  const toggle = document.querySelector('.nav-toggle');
  const links = document.querySelector('.nav-links');

  if (toggle && links) {
    toggle.addEventListener('click', () => {
      const isOpen = links.classList.toggle('open');
      toggle.setAttribute('aria-expanded', isOpen ? 'true' : 'false');
    });
  }

  // Active link
  const current = (window.location.pathname.split('/').pop() || '').toLowerCase();
  document.querySelectorAll('.nav-link[data-page]').forEach((link) => {
    const page = (link.getAttribute('data-page') || '').toLowerCase();
    if (page && page === current) link.classList.add('active');
  });

  // Auth-aware nav items
  const token = sessionStorage.getItem('token_user');
  const isLoggedIn = !!token;
  document.querySelectorAll('[data-auth="guest"]').forEach((el) => {
    el.style.display = isLoggedIn ? 'none' : '';
  });
  document.querySelectorAll('[data-auth="user"]').forEach((el) => {
    el.style.display = isLoggedIn ? '' : 'none';
  });

  // Navbar logout button (works with existing seDeconnecter() from logout.js)
  const navLogout = document.getElementById('nav-logout');
  if (navLogout && !navLogout.dataset.logoutLier) {
    navLogout.dataset.logoutLier = '1';
    navLogout.addEventListener('click', (e) => {
      e.preventDefault();
      if (typeof seDeconnecter === 'function') {
        seDeconnecter();
      } else {
        sessionStorage.removeItem('token_user');
        window.location.href = 'connexion.html';
      }
    });
  }
});
