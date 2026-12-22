const API_BASE_URL = "https://miniroute.onrender.com";

document.addEventListener('DOMContentLoaded', async () => {
    const token = sessionStorage.getItem('token_user');
    const selectDuree = document.getElementById('duree');
    const msgInfo = document.getElementById('message-info');

    if (!token) {
        msgInfo.textContent = "Veuillez vous connecter pour créer un lien.";
        window.location.href = "connexion.html";
        return;
    }

    try {
        const reponse = await fetch(`${API_BASE_URL}/MiniRoute/creation/lien`, {
            method: 'GET',
            headers: {
                'Authorization': `Bearer ${token}`
            }
        });

        if (reponse.status === 401) {
            sessionStorage.removeItem('token_user');
            window.location.href = "connexion.html";
            return;
        }

        const resultat = await reponse.json();

        if (resultat.succes) {
            const durees = resultat.donnees.donnee; 
            let nouveau=Object.entries(durees)
            selectDuree.innerHTML = ''; 

            nouveau.forEach(element=> {
                let option=document.createElement('option')
                option.value=element[1]
                option.textContent=element[0]
                selectDuree.appendChild(option)
            });
        } else {
            selectDuree.innerHTML = '<option value="">Impossible de charger les durées</option>';
            msgInfo.textContent = resultat.message || "Erreur lors du chargement des durées.";
        }
    } catch (erreur) {
        console.error("Erreur chargement durées :", erreur);
        selectDuree.innerHTML = '<option value="">Erreur lors du chargement des durées</option>';
        msgInfo.textContent = "Erreur lors du chargement des durées. ";
    }
});


document.getElementById('type_contenu').addEventListener('change', (e) => {
    const estFichier = e.target.value === 'fichier';
    document.getElementById('bloc-url').style.display = estFichier ? 'none' : 'block';
    document.getElementById('bloc-fichier').style.display = estFichier ? 'block' : 'none';
});



document.getElementById('form-creation-lien').addEventListener('submit', async (e) => {
    e.preventDefault();

    const token = sessionStorage.getItem('token_user');
    if (!token) {
        window.location.href = "connexion.html";
        return;
    }

    const formData = new FormData();
    const typeContenu = document.getElementById('type_contenu').value;

    formData.append('type', typeContenu);
    formData.append('duree', document.getElementById('duree').value);
    formData.append('max_clics', document.getElementById('max_clics').value);
    formData.append('code_pin', document.getElementById('code_pin').value);

    // 3. On ajoute soit le fichier réel (.files[0]), soit l'URL
    if (typeContenu === "fichier") {
        const inputFichier = document.getElementById('fichier');
        if (inputFichier.files.length === 0) {
            alert("Veuillez sélectionner un fichier.");
            return;
        }
        formData.append('fichier', inputFichier.files[0]);
    } else {
        formData.append('url_longue', document.getElementById('url_longue').value);
    }

    try {
        let reponse = await fetch(`${API_BASE_URL}/MiniRoute/creation/lien`, {
            method: 'POST',
            headers: {
                'Authorization': `Bearer ${token}`
            },
            body: formData
        });
        let resultat = await reponse.json();
        const msgInfo = document.getElementById('message-info');
        const zoneResultat = document.getElementById('resultat-lien');

        if (!reponse.ok || !resultat.succes) {
            zoneResultat.innerHTML = ''; 
            if (resultat.donnees && Array.isArray(resultat.donnees.erreur)) {
                msgInfo.textContent = resultat.donnees.erreur.join(' | ');
            } else {
                msgInfo.textContent = resultat.message || "Erreur lors de la création.";
            }
            return;
        }

        msgInfo.textContent = resultat.message;
        
        const lienComplet = `${API_BASE_URL}${resultat.donnees}`;

        zoneResultat.innerHTML = `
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

        document.getElementById('form-creation-lien').reset();



        
    } catch (erreur) {
        console.error("Erreur lors de l'envoi :", erreur);
    }
});
