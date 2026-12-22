from flask import Flask,request,jsonify,redirect,render_template,flash
import mysql.connector
import bcrypt
import redis
import jwt
import secrets
import string
import os
# import json
from datetime import datetime, timedelta, timezone

# verif password
import re

import time
# miimo
import boto3

import uuid
from flask import make_response
from werkzeug.utils import secure_filename
from dotenv import load_dotenv
from functools import wraps
from contextlib import contextmanager

load_dotenv()

app = Flask(__name__, template_folder=os.environ.get('TEMPLATE_FOLDER', '../template'))
#app=Flask(__name__, template_folder='../template')
#CORS(app, origins=["http://127.0.0.1:5500", "https://ton-domaine-miniroute.com"], supports_credentials=True)

@app.after_request
def add_cors_headers(response):
    origin = request.headers.get('Origin')
    allowed = {
        "http://localhost:8000",
        "http://127.0.0.1:8000",
        "http://localhost",
        "http://127.0.0.1",
        "https://onrender.com",
        "https://miniroute-frontend.onrender.com"
    }
    if origin in allowed:
        response.headers['Access-Control-Allow-Origin'] = origin
        response.headers['Access-Control-Allow-Credentials'] = 'true'
    response.headers['Access-Control-Allow-Headers'] = 'Content-Type, Authorization'
    response.headers['Access-Control-Allow-Methods'] = 'GET, POST, PUT, DELETE, OPTIONS'
    return response

@app.route('/MiniRoute/<path:_path>', methods=['OPTIONS'])
def options_handler(_path):
    return '', 204

app.config['SECRET_KEY'] = os.environ.get('SECRET_KEY')

# cache = redis.Redis(host='10.0.0.50', port=6379, decode_responses=True)
cache = redis.Redis(
    host=os.environ.get('REDIS_HOST', 'localhost'),
    port=int(os.environ.get('REDIS_PORT', 6379)),
    password=os.environ.get('REDIS_PASSWORD') or None,
    ssl=os.environ.get('REDIS_SSL', 'false').lower() == 'true',
    decode_responses=True,
    socket_connect_timeout=5,
    socket_timeout=5
)


s3_client = boto3.client(
    's3',
    endpoint_url=os.environ.get('MINIO_ENDPOINT'),
    aws_access_key_id=os.environ.get('MINIO_ACCESS_KEY', 'admin_miniroute'),
    aws_secret_access_key=os.environ.get('MINIO_SECRET_KEY', 'password_miniroute_123')
)
BUCKET_NAME = os.environ.get('MINIO_BUCKET', 'miniroute-fichiers')


def assurer_bucket():
    """Le bucket n'existe pas au premier lancement de MinIO : on le crée avant un upload."""
    try:
        s3_client.head_bucket(Bucket=BUCKET_NAME)
    except Exception:
        s3_client.create_bucket(Bucket=BUCKET_NAME)


@contextmanager
def get_cursor(conn):
    cur = conn.cursor()
    try:
        yield cur
    finally:
        cur.close()


def connexion_db():
    # Selon les services lances (Laragon ou Docker), root n'a pas le meme mot de passe.
    # On essaie les deux Pour ne pas a avoir a modifier le code a chaque redemarrage.
    host = os.environ.get('DB_HOST', 'localhost')
    user = os.environ.get('DB_USER', 'root')
    database = os.environ.get('DB_NAME', 'miniroute')
    env_password = os.environ.get('DB_PASSWORD')

    mots_de_passe = [env_password] if env_password is not None and env_password != '' else ['', '1234']
    for mot_de_passe in mots_de_passe:
        try:
            connexion = mysql.connector.connect(
                host=host,
                user=user,
                port=int(os.environ.get('DB_PORT')),
                password=mot_de_passe,
                database=database,
                ssl_disabled=False
            )
            if connexion.is_connected():
                print("connexion réussit")
                return connexion
        except mysql.connector.Error as erreur:
            print(f"Connexion DB (host={host!r}, user={user!r}, password={mot_de_passe!r}) : {erreur}")
    raise RuntimeError("Impossible de se connecter à la base de données")


ALPHABET = string.digits + string.ascii_lowercase + string.ascii_uppercase

def generer_code_court(longueur: int = 6) -> str:
    return "".join(secrets.choice(ALPHABET) for _ in range(longueur))

def compter_email(email):
    try:
        conn = connexion_db()
    except Exception:
        return "erreur"
    try:
        with get_cursor(conn) as curseur:
            selection="SELECT COUNT(*) FROM users WHERE users.email_user = %s"
            value=(email,)
            curseur.execute(selection,value)
            retour=curseur.fetchone()
            if retour[0] > 0:
                return "erreur"
            else:
                return "ok"
    finally:
        conn.close()


def hacher_pass(password):
    import bcrypt
    mot_de_passe=password.encode('utf-8')
    # bcrypt.gensalt() fabrique un "sel" (une chaîne de caractères aléatoire unique).bcrypt.hashpw(...) mélange le mot de passe en octets avec ce sel et applique
    hache=bcrypt.hashpw(mot_de_passe,bcrypt.gensalt())
    # On stocke une chaîne (VARCHAR) et non des octets bruts
    return hache.decode('utf-8')


def verif_hash(tentative,hacher):
    import bcrypt
    if isinstance(tentative, str):
        tentative = tentative.encode('utf-8')
    if isinstance(hacher, str):
        hacher = hacher.encode('utf-8')
    return bcrypt.checkpw(tentative, hacher)

