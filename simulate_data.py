"""
Script de simulation pour générer des données de test pour le Smart Bus Dashboard
Utile pour tester le dashboard sans avoir besoin d'une carte physique
Les données générées sont compatibles avec le calcul de l'ETA par le modèle ML
"""

import requests
import time
import random
from datetime import datetime, timedelta
import json
import math

# Configuration
API_URL = "http://localhost:8000/api/data"
SEND_INTERVAL = 5  # secondes entre chaque envoi
NUM_BUSES = 2  # Nombre de bus à simuler
DURATION_MINUTES = 10  # Durée de la simulation (0 = infini)

# Coordonnées GPS de base (Tunis, Tunisie)
BASE_LAT = 36.8065
BASE_LON = 10.1815

# Stations disponibles avec leurs coordonnées GPS (compatibles avec eta_service.py)
STATIONS = [
    "Tunis Centre", "Ariana", "La Marsa", "Carthage", "Sidi Bou Said",
    "Bizerte", "Beja", "Jendouba", "Le Kef", "Siliana",
    "Sousse", "Monastir", "Mahdia", "Sfax", "Gabes",
    "Gafsa", "Tozeur", "Kairouan", "Kasserine", "Sidi Bouzid"
]

# Coordonnées GPS des stations (correspondent à celles dans eta_service.py)
STATION_COORDINATES = {
    "Tunis Centre": (36.8065, 10.1815),
    "Ariana": (36.8625, 10.1936),
    "La Marsa": (36.8764, 10.3244),
    "Carthage": (36.8542, 10.3244),
    "Sidi Bou Said": (36.8687, 10.3417),
    "Bizerte": (37.2744, 9.8739),
    "Beja": (36.7256, 9.1817),
    "Jendouba": (36.5000, 8.7833),
    "Le Kef": (36.1833, 8.7167),
    "Siliana": (36.0833, 9.3667),
    "Sousse": (35.8254, 10.6369),
    "Monastir": (35.7833, 10.8333),
    "Mahdia": (35.5047, 11.0622),
    "Sfax": (34.7406, 10.7603),
    "Gabes": (33.8815, 10.0983),
    "Kasserine": (35.1667, 8.8333),
    "Sidi Bouzid": (35.0381, 9.4847)
}

# États initiaux
bus_states = {}


