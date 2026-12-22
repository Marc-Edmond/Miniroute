const API_BASE_URL = "https://miniroute.onrender.com";

document.addEventListener('DOMContentLoaded', async () => {
    const donneesBrutes = sessionStorage.getItem('modification');
    const formulaire = document.getElementById('form-creation-lien');
    if (!donneesBrutes) {
        alert('Aucune donnée de modification trouvée !');
        window.location.href = "accueil.html";
        return;
    }

    // 1. Conversion indispensable du texte JSON en objet JavaScript
    const donnees = JSON.parse(donneesBrutes);
    formulaire.dataset.code = donnees.reference;

    // 2. Charger d'abord les durées dans le <select> depuis Flask (comme sur creer_lien.html)
    const token = sessionStorage.getItem('token_user');
    const selectDuree = document.getElementById('duree');
    try {
        const rep = await fetch(`${API_BASE_URL}/MiniRoute/creation/lien`, {
            headers: { 'Authorization': `Bearer ${token}` }
        });
        if (rep.status === 401) {
            sessionStorage.removeItem('token_user');
            window.location.href = "connexion.html";
            return;
        }
        const res = await rep.json();
        if (res.succes) {
            selectDuree.innerHTML = '';
            for (const [libelle, secondes] of Object.entries(res.donnees.donnee)) {
                const option = document.createElement('option');
                option.value = secondes;
                option.textContent = libelle;
                selectDuree.appendChild(option);
            }
        } else {
            selectDuree.innerHTML = '<option value="">Impossible de charger les durées</option>';
            document.getElementById('message-info').textContent = res.message || "Erreur lors du chargement des durées.";
        }
    } catch (e) {
        console.error("Erreur chargement durées :", e);
        selectDuree.innerHTML = '<option value="">Erreur lors du chargement des durées</option>';
        document.getElementById('message-info').textContent = "Erreur lors du chargement des durées. Vérifiez que le backend est en ligne, puis rechargez la page.";
    }

    // 3. Pré-remplir tous les champs du formulaire avec les anciennes valeurs
    document.getElementById('type_contenu').value = donnees.type;
    selectDuree.value = donnees.duree;
    document.getElementById('max_clics').value = donnees.limite || '';
    document.getElementById('code_pin').value = donnees.code_pin || '';

    if (donnees.type === 'fichier') {
        document.getElementById('bloc-fichier').style.display = 'block';
        document.getElementById('bloc-url').style.display = 'none';
        // On affiche le nom du fichier actuel (car un input file ne peut pas être pré-rempli)
        document.getElementById('message-info').textContent = `Fichier actuel : ${donnees.lien} (laissez vide pour le conserver)`;
    } else {
        document.getElementById('bloc-fichier').style.display = 'none';
        document.getElementById('bloc-url').style.display = 'block';
        document.getElementById('url_longue').value = donnees.lien;
    }

    // On garde la référence du lien pour l'envoi du formulaire PUT
    document.getElementById('form-creation-lien').dataset.reference = donnees.reference;
    sessionStorage.removeItem('modification');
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
        // En modification, le fichier est optionnel: si aucun nouveau fichier n'est choisi, on garde l'ancien.
        if (inputFichier.files.length > 0) {
            formData.append('fichier', inputFichier.files[0]);
        }
    } else {
        formData.append('url_longue', document.getElementById('url_longue').value);
    }

    try {
        let reponse = await fetch(`${API_BASE_URL}/MiniRoute/traiter/modification/lien/${document.getElementById('form-creation-lien').dataset.code}`, {
            method: 'PUT',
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
