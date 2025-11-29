"""
Service pour calculer l'estimation de temps d'arrivée (ETA) en utilisant le modèle ML
"""

import logging
import joblib
import pandas as pd
from datetime import datetime
from typing import Optional, Dict, Any
from pathlib import Path
import math

logger = logging.getLogger(__name__)

# Coordonnées des stations (exemple - à adapter selon vos stations réelles)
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


class ETAService:
    """Service pour calculer l'ETA en utilisant le modèle ML"""
    
    def __init__(self, model_path: Optional[str] = None):
        """
        Initialise le service ETA
        
        Args:
            model_path: Chemin vers le fichier du modèle ML (.pkl)
        """
        self.model = None
        self.model_path = model_path or "model/bus_eta_model.pkl"
        self._load_model()
    
    def _load_model(self):
        """Charge le modèle ML depuis le fichier"""
        try:
            # Essayer plusieurs emplacements possibles
            possible_paths = [
                self.model_path,
                Path("model") / "bus_eta_model.pkl",
                Path("bus_eta_model.pkl"),
                Path(__file__).parent.parent / "model" / "bus_eta_model.pkl"
            ]
            
            model_loaded = False
            for model_path in possible_paths:
                model_file = Path(model_path)
                if model_file.exists():
                    self.model = joblib.load(str(model_file))
                    logger.info(f"✅ Modèle ETA chargé depuis {model_file}")
                    model_loaded = True
                    break
            
            if not model_loaded:
                logger.warning(
                    f"⚠️ Modèle ETA non trouvé. "
                    f"Les estimations ETA ne seront pas disponibles. "
                    f"Veuillez entraîner le modèle avec model/train_model.py "
                    f"et le placer dans model/bus_eta_model.pkl"
                )
        except Exception as e:
            logger.error(f"❌ Erreur lors du chargement du modèle ETA: {e}")
            self.model = None
    
    def _calculate_distance_km(self, lat1: float, lon1: float, lat2: float, lon2: float) -> float:
        """
        Calcule la distance en kilomètres entre deux points GPS (formule de Haversine)
        
        Args:
            lat1, lon1: Coordonnées du point 1
            lat2, lon2: Coordonnées du point 2
        
        Returns:
            Distance en kilomètres
        """
        # Rayon de la Terre en kilomètres
        R = 6371.0
        
        # Convertir en radians
        lat1_rad = math.radians(lat1)
        lon1_rad = math.radians(lon1)
        lat2_rad = math.radians(lat2)
        lon2_rad = math.radians(lon2)
        
        # Différences
        dlat = lat2_rad - lat1_rad
        dlon = lon2_rad - lon1_rad
        
        # Formule de Haversine
        a = math.sin(dlat / 2)**2 + math.cos(lat1_rad) * math.cos(lat2_rad) * math.sin(dlon / 2)**2
        c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))
        
        distance = R * c
        return distance
    
    def _get_station_coordinates(self, station_name: str) -> Optional[tuple]:
        """
        Récupère les coordonnées GPS d'une station
        
        Args:
            station_name: Nom de la station
        
        Returns:
            Tuple (latitude, longitude) ou None si non trouvé
        """
        return STATION_COORDINATES.get(station_name)
    
    def calculate_eta(
        self,
        bus_data: Dict[str, Any],
        station_arrival: Optional[str] = None
    ) -> Optional[float]:
        """
        Calcule l'ETA en minutes pour un bus
        
        Args:
            bus_data: Données du bus (format retourné par database)
            station_arrival: Nom de la station d'arrivée (optionnel, utilisé si présent dans bus_data)
        
        Returns:
            ETA en minutes ou None si le calcul n'est pas possible
        """
        if self.model is None:
            return None
        
        try:
            # Extraire les données nécessaires
            sensors = bus_data.get("sensors", {})
            gps = sensors.get("gps", {})
            dht22 = sensors.get("dht22", {})
            passengers = bus_data.get("passengers", {})
            
            # Données GPS
            current_lat = gps.get("latitude")
            current_lon = gps.get("longitude")
            current_speed = gps.get("speed", 0.0)
            
            # Température
            temperature = dht22.get("temperature")
            
            # Occupancy
            current_occupancy = passengers.get("count", 0)
            
            # Vérifier que nous avons les données minimales nécessaires
            if current_lat is None or current_lon is None:
                logger.debug("Données GPS manquantes pour le calcul ETA")
                return None
            
            # Calculer la distance restante
            distance_remaining_km = None
            
            # Essayer d'obtenir la station d'arrivée
            arrival_station = station_arrival or bus_data.get("station_arrival")
            if arrival_station:
                arrival_coords = self._get_station_coordinates(arrival_station)
                if arrival_coords:
                    distance_remaining_km = self._calculate_distance_km(
                        current_lat, current_lon,
                        arrival_coords[0], arrival_coords[1]
                    )
            
            # Si pas de distance calculée, utiliser une estimation basée sur la vitesse
            # (fallback si pas de station d'arrivée)
            if distance_remaining_km is None:
                # Estimation approximative: si le bus roule, on suppose qu'il a encore du chemin
                if current_speed > 0:
                    # Estimation basée sur une distance moyenne (5-10 km)
                    distance_remaining_km = 7.5
                else:
                    # Si le bus est arrêté, on ne peut pas estimer
                    logger.debug("Bus arrêté et pas de station d'arrivée - ETA non calculable")
                    return None
            
            # Obtenir la date/heure actuelle
            timestamp_str = bus_data.get("timestamp")
            if timestamp_str:
                try:
                    if isinstance(timestamp_str, str):
                        # Parser le timestamp ISO
                        if 'T' in timestamp_str:
                            date_part, time_part = timestamp_str.split('T')
                            time_part = time_part.split('.')[0]
                            current_time = datetime.strptime(f"{date_part}T{time_part}", "%Y-%m-%dT%H:%M:%S")
                        else:
                            current_time = datetime.fromisoformat(timestamp_str.replace('Z', '+00:00'))
                    else:
                        current_time = timestamp_str
                except Exception:
                    current_time = datetime.now()
            else:
                current_time = datetime.now()
            
            # Extraire day_of_week (0=Monday, 6=Sunday) et hour_of_day
            day_of_week = current_time.weekday()
            hour_of_day = current_time.hour
            
            # Calculer people_moving (approximation basée sur les changements récents)
            # Pour l'instant, on utilise une valeur par défaut basée sur l'occupancy
            # Dans un système réel, on pourrait suivre les changements d'occupancy
            people_moving = max(0, min(10, int(current_occupancy * 0.1)))  # Approximation
            
            # Valeurs par défaut si manquantes
            if temperature is None:
                temperature = 22.0  # Température moyenne par défaut
            
            if current_speed is None:
                current_speed = 0.0
            
            # Préparer les données pour le modèle
            input_data = {
                "day_of_week": day_of_week,
                "hour_of_day": hour_of_day,
                "distance_remaining_km": round(distance_remaining_km, 2),
                "current_speed_kmh": round(current_speed, 1),
                "temperature_c": round(temperature, 1),
                "people_moving": people_moving,
                "current_occupancy": current_occupancy
            }
            
            # Convertir en DataFrame
            input_df = pd.DataFrame([input_data])
            
            # Prédire l'ETA
            predicted_eta = self.model.predict(input_df)
            eta_minutes = float(predicted_eta[0])
            
            # S'assurer que l'ETA est positive
            eta_minutes = max(0.5, eta_minutes)  # Minimum 30 secondes
            
            logger.debug(f"ETA calculé: {eta_minutes:.2f} minutes pour {bus_data.get('bus_id')}")
            return round(eta_minutes, 2)
        
        except Exception as e:
            logger.error(f"❌ Erreur lors du calcul de l'ETA: {e}")
            return None
    
    def calculate_eta_for_buses(self, buses: list) -> Dict[str, float]:
        """
        Calcule l'ETA pour une liste de bus
        
        Args:
            buses: Liste de dictionnaires de données de bus
        
        Returns:
            Dictionnaire {bus_id: eta_minutes}
        """
        results = {}
        for bus in buses:
            bus_id = bus.get("bus_id")
            if bus_id:
                eta = self.calculate_eta(bus)
                if eta is not None:
                    results[bus_id] = eta
        return results