def calculate_distance_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Calcule la distance en kilomètres entre deux points GPS (formule de Haversine)"""
    R = 6371.0  # Rayon de la Terre en kilomètres
    lat1_rad = math.radians(lat1)
    lon1_rad = math.radians(lon1)
    lat2_rad = math.radians(lat2)
    lon2_rad = math.radians(lon2)
    dlat = lat2_rad - lat1_rad
    dlon = lon2_rad - lon1_rad
    a = math.sin(dlat / 2)**2 + math.cos(lat1_rad) * math.cos(lat2_rad) * math.sin(dlon / 2)**2
    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))
    return R * c


def generate_bus_data(bus_id: str, iteration: int) -> dict:
    """Génère des données réalistes pour un bus, compatibles avec le calcul de l'ETA ML"""
    
    # Initialiser l'état du bus si nécessaire
    if bus_id not in bus_states:
        stations = random.sample(STATIONS, 2)
        departure_station = stations[0]
        arrival_station = stations[1]
        
        # Obtenir les coordonnées de départ (près de la station de départ)
        if departure_station in STATION_COORDINATES:
            dep_lat, dep_lon = STATION_COORDINATES[departure_station]
            # Position initiale près de la station de départ avec un petit décalage
            initial_lat = dep_lat + random.uniform(-0.01, 0.01)
            initial_lon = dep_lon + random.uniform(-0.01, 0.01)
        else:
            initial_lat = BASE_LAT + random.uniform(-0.01, 0.01)
            initial_lon = BASE_LON + random.uniform(-0.01, 0.01)
        
        bus_states[bus_id] = {
            'passenger_count': random.randint(0, 8),
            'passenger_max': 10,
            'latitude': initial_lat,
            'longitude': initial_lon,
            'speed': random.uniform(20, 50),  # Vitesse initiale réaliste
            'temperature': random.uniform(18, 25),
            'humidity': random.uniform(40, 60),
            'station_departure': departure_station,
            'station_arrival': arrival_station,
            'expected_arrival': (datetime.now() + timedelta(minutes=random.randint(10, 30))).isoformat(),
            'progress_to_arrival': 0.0,  # Progression vers la station d'arrivée (0.0 à 1.0)
        }
    
    state = bus_states[bus_id]
    
    # Simuler le mouvement du bus vers la station d'arrivée
    if state['station_arrival'] in STATION_COORDINATES:
        arrival_lat, arrival_lon = STATION_COORDINATES[state['station_arrival']]
        current_lat, current_lon = state['latitude'], state['longitude']
        
        # Calculer la distance restante
        distance_remaining = calculate_distance_km(current_lat, current_lon, arrival_lat, arrival_lon)
        
        # Si le bus est très proche de la station (moins de 100m), on peut le considérer arrivé
        if distance_remaining < 0.1:  # 100 mètres
            # Arrivée à la station - changer de trajet
            stations = random.sample(STATIONS, 2)
            state['station_departure'] = stations[0]
            state['station_arrival'] = stations[1]
            if stations[0] in STATION_COORDINATES:
                dep_lat, dep_lon = STATION_COORDINATES[stations[0]]
                state['latitude'] = dep_lat + random.uniform(-0.005, 0.005)
                state['longitude'] = dep_lon + random.uniform(-0.005, 0.005)
            state['progress_to_arrival'] = 0.0
        else:
            # Calculer la direction vers la station d'arrivée
            # Mouvement progressif vers la destination
            speed_kmh = state['speed']
            # Distance parcourue en 5 secondes (intervalle d'envoi)
            distance_per_interval = (speed_kmh / 3600) * SEND_INTERVAL  # en km
            
            # Calculer le vecteur de direction
            lat_diff = arrival_lat - current_lat
            lon_diff = arrival_lon - current_lon
            
            # Normaliser et appliquer le mouvement
            if distance_remaining > 0:
                # Proportion du mouvement vers la destination
                move_factor = min(distance_per_interval / distance_remaining, 0.1)  # Limiter à 10% par itération
                state['latitude'] += lat_diff * move_factor
                state['longitude'] += lon_diff * move_factor
                state['progress_to_arrival'] = min(1.0, state['progress_to_arrival'] + move_factor)
    
    # Simuler la vitesse (variations réalistes basées sur l'heure)
    current_hour = datetime.now().hour
    is_rush_hour = (8 <= current_hour <= 9) or (17 <= current_hour <= 19)
    is_weekend = datetime.now().weekday() >= 5
    
    if is_rush_hour and not is_weekend:
        # Heure de pointe : vitesse plus lente
        target_speed = random.uniform(15, 35)
    elif is_weekend:
        # Week-end : vitesse plus rapide
        target_speed = random.uniform(40, 60)
    else:
        # Vitesse normale
        target_speed = random.uniform(30, 50)
    
    # Ajuster progressivement la vitesse vers la vitesse cible
    speed_change = (target_speed - state['speed']) * 0.1 + random.uniform(-3, 3)
    state['speed'] = max(5, min(65, state['speed'] + speed_change))
    
    # Simuler les passagers (montées/descentes occasionnelles)
    # Plus de changements pendant les heures de pointe
    change_probability = 0.3 if is_rush_hour else 0.15
    if random.random() < change_probability:
        # Simuler des montées/descentes plus réalistes
        if state['progress_to_arrival'] < 0.5:
            # Début du trajet : plus de montées
            passenger_change = random.choice([0, 1, 1, 2])
        else:
            # Fin du trajet : plus de descentes
            passenger_change = random.choice([-1, -1, 0, 1])
        
        state['passenger_count'] = max(0, min(
            state['passenger_max'],
            state['passenger_count'] + passenger_change
        ))
    
    # Simuler la température (variations basées sur l'heure de la journée)
    current_hour = datetime.now().hour
    if 10 <= current_hour <= 16:
        # Journée : température plus élevée
        target_temp = random.uniform(22, 30)
    else:
        # Nuit/matin : température plus basse
        target_temp = random.uniform(15, 22)
    
    state['temperature'] += (target_temp - state['temperature']) * 0.1 + random.uniform(-0.3, 0.3)
    state['temperature'] = max(12, min(35, state['temperature']))
    
    # Simuler l'humidité (variations réalistes)
    state['humidity'] += random.uniform(-1.5, 1.5)
    state['humidity'] = max(30, min(75, state['humidity']))
    
    # Générer les données
    timestamp = datetime.now().isoformat()
    
    # Simuler l'arrivée réelle si le bus est très proche de la station
    actual_arrival = None
    if state['progress_to_arrival'] >= 0.95 and state.get('expected_arrival'):
        actual_arrival = timestamp
    
    data = {
        "timestamp": timestamp,
        "bus_id": bus_id,
        "station_departure": state.get('station_departure'),
        "station_arrival": state.get('station_arrival'),
        "expected_arrival_time": state.get('expected_arrival'),
        "actual_arrival_time": actual_arrival,
        "sensors": {
            "gps": {
                "latitude": round(state['latitude'], 6),
                "longitude": round(state['longitude'], 6),
                "altitude": round(random.uniform(30, 50), 1),
                "speed": round(state['speed'], 1),
                "fix_quality": 2,
                "satellites": random.randint(6, 12)
            },
            "dht22": {
                "temperature": round(state['temperature'], 1),
                "humidity": round(state['humidity'], 1)
            },
            "mpu9250": {
                "accelerometer": {
                    "x": round(random.uniform(-0.5, 0.5), 2),
                    "y": round(random.uniform(-0.5, 0.5), 2),
                    "z": round(random.uniform(9.5, 10.0), 2)
                },
                "gyroscope": {
                    "x": round(random.uniform(-0.1, 0.1), 2),
                    "y": round(random.uniform(-0.1, 0.1), 2),
                    "z": round(random.uniform(-0.1, 0.1), 2)
                }
            },
            "ultrasonic_entry": {
                "distance": round(random.uniform(5, 15), 1),
                "door_type": "entree"
            },
            "ultrasonic_exit": {
                "distance": round(random.uniform(8, 20), 1),
                "door_type": "sortie"
            }
        },
        "passengers": {
            "count": state['passenger_count'],
            "max": state['passenger_max'],
            "is_full": state['passenger_count'] >= state['passenger_max']
        }
    }
    
    return data