def role_user():
    try:
        conn = connexion_db()
    except Exception:
        return "particulier"
    try:
        with get_cursor(conn) as curseur:
            selection="SELECT COUNT(*) FROM users"
            curseur.execute(selection) 
            resultat=curseur.fetchone()
            if resultat[0] <= 0:
                return "Admin"
            else:
                return "particulier"
    finally:
        conn.close()


@app.route('/MiniRoute/inscription', methods=['POST'])
def traiter_inscription():
    # evite un crash si le frontend ne send pas du json
    donnee=request.get_json(silent=True) or {}
    nom=donnee.get('nom')
    prenom=donnee.get('prenom')
    email=donnee.get('email')
    password=donnee.get('password')
    password_verif=donnee.get('password_verif')

    liste_erreur_inscription=[]

    if not nom:
        liste_erreur_inscription.append("Le champ nom ne doit pas etre soumis vide .")
    if not prenom:
        liste_erreur_inscription.append("Le champ prenom ne doit pas etre soumis vide .")
    if not email:
        liste_erreur_inscription.append("Le champ email ne doit pas etre soumis vide")
    elif "@" not in email:
        liste_erreur_inscription.append("Le champ email la respecte pas le format email")
    motif = r"^(?=.*[a-z])(?=.*[A-Z])(?=.*\d)(?=.*[@$!%*?&.#_-])[A-Za-z\d@$!%*?&.#_-]{8,}$"
    if not password:
        liste_erreur_inscription.append("Le champ password ne doit pas etre soumis vide")
    else:
        verification_password=re.match(motif, password)
        if verification_password is None:
            liste_erreur_inscription.append("Le mot de passe doit contenir 8 caractères, 1 majuscule, 1 chiffre et 1 symbole")

    if not password_verif:
        liste_erreur_inscription.append("Le champ mot de passe de verification ne doit pas etre soumis vide")
    elif password and password_verif != password:
        liste_erreur_inscription.append("Le mot de passe de verification doit etre identique au mot de passe")

    verification_password=compter_email(email)

    if verification_password == "erreur":
        liste_erreur_inscription.append("L'email entrer exist deja dans notre systeme ")

    if len(liste_erreur_inscription) > 0:
        tableau_donnee={
            'nom':nom,
            'prenom':prenom,
            'email':email,
        }
        return jsonify(
        {
            "succes": False,      
            "code": "erreur",        
            "message": "erreur lors de la validation des donnees d'inscription",    
            "donnees": {
                'erreur':liste_erreur_inscription,
                'donnee':tableau_donnee
            }      
        }    
        ),400
    else:
        try:
            conn=connexion_db()
        except Exception:
            return jsonify({
                "succes": False,
                "code": "erreur",
                "message": "Erreur lors de l'inscription",
                "donnees": "/MiniRoute/error"
            }), 500
        try:
            with get_cursor(conn) as curseur:
                insection="INSERT INTO users (users.nom_user,users.prenom_user,users.email_user,users.password_user,users.user_role,users.validated_at) VALUES(%s,%s,%s,%s,%s,now())"
                value=(nom,prenom,email,hacher_pass(password),role_user())
                curseur.execute(insection,value)
            conn.commit()
            return jsonify(
                {
                    "succes": True,      
                    "code": "OK",      
                    "message": "Inscription réussit avec succes attente de validation de admin",  
                    "donnees": "/MiniRoute/connexion"     
                }            
            ),201
        except Exception as error:
            conn.rollback()
            return jsonify(
            {
                "succes": False,
                "code": "erreur",
                "message": "Erreur lors de l'inscription",
                "donnees": "/MiniRoute/error"
            }      
            ),500
        finally:
            conn.close()


