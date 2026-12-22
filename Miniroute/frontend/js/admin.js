const API_BASE_URL = "https://miniroute.onrender.com";

document.addEventListener('DOMContentLoaded',async ()=>{
    let token =sessionStorage.getItem('token_user')
    let  tbody = document.getElementById('tableau-demandes');
    let msgInfo = document.getElementById('message-info');    

    if (! token) {
        window.location.href="connexion.html"
        return
    }
try{
    let reponse = await fetch(`${API_BASE_URL}/MiniRoute/demande/inscription`,{
        method:"GET",
        headers:{'Authorization': `Bearer ${token}`}
    })

    let resultat=await reponse.json()
    let code=resultat.code
    let message=resultat.message
    let donnees=resultat.donnees

    if (code == "erreur") {
        msgInfo.textContent=message
        if (reponse.status === 401 || reponse.status === 403) {
            setTimeout(() => window.location.href = 'connexion.html', 1500);
        }
        return;
    }else{
        if (message == "aucune demande de validation") {
            msgInfo.textContent=message
        }else if (message == "liste des demandes") {
        donnees.forEach(user => {
            const tr = document.createElement('tr');
            tr.id = `user-row-${user.id}`;
            tr.innerHTML = `
                <td>${user.nom}</td>
                <td>${user.prenom}</td>
                <td>${user.email}</td>
                <td>${user.role}</td>
                <td>
                    <button onclick="validerUtilisateur(${user.id})">Valider</button>
                    <button onclick="supprimerUtilisateur(${user.id})">Supprimer</button>
                </td>
            `;
            tbody.appendChild(tr);
        });            
        }
    }


}
catch{
    msgInfo.textContent = "Impossible de contacter le serveur.";
}

})


async function validerUtilisateur(id_user){
    let token =sessionStorage.getItem('token_user')
    const msgInfo = document.getElementById('message-info');
    try {

        let reponse = await fetch(`${API_BASE_URL}/MiniRoute/update/user/${id_user}`, {
            method: 'PUT',
            headers: {
                'Authorization': `Bearer ${token}`
            }
        });

        let resultat = await reponse.json()
        let code=resultat.code
        let message=resultat.message
        let donnees=resultat.donnees
        if (code == "erreur") {
            msgInfo.textContent=message
            if (reponse.status === 401 || reponse.status === 403) {
                setTimeout(() => window.location.href = 'connexion.html', 1500);
            }
            return;
        } else if (code =="ok") {
            const ligne = document.getElementById(`user-row-${id_user}`);
            if (ligne) ligne.remove();
            msgInfo.textContent = resultat.message;            
        }       
        
    } catch (erreur) {
        console.error("Erreur réseau :", erreur);
    }        
}

async function supprimerUtilisateur(id_user) {
    // Sécurité anti-clic accidentel
    if (!confirm("Voulez-vous vraiment supprimer cet utilisateur ?")) {
        return;
    }

    let token = sessionStorage.getItem('token_user');
    const msgInfo = document.getElementById('message-info');

    try {
        let reponse = await fetch(`${API_BASE_URL}/MiniRoute/delete/user/${id_user}`, {
            method: 'DELETE',
            headers: {
                'Authorization': `Bearer ${token}`
            }
        });

        let resultat = await reponse.json();
        let code = resultat.code;
        let message = resultat.message;

        if (code == "erreur") {
            msgInfo.textContent = message;
            if (reponse.status === 401 || reponse.status === 403) {
                setTimeout(() => window.location.href = 'connexion.html', 1500);
            }
            return;
        } else if (code == "ok") {
            const ligne = document.getElementById(`user-row-${id_user}`);
            if (ligne) ligne.remove();
            msgInfo.textContent = message;
        }

    } catch (erreur) {
        console.error("Erreur réseau :", erreur);
        msgInfo.textContent = "Impossible de contacter le serveur.";
    }
}