def send_data(data: dict) -> bool:
    """Envoie les données au serveur (optimisé : accepte 202 Accepted)"""
    try:
        # Timeout réduit car le serveur répond maintenant immédiatement (202)
        response = requests.post(API_URL, json=data, timeout=5)
        if response.status_code in [201, 202]:  # Accepte 201 (Created) ou 202 (Accepted)
            return True
        else:
            print(f"❌ Erreur {response.status_code}: {response.text}")
            return False
    except requests.exceptions.Timeout:
        print(f"⏱️  Timeout - Le serveur prend trop de temps à répondre")
        return False
    except requests.exceptions.RequestException as e:
        print(f"❌ Erreur de connexion: {e}")
        return False


def simulate():
    """Lance la simulation"""
    print("🚌 Simulation Smart Bus Dashboard")
    print("=" * 50)
    print(f"API URL: {API_URL}")
    print(f"Nombre de bus: {NUM_BUSES}")
    print(f"Intervalle: {SEND_INTERVAL} secondes")
    if DURATION_MINUTES > 0:
        print(f"Durée: {DURATION_MINUTES} minutes")
    else:
        print("Durée: Infinie (Ctrl+C pour arrêter)")
    print("=" * 50)
    print()
    
    # Vérifier que le serveur est accessible
    try:
        health_response = requests.get(API_URL.replace("/api/data", "/api/health"), timeout=5)
        if health_response.status_code != 200:
            print("⚠️  Le serveur ne répond pas correctement. Vérifiez qu'il est démarré.")
            return
    except requests.exceptions.RequestException:
        print("❌ Impossible de se connecter au serveur. Assurez-vous qu'il est démarré sur http://localhost:8000")
        return
    
    print("✅ Serveur accessible, démarrage de la simulation...\n")
    
    start_time = datetime.now()
    iteration = 0
    
    try:
        while True:
            iteration += 1
            current_time = datetime.now()
            
            # Vérifier la durée si limitée
            if DURATION_MINUTES > 0:
                elapsed = (current_time - start_time).total_seconds() / 60
                if elapsed >= DURATION_MINUTES:
                    print(f"\n⏱️  Durée de {DURATION_MINUTES} minutes atteinte. Arrêt de la simulation.")
                    break
            
            # Générer et envoyer les données pour chaque bus
            for bus_num in range(1, NUM_BUSES + 1):
                bus_id = f"Bus{bus_num}"
                data = generate_bus_data(bus_id, iteration)
                
                success = send_data(data)
                
                if success:
                    # Afficher aussi l'ETA si disponible (sera calculé par le serveur)
                    eta_info = ""
                    if data.get('station_arrival'):
                        eta_info = f", → {data['station_arrival']}"
                    print(f"[{current_time.strftime('%H:%M:%S')}] ✅ {bus_id}: "
                          f"{data['passengers']['count']}/{data['passengers']['max']} passagers, "
                          f"{data['sensors']['gps']['speed']:.1f} km/h, "
                          f"{data['sensors']['dht22']['temperature']:.1f}°C{eta_info}")
                else:
                    print(f"[{current_time.strftime('%H:%M:%S')}] ❌ {bus_id}: Échec de l'envoi")
            
            # Attendre avant la prochaine itération
            time.sleep(SEND_INTERVAL)
            
    except KeyboardInterrupt:
        print("\n\n⏹️  Simulation arrêtée par l'utilisateur.")
        elapsed = (datetime.now() - start_time).total_seconds()
        print(f"📊 Durée totale: {elapsed:.0f} secondes")
        print(f"📊 Itérations: {iteration}")
        print(f"📊 Données envoyées: {iteration * NUM_BUSES}")


if __name__ == "__main__":
    simulate()