@app.route('/MiniRoute/connexion', methods=['POST'])
def traiter_connexion():
    donnes=request.get_json(silent=True) or {}
    email=donnes.get('email')
    password=donnes.get('password')

    liste_erreur_connexion=[]
    liste_bon={}
    if not email:
        liste_erreur_connexion.append("Le champ email ne doit pas etre soumis vide")
    elif "@" not in email:
        liste_erreur_connexion.append("Le champ email la respecte pas le format email")
    motif = r"^(?=.*[a-z])(?=.*[A-Z])(?=.*\d)(?=.*[@$!%*?&.#_-])[A-Za-z\d@$!%*?&.#_-]{8,}$"

    if not password:
        liste_erreur_connexion.append("Le champ password ne doit pas etre soumis vide")
    else:
        verification_password=re.match(motif, password)
        if verification_password is None:
            liste_erreur_connexion.append("Le mot de passe doit contenir 8 caractères, 1 majuscule, 1 chiffre et 1 symbole")
    if email and password and len(liste_erreur_connexion) == 0:
        try:
            conn = connexion_db()
        except Exception:
            return jsonify({
                "succes": False,
                "code": "erreur",
                "message": "Erreur lors de la connexion",
                "donnees": "/MiniRoute/error"
            }), 500
        try:
            with get_cursor(conn) as curseure:
                selection="SELECT users.id_user,users.nom_user,users.user_role,users.password_user,users.admin_validated FROM users WHERE users.email_user = %s"
                value=(email,) 
                curseure.execute(selection,value)
                reponse=curseure.fetchone()
                if reponse is None:
                    liste_erreur_connexion.append("L'email entrer n'exist pas dans notre systeme veiller donc entrer l'email qu'il faut")
                elif reponse is not None:
                    verifier_hash=verif_hash(password.encode('utf-8'), reponse[3].encode('utf-8') if isinstance(reponse[3], str) else reponse[3])
                    if verifier_hash is False:
                        liste_erreur_connexion.append("Mot de passe invalide")
                    elif reponse[4] is None:
                        liste_erreur_connexion.append("Votre compte n'a pas ete confirmer par l'administrateur veiller donc patienter")
                    if verifier_hash is True and reponse[4] is not None and len(liste_erreur_connexion) <=0:
                        liste_bon["id"]=reponse[0]
                        liste_bon["nom"]=reponse[1]
                        liste_bon["role"]=reponse[2]
        except Exception as error:
            conn.rollback()
            return jsonify(
            {
                "succes": False,
                "code": "erreur",
                "message": "Erreur lors de la connexion",
                "donnees": "/MiniRoute/error"
            }      
            ),500   
        finally:
            conn.close()
    if len(liste_erreur_connexion) >0:
        tableau_donnee={
            'email':email,
        }
        return jsonify(
        {
            "succes": False,      
            "code": "erreur",        
            "message": "erreur lors de la validation des donnees de connexion",    
            "donnees": {
                'erreur':liste_erreur_connexion,
                'donnee':tableau_donnee
            }      
        }    
        ),400
    
    elif len(liste_erreur_connexion) <=0:

        if len(liste_bon) >0:
            token= jwt.encode(
                {
                    'user_id':liste_bon["id"],
                    'user_nom':liste_bon["nom"],
                    'user_role':liste_bon["role"],
                    'exp': datetime.now(timezone.utc) + timedelta(hours=2)
                }
                , app.config['SECRET_KEY'], algorithm="HS256"
            )


            token_refrech=jwt.encode(
                {
                    'user_id': liste_bon["id"],
                    'type': 'refresh',
                    'exp': datetime.now(timezone.utc) + timedelta(days=7)
                },app.config['SECRET_KEY'], algorithm="HS256"
            )

            objet_val={
                'token':token,
                'nom':liste_bon["nom"],
                'lien':"/MiniRoute/accueil"
            }

            retoure=make_response(
                jsonify(
                {
            
                "succes": True,      
                "code": "OK",      
                "message": "connexion réussit avec succes ",  
                "donnees": objet_val 

                }                
                ),200
            )

            # En local on sert en HTTP : un cookie Secure ne serait pas renvoyé par le navigateur.
            retoure.set_cookie(
                'ref_token',
                token_refrech,
                secure=request.is_secure,
                httponly=True,
                samesite="Lax",
                max_age=7*24*3600
            )

            return retoure



