"""
Configuration Firebase Firestore pour le Smart Bus IoT
"""

import os
import logging
from pathlib import Path
from dotenv import load_dotenv
import firebase_admin
from firebase_admin import credentials, firestore

logger = logging.getLogger(__name__)

# Charger les variables d'environnement depuis .env
load_dotenv()

# Initialiser Firebase (une seule fois)
_firebase_app = None
_db = None


def initialize_firebase():
    """
    Initialise Firebase Admin SDK avec les credentials
    
    Returns:
        firestore.Client: Client Firestore
    """
    global _firebase_app, _db
    
    if _firebase_app is not None:
        # Déjà initialisé
        return _db
    
    try:
        # Chemin vers le fichier de credentials
        credentials_path = os.getenv(
            'FIREBASE_CREDENTIALS_PATH',
            'smart-bus-9e53c-firebase-adminsdk-fbsvc-da46176502.json'
        )
        
        # Si le chemin est relatif, le chercher dans le dossier server
        if not os.path.isabs(credentials_path):
            credentials_path = Path(__file__).parent / credentials_path
        
        if not os.path.exists(credentials_path):
            raise FileNotFoundError(
                f"Fichier de credentials Firebase non trouvé: {credentials_path}\n"
                f"Téléchargez-le depuis Firebase Console → Project Settings → Service Accounts"
            )
        
        # Initialiser Firebase avec les credentials
        cred = credentials.Certificate(str(credentials_path))
        _firebase_app = firebase_admin.initialize_app(cred)
        
        # Obtenir le client Firestore
        _db = firestore.client()
        
        logger.info("✅ Firebase Firestore initialisé avec succès")
        return _db
    
    except Exception as e:
        logger.error(f"❌ Erreur lors de l'initialisation de Firebase: {e}")
        raise


def get_firestore_client():
    """
    Retourne le client Firestore (l'initialise si nécessaire)
    
    Returns:
        firestore.Client: Client Firestore
    """
    if _db is None:
        return initialize_firebase()
    return _db


def get_collection_name():
    """Retourne le nom de la collection Firestore"""
    return os.getenv('FIRESTORE_COLLECTION', 'bus_data')

