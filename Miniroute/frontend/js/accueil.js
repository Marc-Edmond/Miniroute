const API_BASE_URL = "https://miniroute.onrender.com";

document.addEventListener('DOMContentLoaded',async()=>{
    let token =sessionStorage.getItem('token_user')
    let  tbody = document.getElementById('liste-mes-liens');
    let msgInfo = document.getElementById('message-info');  

    if (! token) {
        window.location.href="connexion.html"
        return
    }
let message_succes_connect = sessionStorage.getItem('message_succes_connect')

if (message_succes_connect) {
    let para=document.createElement('p')
    para.textContent=message_succes_connect
    document.getElementById('message-info').appendChild(para)
    sessionStorage.removeItem('message_succes_connect')
}

    try {
        let reponse = await fetch(`${API_BASE_URL}/MiniRoute/accueil`, {
            method: 'GET',
            headers: {
                'Authorization': `Bearer ${token}`
            }
        });

        let resultat = await reponse.json()
        let code=resultat.code
        let message=resultat.message
        let donnees=resultat.donnees
    if (code == "erreur") {
        document.getElementById('message-info').textContent=message
        if (reponse.status === 401 || reponse.status === 403) {
            setTimeout(() => window.location.href = 'connexion.html', 1500);
        }
        return;
    }else{

        if(message == "aucune lien créer") {
            document.getElementById('message-info').textContent=message
        }else if (message == "liste de vos liens") {
          donnees.forEach(lien => {
            const urlCourte = `${API_BASE_URL}/MiniRoute/lien/${lien.reference_lien}`;
            const tr = document.createElement('tr');
            tr.id = `lien-row-${lien.reference_lien}`;

            const boutonSupprimer = lien.statut_lien === "archive"
                ? `<button id="modifierLien_${lien.reference_lien}" style="color: #0f766e;" type="button" onclick="renouvelerLien('${lien.reference_lien}', ${lien.durer_lien})">Renouveler</button>`
                : "";

            tr.innerHTML = `
                <td><a href="${urlCourte}" target="_blank">${lien.reference_lien}</a></td>
                <td>${lien.value_lien}</td>
                <td>${lien.durer_lien} s</td>
                <td>${lien.limite_lien}</td>
                <td id="statut-${lien.reference_lien}">${lien.statut_lien}</td>
                <td>${lien.type_entrer}</td> 
                <td><button type="button" onclick="copierLien('${urlCourte}')" style="border: none">Copier</button></td>
                <td> 
                    <button type="button" onclick="modifierLien('${lien.reference_lien}', '${lien.value_lien}')">Modifier</button>
                    <button type="button" onclick="supprimerLien('${lien.reference_lien}')">Supprimer</button>
                    ${boutonSupprimer}
                </td>
            `;
            tbody.appendChild(tr);            
          });  
        }
    }
    } catch (erreur) {
        console.error("Erreur réseau :", erreur);
        document.getElementById('message-info').textContent = "Impossible de contacter le serveur.";
    }

})

function copierLien(params) {
    // Le bouton reçoit un chemin du type /MiniRoute/lien/xxx : on copie l'URL complète.
    const lienComplet = params.startsWith('http') ? params : `${API_BASE_URL}${params}`;
    navigator.clipboard.writeText(lienComplet);
}

async function supprimerLien(code) {
    if (!confirm(`Supprimer définitivement le lien ${code} ?`)) return;
    
    const token = sessionStorage.getItem('token_user');
    const msgInfo = document.getElementById('message-info');

    try {
        const reponse = await fetch(`${API_BASE_URL}/MiniRoute/supprimer-lien/${code}`, {
            method: 'DELETE',
            headers: { 'Authorization': `Bearer ${token}` }
        });
        const resultat = await reponse.json();

        if (!reponse.ok || resultat.code === "erreur") {
            msgInfo.textContent = resultat.message;
            if (reponse.status === 401 || reponse.status === 403) {
                setTimeout(() => window.location.href = 'connexion.html', 1500);
            }
            return;
        }

        if (resultat.code === "ok" && resultat.succes) {
            document.getElementById(`lien-row-${code}`)?.remove();
            msgInfo.textContent = resultat.message;
        }
    } catch (erreur) {
        console.error("Erreur réseau :", erreur);
        msgInfo.textContent = "Impossible de contacter le serveur.";
    }
}



