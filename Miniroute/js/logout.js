// Les pages publiques (QR Code, À propos) restent accessibles sans token.
// Seules les pages protégées renvoient vers la connexion.
document.addEventListener('DOMContentLoaded', () => {
    const token = sessionStorage.getItem('token_user');
    const page = (window.location.pathname.split('/').pop() || '').toLowerCase();
    const pagesPubliques = ['connexion.html', 'inscription.html', 'qr_code.html', 'apropos.html'];

    if (!token && !pagesPubliques.includes(page)) {
        window.location.href = "connexion.html";
    }
});

async function seDeconnecter() {
    const token = sessionStorage.getItem('token_user');
    const msgInfo = document.getElementById('message-info');

    try {
        const reponse = await fetch('/MiniRoute/deconnexion', {
            method: 'POST',            
            headers: {
                'Authorization': `Bearer ${token}`
            }
        });

        const resultat = await reponse.json(); 
        if (resultat.code === "ok") {
            sessionStorage.removeItem('token_user');
            window.location.href = "connexion.html";
        } else if (msgInfo) {
            msgInfo.textContent = resultat.message;
        }
    } catch (erreur) {
        sessionStorage.removeItem('token_user');
        window.location.href = "connexion.html";
    }
}
