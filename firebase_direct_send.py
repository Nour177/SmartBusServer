"""
Exemple de code pour envoyer directement à Firebase depuis la carte
⚠️ NON RECOMMANDÉ - Utilisez le serveur à la place (voir GUIDE_PERFORMANCE.md)

Ce fichier montre comment envoyer directement à Firebase si vous le souhaitez vraiment.
"""

import firebase_admin
from firebase_admin import credentials, firestore
from datetime import datetime
import json
from pathlib import Path

# Configuration
FIREBASE_CREDENTIALS_PATH = "smart-bus-9e53c-firebase-adminsdk-fbsvc-da46176502.json"
BUS_ID = "Bus1"  # ID du bus

# Initialiser Firebase (une seule fois)
if not firebase_admin._apps:
    cred = credentials.Certificate(FIREBASE_CREDENTIALS_PATH)
    firebase_admin.initialize_app(cred)

db = firestore.client()


def send_to_firebase_direct(sensor_data: dict):
    """
    Envoie directement les données à Firebase depuis la carte
    
    ⚠️ INCONVÉNIENTS :
    - Pas de calcul ML ETA
    - Pas de validation centralisée
    - Chaque carte doit avoir les credentials Firebase
    - Plus difficile à maintenir
    
    Args:
        sensor_data: Données des capteurs au format BusData
    """
    try:
        bus_id = sensor_data.get("bus_id", BUS_ID)
        
        # S'assurer que le bus existe
        bus_ref = db.collection("buses").document(bus_id)
        bus_doc = bus_ref.get()
        
        if not bus_doc.exists:
            bus_ref.set({
                "busId": bus_id,
                "plateNumber": f"PLATE-{bus_id}",
                "routeId": "R01",
                "capacityMax": sensor_data.get("passengers", {}).get("max", 50)
            })
        
        # Préparer les données de télémetrie
        sensors = sensor_data.get("sensors", {})
        gps = sensors.get("gps", {})
        dht22 = sensors.get("dht22", {})
        passengers = sensor_data.get("passengers", {})
        
        telemetry_data = {
            "timestamp": firestore.SERVER_TIMESTAMP,
            "gps": {
                "lat": gps.get("latitude"),
                "lng": gps.get("longitude")
            } if gps.get("latitude") and gps.get("longitude") else None,
            "speed": gps.get("speed", 0.0),
            "temperature": dht22.get("temperature"),
            "humidity": dht22.get("humidity"),
            "peopleIn": 0,  # Doit être calculé en comparant avec la valeur précédente
            "peopleOut": 0,  # Doit être calculé en comparant avec la valeur précédente
            "currentOccupancy": passengers.get("count", 0),
            "status": "moving" if gps.get("speed", 0) > 0 else "stopped",
            "station_departure": sensor_data.get("station_departure"),
            "station_arrival": sensor_data.get("station_arrival"),
            "expected_arrival_time": sensor_data.get("expected_arrival_time"),
            "actual_arrival_time": sensor_data.get("actual_arrival_time")
        }
        
        # Ajouter dans la sous-collection telemetry
        timestamp_str = datetime.utcnow().isoformat()
        telemetry_ref = (
            db.collection("buses")
            .document(bus_id)
            .collection("telemetry")
            .document(timestamp_str)
        )
        
        telemetry_ref.set(telemetry_data)
        
        print(f"✅ Données envoyées directement à Firebase pour {bus_id}")
        return True
        
    except Exception as e:
        print(f"❌ Erreur lors de l'envoi à Firebase: {e}")
        return False


# Exemple d'utilisation
if __name__ == "__main__":
    # Exemple de données de capteurs
    example_data = {
        "bus_id": "Bus1",
        "timestamp": datetime.now().isoformat(),
        "station_departure": "Tunis Centre",
        "station_arrival": "Ariana",
        "sensors": {
            "gps": {
                "latitude": 36.8065,
                "longitude": 10.1815,
                "speed": 45.0
            },
            "dht22": {
                "temperature": 25.0,
                "humidity": 60.0
            }
        },
        "passengers": {
            "count": 15,
            "max": 50,
            "is_full": False
        }
    }
    
    send_to_firebase_direct(example_data)