async function renouvelerLien(code, dureeSecondes) {
    const token = sessionStorage.getItem('token_user');
    const msgInfo = document.getElementById('message-info');

    try {
        const reponse = await fetch(`${API_BASE_URL}/MiniRoute/renouveler-lien/${code}`, {
            method: 'PUT',
            headers: {
                'Authorization': `Bearer ${token}`,
                'Content-Type': 'application/json'
            },
            // body: JSON.stringify({ duree: dureeSecondes })
        });
        const resultat = await reponse.json();

        let code_nov = resultat.code;
        let message = resultat.message;
        let donnees = resultat.donnees;

        if (code_nov == "erreur") {
            msgInfo.textContent = message;
            if (reponse.status === 401 || reponse.status === 403) {
                setTimeout(() => window.location.href = 'connexion.html', 1500);
            }
            return;
        } else {
            const donnee = donnees.donnee; // infos du nouveau lien (backend: donnees.donnee)
            const urlCourte = `${API_BASE_URL}/MiniRoute/lien/${donnee.code}`;

            const row = document.getElementById(`lien-row-${code}`);
            row.id = `lien-row-${donnee.code}`;
            row.innerHTML = `
                <td><a href="${urlCourte}" target="_blank">${donnee.code}</a></td>
                <td>${donnee.lien}</td>
                <td>${donnee.duree} s</td>
                <td>${donnee.limite}</td>
                <td id="statut-${donnee.code}">actif</td>
                <td>${donnee.type}</td> 
                <td><button type="button" onclick="copierLien('${urlCourte}')" style="border: none">Copier</button></td>
                <td> 
                    <button type="button" onclick="modifierLien('${donnee.code}', '${donnee.lien}')">Modifier</button>
                    <button type="button" onclick="supprimerLien('${donnee.code}')">Supprimer</button>
                </td>
            `;

            const lienComplet = `${API_BASE_URL}${donnees.lien}`;

            msgInfo.innerHTML = `
                <p>${message}</p>
                <p>Votre lien sécurisé : <a href="${lienComplet}" target="_blank">${lienComplet}</a></p>
                <button type="button" id="btn-copier">Copier le lien</button>
                <br><br>
                <div id="qrcode-box"></div>
            `;

            document.getElementById('btn-copier').addEventListener('click', () => {
                navigator.clipboard.writeText(lienComplet);
                document.getElementById('btn-copier').textContent = "Lien copié !";
            });

            if (typeof QRCode !== 'undefined') {
                new QRCode(document.getElementById('qrcode-box'), {
                    text: lienComplet,
                    width: 180,
                    height: 180
                });
            }
        }
    } catch (erreur) {
        console.error("Erreur réseau :", erreur);
        msgInfo.textContent = "Impossible de contacter le serveur.";
    }
}

async function modifierLien(code, ancienneUrl) {
    // const nouvelleUrl = prompt("Entrez la nouvelle URL de destination :", ancienneUrl);
    // if (!nouvelleUrl || nouvelleUrl === ancienneUrl) return;

    const token = sessionStorage.getItem('token_user');
   try {
    const reponse = await fetch(`${API_BASE_URL}/MiniRoute/modifier-lien/${code}`, {
        method: 'GET',
        headers: {
            'Authorization': `Bearer ${token}`,
            'Content-Type': 'application/json'
        },
        // body: JSON.stringify({ nouvelle_url: nouvelleUrl })
    });
    const resultat = await reponse.json();


    let code_de=resultat.code
    let message=resultat.message
    let donnees=resultat.donnees    
    if (code_de == "erreur") {
        document.getElementById('message-info').textContent=message
        if (reponse.status === 401 || reponse.status === 403) {
            setTimeout(() => window.location.href = 'connexion.html', 1500);
        }
        return;
    }else {
        sessionStorage.setItem('modification',JSON.stringify(resultat.donnees))
        window.location.href ="modification.html"
    }
}
    catch (erreur) {
        console.error("Erreur réseau :", erreur);
        const msgInfo = document.getElementById('message-info');
        if (msgInfo) msgInfo.textContent = "Impossible de contacter le serveur.";
    }
}