
const API_BASE_URL = "https://miniroute.onrender.com";

const formInscription = document.getElementById('form-inscription');
if (formInscription) {
formInscription.addEventListener('submit',async(e)=>{
e.preventDefault()

let reponse=await fetch(`${API_BASE_URL}/MiniRoute/inscription`,{
    method:"POST",
    headers:{ 'Content-Type': 'application/json' },

    body:JSON.stringify({
        nom:document.getElementById('nom').value.trim(),
        prenom:document.getElementById('prenom').value.trim(),
        password:document.getElementById('password').value.trim(),
        email:document.getElementById('email').value.trim(),
        password_verif:document.getElementById('password-verif').value.trim()
    })

})
let zone_erreurs=document.getElementById('zone-erreurs')

let resultat=await reponse.json()
let code=resultat.code
let message=resultat.message
let donnees=resultat.donnees

if (code == "erreur") {
    if (message == "erreur lors de la validation des donnees d'inscription") {

        let erreur=donnees.erreur
        let ul_creat=document.createElement('ul')
        ul_creat.className='erreur_ul'
        erreur.forEach(element => {
            let li_create=document.createElement('li')
            li_create.textContent=element
            li_create.className="erreur_li"
            ul_creat.appendChild(li_create)
        });

        let nom=donnees.donnee.nom
        let prenom=donnees.donnee.prenom
        let email=donnees.donnee.email

        document.getElementById('nom').value=nom
        document.getElementById('prenom').value=prenom
        document.getElementById('email').value=email

        zone_erreurs.innerHTML=""
        zone_erreurs.appendChild(ul_creat)
        return;
    }else if (message == "Erreur lors de l'inscription") {
        let ul_creat=document.createElement('ul')
        let li_creat = document.createElement('li')
        li_creat.textContent = message
        ul_creat.appendChild(li_creat)
        zone_erreurs.innerHTML=""
        zone_erreurs.appendChild(ul_creat)
        return;
    } else {
        zone_erreurs.textContent = message || "Une erreur est survenue.";
        return;
    }
}else{
    sessionStorage.setItem('message_succes', 'Inscription réussie ! en attente de validation de admin ')
    window.location.href = 'connexion.html'
}

})
}

document.addEventListener('DOMContentLoaded', () => {
    let succes = document.getElementById('succes')
    let value_succes = sessionStorage.getItem('message_succes')

    if (succes && value_succes) {
        succes.textContent = value_succes
        sessionStorage.removeItem('message_succes')
    }
})

const formConnexion = document.getElementById('form-connexion');
if (formConnexion) {
formConnexion.addEventListener('submit',async(e)=>{
    e.preventDefault()
    let reponse=await fetch(`${API_BASE_URL}/MiniRoute/connexion`,{
        method:"POST",
        credentials: 'include',
        headers:{'Content-Type': 'application/json'},
        body:JSON.stringify(
            {
                email:document.getElementById('email').value.trim(),
                password:document.getElementById('password').value.trim()
            }
        )
    })

    let zone_erreurs=document.getElementById('zone-erreurs')

    let resultat=await reponse.json()

    let code=resultat.code
    let message=resultat.message
    let donnees=resultat.donnees

    if (code == "erreur") {

        if (message == "Erreur lors de la connexion") {
            let ul_creat=document.createElement('ul')
            let li_creat = document.createElement('li')
            li_creat.textContent = message
            ul_creat.appendChild(li_creat)
            zone_erreurs.innerHTML=""
            zone_erreurs.appendChild(ul_creat)
            return;
        }
        else if (message == "erreur lors de la validation des donnees de connexion") {
            let erreur=donnees.erreur
            let donnee=donnees.donnee

            document.getElementById('email').value=donnee.email

            let ul_create=document.createElement('ul')
            ul_create.className="ul_creat_connexion"

            erreur.forEach(element => {
                let li_create=document.createElement('li')
                li_create.className='li_creat_connexion'
                li_create.textContent=element
                ul_create.appendChild(li_create)
            });
            zone_erreurs.innerHTML=""
            zone_erreurs.appendChild(ul_create)
            return;
        } else {
            zone_erreurs.textContent = message || "Une erreur est survenue.";
            return;
        }
    }else{
        sessionStorage.setItem('message_succes_connect', `connexion réussie ! bienvenue ${donnees.nom}`)
        sessionStorage.setItem('token_user',donnees.token)
        window.location.href = 'accueil.html'

    }

})
}


