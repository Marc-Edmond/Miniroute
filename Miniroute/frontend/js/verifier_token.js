const API_BASE_URL = "https://miniroute.onrender.com";

async function verification() {
    const token_actuele = sessionStorage.getItem('token_user');

    if (!token_actuele) {
        window.location.href = "connexion.html";
        return;
    }

    try {
        const reponse = await fetch(`${API_BASE_URL}/MiniRoute/demande-token`, {
            method: "GET",
            headers: {
                'Authorization': `Bearer ${token_actuele}`
            }
        });

        const resultat = await reponse.json();
        const code = resultat.code;

        if (code === "erreur") {
            if (resultat.message === "Token manquant" || resultat.message === "Session fermée, veuillez vous reconnecter") {
                sessionStorage.removeItem('token_user');
                window.location.href = "connexion.html";
                return;
            }

            if (resultat.message === "Token invalide") {
                sessionStorage.removeItem('token_user');
                window.location.href = "connexion.html";
                return;
            }

            if (resultat.message === "sa vas expirer dans 2min") {
                // le backend renvoie le token (propre) dans donnees
                const tokenPourRenouveler = resultat.donnees || token_actuele;

                const demande = await fetch(`${API_BASE_URL}/MiniRoute/renouveler-token`, {
                    method: "POST",
                    headers: { 'Authorization': `Bearer ${tokenPourRenouveler}` }
                });

                const retoure = await demande.json();

                if (retoure.code === "ok" && retoure.succes) {
                    sessionStorage.setItem('token_user', retoure.donnees);
                } else {
                    sessionStorage.removeItem('token_user');
                    window.location.href = "connexion.html";
                }
            }
        }
    } catch (e) {
        console.error("Erreur verification token:", e);
    }
}

// Vérifie le token au chargement de la page
verification();