def token_requis(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        token = request.headers.get('Authorization')
        if not token:
            return jsonify(
                {
            
                "succes": False,      
                "code": "erreur",      
                "message": "Token manquant",  
                "donnees": "/MiniRoute/connexion"  

                }   
                
                ), 401
        token = token.replace("Bearer ", "")
        if cache.get(f"blacklist:{token}"):
            return jsonify(
                {
            
                "succes": False,      
                "code": "erreur",      
                "message": "Session fermée, veuillez vous reconnecter",  
                "donnees": "/MiniRoute/connexion"  

                }                   
            ),401
        try:
            # Décodage du token sans rien lire dans la mémoire du serveur
            value_token=jwt.decode(token, app.config['SECRET_KEY'], algorithms=["HS256"])

            # Le token de rafraîchissement ne doit pas servir de token d'accès
            if value_token.get('type') == 'refresh':
                return jsonify({
                    "succes": False,
                    "code": "erreur",
                    "message": "Token invalide",
                    "donnees": "/MiniRoute/connexion"
                }), 401

        except (jwt.ExpiredSignatureError, jwt.InvalidTokenError):
            return jsonify(
                {
            
                "succes": False,      
                "code": "erreur",      
                "message": "Token invalide",  
                "donnees": "/MiniRoute/connexion"  

                }   
                
                ), 401
        return f(value_token,*args, **kwargs)
    return decorated


@app.route('/MiniRoute/demande-token', methods=['GET'])
def demande_token():
    token=request.headers.get('Authorization')
    if not token:
        return jsonify(
            {
        
            "succes": False,      
            "code": "erreur",      
            "message": "Token manquant",  
            "donnees": "/MiniRoute/connexion"  

            }   
            
            ), 401       
    else:

        token_propre=token.replace("Bearer ", "")

        try:

            value_token=jwt.decode(token_propre, app.config['SECRET_KEY'], algorithms=["HS256"])
            expiration=value_token.get('exp')

            if cache.get(f"blacklist:{token_propre}"):
                return jsonify(
                {
            
                "succes": False,      
                "code": "erreur",      
                "message": "Session fermée, veuillez vous reconnecter",  
                "donnees": "/MiniRoute/connexion"  

                }                   
                ),401

            if expiration -time.time() <= 120 :
                return jsonify(
                {
            
                "succes": False,      
                "code": "erreur",      
                "message": "sa vas expirer dans 2min",  
                "donnees": token_propre

                } 

                )
            else:
                return jsonify(
                    {
                "succes": True,      
                "code": "ok",      
                "message": "encore connecter",  
                "donnees": ""
                    }
                ),200
        except (jwt.ExpiredSignatureError, jwt.InvalidTokenError):
            return jsonify(
                {
            
                "succes": False,      
                "code": "erreur",      
                "message": "Token invalide",  
                "donnees": "/MiniRoute/connexion"  

                }   
                
                ), 401

@app.route('/MiniRoute/renouveler-token', methods=['POST'])
def renouveler_token():
    # resultat=request.get_json(silent=True) or {}
    value_token=request.headers.get('Authorization')
    token_fresh=request.cookies.get('ref_token')
    if not token_fresh:
        return jsonify(
            {
        
            "succes": False,      
            "code": "erreur",      
            "message": "Token manquant",  
            "donnees": "/MiniRoute/connexion"  

            }   
            
            ), 401      
    else: 
        try:
            token_propre = value_token.replace("Bearer ", "")
            # D?codage du token
            token_decode=jwt.decode(token_fresh, app.config['SECRET_KEY'], algorithms=["HS256"])
            if token_decode.get('type') !=  'refresh':
                return jsonify({"succes": False, "code": "erreur", "message": "Mauvais token"}), 401
            else:
                conn=connexion_db()
                id_user=token_decode.get('user_id')
                try:
                    with get_cursor(conn) as curseur :
                        # admin_validated est un DATETIME : on teste "pas encore validé", pas la valeur 1
                        selection="SELECT id_user, nom_user, user_role FROM users WHERE id_user = %s AND admin_validated IS NOT NULL"
                        valeur=(id_user,)
                        curseur.execute(selection,valeur)
                        reponse=curseur.fetchone()

                        if not reponse :
                            return jsonify(
                                {
                                "succes": False,
                                "code": "erreur",
                                "message": "id non reconnue",
                                "donnees": "/MiniRoute/error"
                                }
                            ),401
                        else :
                            token= jwt.encode(
                            {
                                'user_id':reponse[0],
                                'user_nom':reponse[1],
                                'user_role':reponse[2],
                                'exp': datetime.now(timezone.utc) + timedelta(hours=2)
                            }
                            , app.config['SECRET_KEY'], algorithm="HS256"
                            )
                            return jsonify(
                                {
                            
                                "succes": True,      
                                "code": "ok",      
                                "message": "noveauToken",  
                                "donnees":token

                                }                           
                            ),200 

                except Exception as error:
                    conn.rollback()
                    return jsonify(
                    {
                        "succes": False,
                        "code": "erreur",
                        "message": "Erreur lors de la connexion",
                        "donnees": "/MiniRoute/error"
                    }      
                    ),500   
                finally:
                    conn.close()
     
        except (jwt.ExpiredSignatureError, jwt.InvalidTokenError):
            return jsonify(
                {
            
                "succes": False,      
                "code": "erreur",      
                "message": "Token invalide",  
                "donnees": "/MiniRoute/connexion"  

                }   
                
                ), 401
 

@app.route('/MiniRoute/demande/inscription', methods=['GET'])
@token_requis
def liste_des_demandes_inscription(users):
    user_role=users.get('user_role')
    if user_role == "Admin":
        conn=connexion_db()
        try:
            
            with get_cursor(conn) as curseur:
                selection="SELECT users.id_user,users.nom_user,users.prenom_user,users.email_user,users.user_role FROM users WHERE users.admin_validated is NULL"
                curseur.execute(selection)
                retoure=curseur.fetchall()
                if not retoure:
                    return jsonify(
                        {
                    
                        "succes": True,      
                        "code": "ok",      
                        "message": "aucune demande de validation",  
                        "donnees": "/MiniRoute/demande/inscription"  

                        }                           
                    ),200
                elif retoure:
                    liste_personnes=[]
                    for valeure in retoure:
                        value_liste={
                            'id':valeure[0],
                            'nom':valeure[1],
                            'prenom':valeure[2],
                            'email':valeure[3],
                            'role':valeure[4]
                        }
                        liste_personnes.append(value_liste)
                    return jsonify(
                        {
                    
                        "succes": True,      
                        "code": "ok",      
                        "message": "liste des demandes",  
                        "donnees": liste_personnes 
                        } 
                    ),200
        except Exception as error:
            conn.rollback()
            return jsonify(
            {
                "succes": False,
                "code": "erreur",
                "message": "Erreur lors de la connexion",
                "donnees": "/MiniRoute/error"
            }      
            ),500   
        finally:
            conn.close()   
    else:
        return jsonify(
            {  
                "succes": False,      
                "code": "erreur",      
                "message": "vous n'avez pas le droit de valider un user vous n'ete pas l'admin",  
                "donnees": "/MiniRoute/connexion"                                
            }
        ),403

 


@app.route('/MiniRoute/deconnexion', methods=['POST'])
@token_requis
def deconnexion(users):
    token = request.headers.get('Authorization').replace("Bearer ", "")
    temps_restant = int(users['exp'] - time.time())

    if temps_restant > 0:
        cache.setex(f"blacklist:{token}", temps_restant, "deconnecte")

    reponse = make_response(jsonify({
        "succes": True,
        "code": "ok",
        "message": "deconnexion",
        "donnees": "/MiniRoute/connexion"
    }), 200)
    # On supprime aussi le cookie de rafraîchissement
    reponse.delete_cookie('ref_token')
    return reponse


@app.route('/MiniRoute/update/user/<int:id_user>', methods=['PUT'])
@token_requis
def modifier_statut_user_par_admin(users,id_user):
    role_users=users.get('user_role')

    if role_users != "Admin":
        return jsonify(
            {

            "succes": False,      
            "code": "erreur",      
            "message": "L'user qui cherche a faire la modification n'est pas l'admin",  
            "donnees": "/MiniRoute/connexion"  

            }   
        ),403   
    else:
        conn=connexion_db()
        try:
            with get_cursor(conn) as curseur:
                modification="UPDATE users set users.admin_validated = now() WHERE users.id_user = %s"
                valeur=(id_user,)
                curseur.execute(modification,valeur)
                conn.commit()
                if curseur.rowcount == 0:
                    return jsonify({"succes": False, "code": "erreur", "message": "Utilisateur introuvable"}), 404
                else:
                    return jsonify(
                    {

                    "succes": True,      
                    "code": "ok",      
                    "message": "modification fait avec succes",  
                    "donnees": "/MiniRoute/demande/inscription"  

                    }  
                    ),200
                #on devrais lui send un email
        except Exception as error:
            conn.rollback()
            return jsonify(
            {
                "succes": False,
                "code": "erreur",
                "message": "Erreur lors de la validation de l'utilisateur",
                "donnees": "/MiniRoute/error"
            }      
            ),500   
        finally:
            conn.close() 


@app.route('/MiniRoute/delete/user/<int:id_user>', methods=['DELETE'])
@token_requis
def supprimer_statut_user_par_admin(users,id_user):
    role=users.get('user_role')
    if role != "Admin":
        return jsonify(
            {
    
            "succes": False,      
            "code": "erreur",      
            "message": "L'user qui cherche a faire la supression n'est pas l'admin",  
            "donnees": "/MiniRoute/connexion"  

            }   
        ),401
    else:
        conn=connexion_db()

        try:
            with get_cursor(conn) as curseur:
                supprimer="DELETE FROM users WHERE users.id_user=%s"
                valeur=(id_user,)
                curseur.execute(supprimer,valeur)
                if curseur.rowcount == 0:
                    return jsonify({
                        "succes": False,
                        "code": "erreur",
                        "message": "Utilisateur introuvable"
                    }), 404
                conn.commit()
                return jsonify(
                {
        
                "succes": True,      
                "code": "ok",      
                "message": "suppression fait avec succes",  
                "donnees": "/MiniRoute/demande/inscription"  

                }  
                ),200
                #on devrais lui send un email
        except Exception as error:
            conn.rollback()
            return jsonify(
            {
                "succes": False,
                "code": "erreur",
                "message": "Erreur lors de la validation de l'utilisateur",
                "donnees": "/MiniRoute/error"
            }      
            ),500   
        finally:
            conn.close() 

@app.route('/MiniRoute/creation/lien', methods=['GET'])
@token_requis
def creer_lien(users):
    durees_en_secondes = {
    "1s": 1,
    "5s": 5,
    "10s": 10,
    "15s": 15,
    "30s": 30,
    "45s": 45,
    "1min": 60,
    "2min": 120,
    "5min": 300,
    "10min": 600,
    "15min": 900,
    "20min": 1200,
    "30min": 1800,
    "45min": 2700,
    "1h": 3600
    }

    return jsonify(
        {
        "succes": True,      
        "code": "ok",      
        "message": "formulaire de creation de lien",  
        "donnees":{
            "lien":"/MiniRoute/creation/lien",
            'donnee':durees_en_secondes
        }
        }
    ),201



@app.route('/MiniRoute/creation/lien', methods=['POST'])
@token_requis
def traiter_creation_lien(users):
    type_entrer = request.form.get('type')
    duree_lien = request.form.get('duree')
    nombre_usage = request.form.get('max_clics')
    code_pin = request.form.get('code_pin') or ''

    erreur_list = []
    fichier_entrer = None
    lien_entrer = None

    if type_entrer == "fichier":
        fichier_entrer = request.files.get('fichier')
        if not fichier_entrer or fichier_entrer.filename == '':
            erreur_list.append('Le champ de type fichier ne peut être vide')
    elif type_entrer == "url":
        lien_entrer = request.form.get('url_longue')
        if not lien_entrer:
            erreur_list.append("Le champ lien ne peut être soumis vide")
    else:
        erreur_list.append("Type de contenu invalide")

    duree_sec = int(duree_lien) if duree_lien else 3600
    limite_clics = int(nombre_usage) if nombre_usage else 0

    if len(erreur_list) > 0:
        return jsonify({
            "succes": False,
            "code": "erreur",
            "message": "Erreur lors de la validation des données de création de lien",
            "donnees": {
                'erreur': erreur_list,
            }
        }), 400

    conn = connexion_db()
    try:
        if type_entrer == 'fichier':
            assurer_bucket()
            nom_propre = secure_filename(fichier_entrer.filename)
            valeur_finale = f"{uuid.uuid4()}_{nom_propre}"

            s3_client.upload_fileobj(
                fichier_entrer,
                BUCKET_NAME,
                valeur_finale,
                ExtraArgs={'ContentType': fichier_entrer.content_type}
            )
        else:
            valeur_finale = lien_entrer

        code = generer_code_court(6)

        cache.hset(
            f"/MiniRoute/lien:{code}",
            mapping={
                'type': type_entrer,
                'lien': valeur_finale,
                'duree': duree_sec,
                'limite': limite_clics,
                'code_pin': code_pin
            }
        )
        cache.expire(f"/MiniRoute/lien:{code}", duree_sec)
        cache.setex(f"/MiniRoute/clics:{code}", duree_sec, 0)

        id_user = users.get('user_id')
        with get_cursor(conn) as curseure:
            # Parenthèses retirées autour de duree_lien
            insection = """
                INSERT INTO lien_creer 
                (user_id, reference_lien, duree_lien, value_lien, nombre_max_lien, statut_lien, limite,type_entrer,code_pine) 
                VALUES (%s, %s, %s, %s, %s, %s, %s,%s,%s)
            """
            values = (id_user, code, duree_sec, valeur_finale, limite_clics, "actif", 0,type_entrer,code_pin)
            curseure.execute(insection, values)
            conn.commit()

        return jsonify({
            "succes": True,
            "code": "ok",
            "message": "Le nouveau lien a été créé",
            "donnees": f"/MiniRoute/lien/{code}",
        }), 201

    except Exception as error:
        conn.rollback()
        print(f"Erreur création lien : {error}")
        return jsonify({
            "succes": False,
            "code": "erreur",
            "message": "Erreur lors de l'enregistrement du lien",
            "donnees": "/MiniRoute/error"
        }), 500
    finally:
        conn.close()


def lire_mini_route(code: str):
    cle = f"/MiniRoute/data:{code}"
    donnees = cache.hgetall(cle)

    if not donnees:
        return None

    return {
        "code": code,
        "lien": donnees["lien"],
        "duree_configuree": int(donnees["duree"]),
        "duree_restante": cache.ttl(cle),  # secondes restantes (-1 si pas d'expiration)
        "limite": int(donnees["limite"]),
        "clics": int(donnees["clics"]),
        "code_pin":donnees["code_pin"]
        }

@app.route('/MiniRoute/pin/<string:code>',methods=['GET'])
def code_pin(code):
    return render_template('code_pin.html',code=code)

@app.route('/MiniRoute/lien/<string:code>', methods=['GET'])
def route_send(code):
    cle_lien = f"/MiniRoute/lien:{code}"
    cle_clics = f"/MiniRoute/clics:{code}"
    
    donnes = cache.hgetall(cle_lien)
    conn = connexion_db()

    try:
        # 1. Si Redis ne trouve plus la clé, le temps (TTL) est écoulé -> on archive en SQL
        if not donnes:
            with get_cursor(conn) as sc:
                sc.execute(
                    "UPDATE lien_creer SET statut_lien = %s WHERE reference_lien = %s AND statut_lien = 'actif'",
                    ("archive", code)
                )
                conn.commit()

            return render_template('lien_expire.html'), 410


        # 2. Vérification du code PIN si le créateur en a mis un (ex: ?pin=1234)
        pin_attendu = donnes.get('code_pin', '')
        if pin_attendu:

            pin_fourni = request.args.get('pin', '')
            if not pin_fourni:
                return redirect(f"/MiniRoute/pin/{code}")
            if pin_fourni:
                if pin_fourni != pin_attendu:
                    flash("Code PIN incorrect, veuillez réessayer.", "erreur")
                    return redirect(f"/MiniRoute/pin/{code}")
                
        type_contenu = donnes.get('type', 'url')
        valeur_cible = str(donnes['lien'])
        nombre_usage = int(donnes['limite'])

        # 3. Incrémentation atomique du compteur de clics (String Redis -> cache.incr)
        nouveau_total = cache.incr(cle_clics)

        # 4. Vérification si la limite de clics est atteinte ou dépassée
        if nombre_usage > 0 and nouveau_total >= nombre_usage:
            # On supprime de Redis (c'était la dernière visite autorisée)
            cache.delete(cle_clics)
            cache.delete(cle_lien)
            statut_final = "archive"
            # try:
            #     s3_client.delete_object(Bucket=BUCKET_NAME, Key=valeur_cible)
            # except Exception as s3_err:
            #     print(f"Erreur suppression R2 : {s3_err}")
        else:
            statut_final = "actif"

        # 5. Mise à jour du compteur (et du statut si fini) en une seule requête SQL
        with get_cursor(conn) as sc:
            sc.execute(
                "UPDATE lien_creer SET limite = %s, statut_lien = %s WHERE reference_lien = %s",
                (nouveau_total, statut_final, code)
            )
            conn.commit()

        # 6. Redirection finale (URL web directe OU lien temporaire MinIO pour un fichier)
        if type_contenu == "fichier":
            url_minio = s3_client.generate_presigned_url(
                'get_object',
                Params={'Bucket': BUCKET_NAME, 'Key': valeur_cible},
                ExpiresIn=60
            )
            return redirect(url_minio)
        else:
            return redirect(valeur_cible)

    except Exception as error:
        conn.rollback()
        print(f"Erreur redirection lien : {error}")
        return jsonify({
            "succes": False,
            "code": "erreur",
            "message": "Erreur lors du traitement du lien",
            "donnees": "/MiniRoute/error"
        }), 500
    finally:
        conn.close()


@app.route('/MiniRoute/accueil', methods=['GET'])
@token_requis
def afficher_accueil(users):
    users_id=users.get('user_id')
    conn=connexion_db()
    try:
        with get_cursor(conn) as curseur:
            selection="SELECT lien_creer.id_lien,lien_creer.reference_lien,lien_creer.duree_lien,lien_creer.value_lien,lien_creer.statut_lien , lien_creer.limite ,lien_creer.type_entrer,lien_creer.code_pine FROM lien_creer WHERE lien_creer.user_id = %s"
            valeur_selection=(users_id,)
            curseur.execute(selection,valeur_selection)
            
            retoure=curseur.fetchall()
            if not retoure:
                return jsonify( 
                    {
                    
                        "succes": True,      
                        "code": "ok",      
                        "message": "aucune lien créer",  
                        "donnees": "/MiniRoute/demande/inscription"  

                    }                           
                    ),200 
            else:
                liste_lien=[]  

                for liens in retoure:
                    liste_lien_retoure={
                        'id_lien':liens[0],
                        'reference_lien':liens[1],
                        'durer_lien':liens[2],
                        'value_lien':liens[3],
                        'statut_lien':liens[4],
                        'limite_lien':liens[5],
                        'type_entrer':liens[6]
                    }   
                    liste_lien.append(liste_lien_retoure) 
                return jsonify(
                    {
                
                    "succes": True,      
                    "code": "ok",      
                    "message": "liste de vos liens",  
                    "donnees": liste_lien 
                    } 
                ),200         
    except Exception as error:
        conn.rollback()
        print(f"Erreur redirection lien : {error}")
        return jsonify({
            "succes": False,
            "code": "erreur",
            "message": "Erreur lors du traitement du lien",
            "donnees": "/MiniRoute/error"
        }), 500
    finally:
        conn.close()
    

@app.route('/MiniRoute/supprimer-lien/<string:code>',methods=['DELETE'])
@token_requis
def supprimer_lier(users,code):
    conn=connexion_db()
    users_id=users.get('user_id')
    try:
        with get_cursor(conn) as curseur:

            selection="SELECT type_entrer, value_lien FROM lien_creer WHERE user_id = %s AND reference_lien = %s"
            valeures=(users_id, code)

            curseur.execute(selection,valeures)

            lien_recup=curseur.fetchone()
            if not lien_recup:
                return jsonify({
                    "succes": False,
                    "code": "erreur",
                    "message": "Lien introuvable ou accès refusé"
                }), 404
            cache.delete(f"/MiniRoute/lien:{code}")
            cache.delete(f"/MiniRoute/clics:{code}")

            if lien_recup[0] == "fichier":
                try:
                    s3_client.delete_object(Bucket=BUCKET_NAME, Key=lien_recup[1])
                except Exception as minio_err:
                    print(f"Avertissement suppression MinIO : {minio_err}")
            supression="DELETE FROM lien_creer WHERE lien_creer.user_id =%s  AND lien_creer.reference_lien = %s"
            value=(users_id,code)
            curseur.execute(supression,value)

            if curseur.rowcount == 0:
                return jsonify({
                    "succes": False,
                    "code": "erreur",
                    "message": "Utilisateur introuvable"
                }), 404
            
            conn.commit()
            return jsonify(
            {
    
            "succes": True,      
            "code": "ok",      
            "message": "suppression fait avec succes",  
            "donnees": "/MiniRoute/demande/inscription"  

            }  
            ),200
            #on devrais lu          
    except Exception as e:

        conn.rollback()
        print(f"Erreur redirection lien : {e}")
        return jsonify({
            "succes": False,
            "code": "erreur",
            "message": "Erreur lors du traitement du lien",
            "donnees": "/MiniRoute/error"
        }), 500
    finally:
        conn.close()

@app.route('/MiniRoute/renouveler-lien/<string:code>',methods=['PUT'])
@token_requis
def revouveler_lien(users,code):
    conn=connexion_db()
    users_id=users.get('user_id')
    try:
        with get_cursor(conn) as curseur:
            selection="SELECT lien_creer.duree_lien,lien_creer.value_lien,lien_creer.statut_lien , lien_creer.limite ,lien_creer.type_entrer ,lien_creer.code_pine , lien_creer.id_lien FROM lien_creer WHERE  lien_creer.reference_lien = %s and lien_creer.user_id = %s"
            valeur_selection=(code,users_id)
            curseur.execute(selection,valeur_selection)
            
            retoure=curseur.fetchone()
            if not retoure:
                return jsonify( 
                    {
                    
                        "succes":False,  
                        "code": "erreur",      
                        "message": "aucune lien trouver",  
                        "donnees": "/MiniRoute/demande/inscription"  

                    }                           
                    ),404
            else:
                cache.delete(f"/MiniRoute/lien:{code}")
                cache.delete(f"/MiniRoute/clics:{code}")
                code_generer = generer_code_court(6)
                modification="UPDATE lien_creer set lien_creer.reference_lien = %s ,lien_creer.statut_lien='actif',lien_creer.limite=%s WHERE lien_creer.user_id=%s and lien_creer.id_lien =%s"       
                valeure_modif=(code_generer,0,users_id,retoure[6])
                curseur.execute(modification,valeure_modif)
                conn.commit()

                cache.hset(
                    f"/MiniRoute/lien:{code_generer}",
                    mapping={
                        'type': retoure[4],
                        'lien': retoure[1],
                        'duree': retoure[0],
                        'limite': retoure[3],
                        'code_pin': retoure[5]
                    }
                )
                cache.expire(f"/MiniRoute/lien:{code_generer}", retoure[0])
                cache.setex(f"/MiniRoute/clics:{code_generer}", retoure[0], 0)                
                return jsonify(
                    {
                
                    "succes": True,      
                    "code": "ok",      
                    "message": "renouvelement fait avec susses",  
                    "donnees":{
                        'lien':f"/MiniRoute/lien/{code_generer}",
                        "donnee":{
                            "code":code_generer,
                            "lien":retoure[1],
                            "duree":retoure[0],
                            "limite":retoure[3],
                            "type":retoure[4]      
                        }
                    }    
                    } 
                ),200  

    except Exception as e:

        conn.rollback()
        print(f"Erreur redirection lien : {e}")
        return jsonify({
            "succes": False,
            "code": "erreur",
            "message": "Erreur lors du traitement du lien",
            "donnees": "/MiniRoute/error"
        }), 500
    finally:
        conn.close()



@app.route('/MiniRoute/modifier-lien/<string:code>',methods=['GET'])
@token_requis
def form_mofification(users,code):
    conn=connexion_db()
    users_id=users.get('user_id')
    try:
        with get_cursor(conn) as curseur:
            selection="SELECT lien_creer.duree_lien,lien_creer.value_lien,lien_creer.statut_lien , lien_creer.limite ,lien_creer.type_entrer ,lien_creer.code_pine , lien_creer.id_lien, lien_creer.nombre_max_lien FROM lien_creer WHERE  lien_creer.reference_lien = %s and lien_creer.user_id = %s"
            valeur_selection=(code,users_id)
            curseur.execute(selection,valeur_selection)
            
            retoure=curseur.fetchone()  
            if not retoure:
                return jsonify( 
                    {
                    
                        "succes": False,      
                        "code": "erreur",      
                        "message": "aucun lien trouve",  
                        "donnees": "/MiniRoute/accueil"  
 
                    }                           
                    ),404   
            else:

                objet_value={
            
                    'type': retoure[4],
                    'lien': retoure[1],
                    'duree': retoure[0],
                    'limite': retoure[7],
                    'code_pin': retoure[5],
                    'reference':code
                }

                return jsonify(
                    {
                
                    "succes": True,      
                    "code": "ok",      
                    "message": "lien trouve",  
                    "donnees": objet_value  
                    } 
                ),200

    except Exception as e:

        conn.rollback()
        print(f"Erreur redirection lien : {e}")
        return jsonify({
            "succes": False,
            "code": "erreur",
            "message": "Erreur lors du traitement du lien",
            "donnees": "/MiniRoute/error"
        }), 500
    finally:
        conn.close()

@app.route('/MiniRoute/traiter/modification/lien/<string:code>',methods=['PUT'])
@token_requis
def modifier_entrer(users,code):
    type_entrer = request.form.get('type')
    duree_lien = request.form.get('duree')
    nombre_usage = request.form.get('max_clics')
    code_pin = request.form.get('code_pin') or ''

    nov_type=None
    nov_duree=None
    nov_limite=None
    nov_code=None
    nov_lien=None

    users_id=users.get('user_id')

    conn=connexion_db()

    selction_val={}

    try:

        with get_cursor(conn) as curseure:
            selection = "SELECT lien_creer.type_entrer , lien_creer.duree_lien , lien_creer.nombre_max_lien , lien_creer.code_pine , lien_creer.value_lien  FROM lien_creer WHERE lien_creer.user_id =%s AND lien_creer.reference_lien = %s"
            values=(users_id,code)
            curseure.execute(selection,values)

            retour=curseure.fetchone()

            if retour:

                nov_type = type_entrer if type_entrer else retour[0]
                nov_lien = retour[4]

                # Mise à jour du contenu (URL ou fichier) selon le type choisi
                if nov_type == "fichier":
                    fichier_upload = request.files.get('fichier')
                    if fichier_upload and fichier_upload.filename:
                        assurer_bucket()
                        nom_propre = secure_filename(fichier_upload.filename)
                        valeur_finale = f"{uuid.uuid4()}_{nom_propre}"
                        s3_client.upload_fileobj(
                            fichier_upload,
                            BUCKET_NAME,
                            valeur_finale,
                            ExtraArgs={'ContentType': fichier_upload.content_type}
                        )
                        nov_lien = valeur_finale
                    # sinon on garde l'ancien fichier (nov_lien = retour[4])
                elif nov_type == "url":
                    nouvelle_url = request.form.get('url_longue')
                    if nouvelle_url:
                        nov_lien = nouvelle_url


                if duree_lien and duree_lien != retour[1]:
                    nov_duree = duree_lien
                else:
                    nov_duree=retour[1]

                if nombre_usage and nombre_usage != retour[2]:

                    nov_limite = nombre_usage

                else : 
                    nov_limite = retour[2]

                if code_pin and code_pin != retour[3]:
                    nov_code = code_pin
                else:
                    nov_code = retour[3]

                update_sql = """
                    UPDATE lien_creer 
                    SET type_entrer = %s, value_lien = %s, duree_lien = %s, 
                        nombre_max_lien = %s, code_pine = %s, statut_lien = 'actif', limite = 0
                    WHERE user_id = %s AND reference_lien = %s
                """
                curseure.execute(update_sql, (nov_type, nov_lien, nov_duree, nov_limite, nov_code, users_id, code))
                conn.commit()

    
                cle_lien = f"/MiniRoute/lien:{code}"
                cle_clics = f"/MiniRoute/clics:{code}"

                cache.hset(
                    cle_lien,
                    mapping={
                        'type': nov_type,
                        'lien': nov_lien,
                        'duree': nov_duree,
                        'limite': nov_limite,
                        'code_pin': nov_code
                    }
                )
                cache.expire(cle_lien, nov_duree)
                cache.setex(cle_clics, nov_duree, 0)
                return jsonify({
                    "succes": True,
                    "code": "ok",
                    "message": "Modification enregistrée avec succès",
                    "donnees": f"/MiniRoute/lien/{code}"
                }), 200           

            else:
                return jsonify( 
                    {
                    
                        "succes": True,      
                        "code": "ok",      
                        "message": "aucune lien trouver",  
                        "donnees": "/MiniRoute/demande/inscription"  

                    }                           
                    ),200 

    except Exception as e:

        conn.rollback()
        print(f"Erreur redirection lien : {e}")
        return jsonify({
            "succes": False,
            "code": "erreur",
            "message": "Erreur lors du traitement du lien",
            "donnees": "/MiniRoute/error"
        }), 500
    finally:
        conn.close()






if __name__=="__main__":
    print("Serveur allumer au port 5000")
    app.run(debug=True, port=5000)




# 819795
# 674028
# 849928
# 687149
# 233076
# 104888
# 106984
# 509875
# 054893
# 310920
# 672782
# 861704


# Clé_publique= "pk_sandbox_VDLvO46OCtFaGfUjpk8tDvtT"
# Clé_secrète="sk_sandbox_K0vx4715VJJlJdx6EpnWL3bo"


