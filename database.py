"""
Gestion de Firebase Firestore pour stocker les données du Smart Bus
Structure selon firebase/firebase.py:
- Collection "buses" avec documents bus (busId, plateNumber, routeId, capacityMax)
- Sous-collection "telemetry" pour chaque bus avec les données de télémétrie
"""

import logging
from datetime import datetime
from typing import Optional, List, Dict, Any
from google.cloud.firestore import Query
from firebase_admin import firestore

from models import BusData
from firebase_config import get_firestore_client

logger = logging.getLogger(__name__)


class Database:
    """Classe pour gérer Firebase Firestore selon la structure définie dans firebase/firebase.py"""
    
    def __init__(self):
        """
        Initialise la connexion à Firebase Firestore
        """
        try:
            self.db = get_firestore_client()
            # Dictionnaire pour stocker l'occupation précédente de chaque bus (pour calculer peopleIn/peopleOut)
            self._previous_occupancy = {}
            logger.info("✅ Connexion à Firestore établie - Structure: buses collection + telemetry subcollection")
        except Exception as e:
            logger.error(f"❌ Erreur de connexion à Firestore: {e}")
            raise
    
    def is_connected(self) -> bool:
        """Vérifie si Firestore est connecté"""
        return self.db is not None
    
    def _ensure_bus_exists(self, bus_id: str, capacity_max: int):
        """
        Crée ou met à jour le document bus dans la collection "buses"
        
        Args:
            bus_id: ID du bus
            capacity_max: Capacité maximale du bus
        """
        try:
            bus_ref = self.db.collection("buses").document(bus_id)
            bus_doc = bus_ref.get()
            
            if not bus_doc.exists:
                # Créer le bus s'il n'existe pas
                bus_ref.set({
                    "busId": bus_id,
                    "plateNumber": f"PLATE-{bus_id}",  # Valeur par défaut, peut être mis à jour plus tard
                    "routeId": "R01",  # Valeur par défaut, peut être mis à jour plus tard
                    "capacityMax": capacity_max
                })
                logger.debug(f"Bus {bus_id} créé dans la collection buses")
        except Exception as e:
            logger.warning(f"Erreur lors de la vérification/création du bus {bus_id}: {e}")
    
    def insert_data(self, data: BusData):
        """
        Insère une nouvelle donnée dans Firestore selon la structure Firebase
        - Crée/met à jour le bus dans la collection "buses"
        - Ajoute les données de télémetrie dans la sous-collection "telemetry"
        
        Args:
            data: Données du bus à insérer
        """
        try:
            # S'assurer que le bus existe dans la collection "buses"
            self._ensure_bus_exists(data.bus_id, data.passengers.max)
            
            # Préparer les données de télémetrie selon la structure définie dans firebase/firebase.py
            gps_lat = data.sensors.gps.latitude if data.sensors.gps else None
            gps_lng = data.sensors.gps.longitude if data.sensors.gps else None
            speed = data.sensors.gps.speed if data.sensors.gps else 0.0
            temperature = data.sensors.dht22.temperature if data.sensors.dht22 else None
            humidity = data.sensors.dht22.humidity if data.sensors.dht22 else None
            
            # Calculer peopleIn et peopleOut en comparant avec l'occupation précédente
            previous_occupancy = self._previous_occupancy.get(data.bus_id, data.passengers.count)
            current_occupancy = data.passengers.count
            
            if current_occupancy > previous_occupancy:
                people_in = current_occupancy - previous_occupancy
                people_out = 0
            elif current_occupancy < previous_occupancy:
                people_in = 0
                people_out = previous_occupancy - current_occupancy
            else:
                people_in = 0
                people_out = 0
            
            # Mettre à jour l'occupation précédente
            self._previous_occupancy[data.bus_id] = current_occupancy
            
            # Extraire les données d'accélération, gyroscope et magnétomètre
            acc = None
            gyro = None
            magnetic = None
            
            if data.sensors.mpu9250:
                if data.sensors.mpu9250.accelerometer:
                    acc = {
                        "x": data.sensors.mpu9250.accelerometer.get("x", 0),
                        "y": data.sensors.mpu9250.accelerometer.get("y", 0),
                        "z": data.sensors.mpu9250.accelerometer.get("z", 0)
                    }
                if data.sensors.mpu9250.gyroscope:
                    gyro = {
                        "x": data.sensors.mpu9250.gyroscope.get("x", 0),
                        "y": data.sensors.mpu9250.gyroscope.get("y", 0),
                        "z": data.sensors.mpu9250.gyroscope.get("z", 0)
                    }
                if data.sensors.mpu9250.magnetometer:
                    magnetic = {
                        "x": data.sensors.mpu9250.magnetometer.get("x", 0),
                        "y": data.sensors.mpu9250.magnetometer.get("y", 0),
                        "z": data.sensors.mpu9250.magnetometer.get("z", 0)
                    }
            
            # Déterminer le statut du bus
            status = "moving" if speed and speed > 0 else "stopped"
            if data.passengers.is_full:
                status = "full"
            
            # Créer le document de télémetrie
            telemetry_data = {
                "timestamp": firestore.SERVER_TIMESTAMP,
                "gps": {"lat": gps_lat, "lng": gps_lng} if gps_lat is not None and gps_lng is not None else None,
                "speed": speed,
                "temperature": temperature,
                "humidity": humidity,  # Ajouter l'humidité
                "peopleIn": people_in,
                "peopleOut": people_out,
                "currentOccupancy": data.passengers.count,
                "acceleration": acc,
                "gyro": gyro,
                "magnetic": magnetic,
                "status": status,
                "station_departure": getattr(data, 'station_departure', None),
                "station_arrival": getattr(data, 'station_arrival', None),
                "expected_arrival_time": getattr(data, 'expected_arrival_time', None),
                "actual_arrival_time": getattr(data, 'actual_arrival_time', None)
            }
            
            # Ajouter dans la sous-collection telemetry du bus
            # Utiliser un timestamp comme ID du document pour faciliter les requêtes
            timestamp_str = datetime.utcnow().isoformat()
            telemetry_ref = (
                self.db.collection("buses")
                .document(data.bus_id)
                .collection("telemetry")
                .document(timestamp_str)
            )
            
            telemetry_ref.set(telemetry_data)
            
            logger.debug(f"✅ Télémetrie ajoutée pour {data.bus_id} à {timestamp_str}")
        
        except Exception as e:
            logger.error(f"❌ Erreur lors de l'insertion dans Firestore: {e}")
            raise
    
    def get_latest(self, bus_id: Optional[str] = None) -> Optional[Dict[str, Any]]:
        """
        Récupère la dernière donnée depuis Firestore (sous-collection telemetry)
        
        Args:
            bus_id: ID du bus (optionnel)
        
        Returns:
            Dernière donnée ou None
        """
        try:
            if bus_id:
                # Récupérer depuis la sous-collection telemetry du bus spécifié
                telemetry_ref = (
                    self.db.collection("buses")
                    .document(bus_id)
                    .collection("telemetry")
                )
                
                query = telemetry_ref.order_by("timestamp", direction=Query.DESCENDING).limit(1)
                docs = query.stream()
                
                for doc in docs:
                    return self._telemetry_doc_to_dict(doc, bus_id)
                
                return None
            else:
                # Sans bus_id, récupérer la dernière télémetrie de tous les buses
                # On doit parcourir tous les buses et trouver la plus récente
                buses_ref = self.db.collection("buses")
                buses = buses_ref.stream()
                
                latest_doc = None
                latest_timestamp = None
                
                for bus_doc in buses:
                    bus_id_current = bus_doc.id
                    telemetry_ref = bus_doc.reference.collection("telemetry")
                    query = telemetry_ref.order_by("timestamp", direction=Query.DESCENDING).limit(1)
                    docs = query.stream()
                    
                    for doc in docs:
                        doc_data = doc.to_dict()
                        doc_timestamp = doc_data.get("timestamp")
                        if doc_timestamp and (latest_timestamp is None or doc_timestamp > latest_timestamp):
                            latest_timestamp = doc_timestamp
                            latest_doc = (doc, bus_id_current)
                
                if latest_doc:
                    return self._telemetry_doc_to_dict(latest_doc[0], latest_doc[1])
                
                return None
        
        except Exception as e:
            logger.error(f"❌ Erreur lors de la récupération des dernières données: {e}")
            raise
    
    def get_history(
        self, 
        bus_id: Optional[str] = None, 
        limit: int = 100, 
        offset: int = 0
    ) -> List[Dict[str, Any]]:
        """
        Récupère l'historique des données depuis Firestore (sous-collection telemetry)
        
        Args:
            bus_id: ID du bus (optionnel)
            limit: Nombre maximum de résultats
            offset: Nombre de résultats à ignorer (pour pagination)
        
        Returns:
            Liste des données historiques
        """
        try:
            if bus_id:
                # Récupérer depuis la sous-collection telemetry du bus spécifié
                telemetry_ref = (
                    self.db.collection("buses")
                    .document(bus_id)
                    .collection("telemetry")
                )
                
                query = telemetry_ref.order_by("timestamp", direction=Query.DESCENDING)
                docs = query.limit(limit + offset).stream()
                
                results = []
                for i, doc in enumerate(docs):
                    if i >= offset:
                        results.append(self._telemetry_doc_to_dict(doc, bus_id))
                
                return results
            else:
                # Sans bus_id, récupérer l'historique de tous les buses
                buses_ref = self.db.collection("buses")
                buses = buses_ref.stream()
                
                all_results = []
                for bus_doc in buses:
                    bus_id_current = bus_doc.id
                    telemetry_ref = bus_doc.reference.collection("telemetry")
                    query = telemetry_ref.order_by("timestamp", direction=Query.DESCENDING).limit(limit)
                    docs = query.stream()
                    
                    for doc in docs:
                        all_results.append(self._telemetry_doc_to_dict(doc, bus_id_current))
                
                # Trier par timestamp décroissant et limiter
                all_results.sort(key=lambda x: x.get("timestamp", ""), reverse=True)
                return all_results[offset:offset + limit]
        
        except Exception as e:
            logger.error(f"❌ Erreur lors de la récupération de l'historique: {e}")
            raise
    
    def get_stats(self, bus_id: Optional[str] = None) -> Dict[str, Any]:
        """
        Récupère les statistiques depuis Firestore (sous-collection telemetry)
        
        Args:
            bus_id: ID du bus (optionnel)
        
        Returns:
            Statistiques (nombre total, moyenne passagers, etc.)
        """
        try:
            total_records = 0
            passenger_counts = []
            full_count = 0
            
            if bus_id:
                # Statistiques pour un bus spécifique
                telemetry_ref = (
                    self.db.collection("buses")
                    .document(bus_id)
                    .collection("telemetry")
                )
                
                docs = telemetry_ref.stream()
                
                for doc in docs:
                    data = doc.to_dict()
                    total_records += 1
                    occupancy = data.get('currentOccupancy', 0)
                    passenger_counts.append(occupancy)
                    if data.get('status') == 'full':
                        full_count += 1
            else:
                # Statistiques pour tous les buses
                buses_ref = self.db.collection("buses")
                buses = buses_ref.stream()
                
                for bus_doc in buses:
                    telemetry_ref = bus_doc.reference.collection("telemetry")
                    docs = telemetry_ref.stream()
                    
                    for doc in docs:
                        data = doc.to_dict()
                        total_records += 1
                        occupancy = data.get('currentOccupancy', 0)
                        passenger_counts.append(occupancy)
                        if data.get('status') == 'full':
                            full_count += 1
            
            avg_passengers = sum(passenger_counts) / len(passenger_counts) if passenger_counts else 0
            max_passengers = max(passenger_counts) if passenger_counts else 0
            min_passengers = min(passenger_counts) if passenger_counts else 0
            
            return {
                "total_records": total_records,
                "avg_passengers": round(avg_passengers, 2),
                "max_passengers": max_passengers,
                "min_passengers": min_passengers,
                "full_count": full_count,
                "bus_id": bus_id or "all"
            }
        
        except Exception as e:
            logger.error(f"❌ Erreur lors de la récupération des statistiques: {e}")
            raise
    
    def _get_bus_capacity(self, bus_id: str) -> Optional[int]:
        """
        Récupère la capacité maximale du bus depuis le document bus
        
        Args:
            bus_id: ID du bus
        
        Returns:
            Capacité maximale ou None
        """
        try:
            bus_ref = self.db.collection("buses").document(bus_id)
            bus_doc = bus_ref.get()
            if bus_doc.exists:
                bus_data = bus_doc.to_dict()
                return bus_data.get("capacityMax")
        except Exception as e:
            logger.warning(f"Erreur lors de la récupération de la capacité du bus {bus_id}: {e}")
        return None
    
    def _is_bus_online(self, timestamp_str: str, timeout_minutes: int = 5) -> bool:
        """
        Détermine si un bus est en ligne basé sur l'âge de sa dernière donnée
        
        Args:
            timestamp_str: Timestamp ISO de la dernière donnée
            timeout_minutes: Nombre de minutes avant de considérer le bus hors ligne (défaut: 5)
        
        Returns:
            True si le bus est en ligne, False sinon
        """
        try:
            if timestamp_str is None:
                return False
            
            # Convertir le timestamp en datetime
            if isinstance(timestamp_str, str):
                # Parser le format ISO (ex: "2025-01-17T14:30:00" ou "2025-01-17T14:30:00.123456")
                try:
                    # Format simple sans timezone
                    if 'T' in timestamp_str:
                        date_part, time_part = timestamp_str.split('T')
                        time_part = time_part.split('.')[0]  # Enlever les microsecondes
                        last_update = datetime.strptime(f"{date_part}T{time_part}", "%Y-%m-%dT%H:%M:%S")
                    else:
                        last_update = datetime.fromisoformat(timestamp_str.replace('Z', '+00:00'))
                except (ValueError, AttributeError):
                    # Si le parsing échoue, considérer comme hors ligne
                    return False
            else:
                last_update = timestamp_str
            
            # Calculer la différence avec maintenant
            now = datetime.utcnow()
            if hasattr(last_update, 'replace'):
                # Si c'est un datetime avec timezone, le convertir en UTC naïf
                if hasattr(last_update, 'tzinfo') and last_update.tzinfo is not None:
                    last_update = last_update.replace(tzinfo=None)
            
            time_diff = (now - last_update).total_seconds() / 60  # en minutes
            
            return time_diff <= timeout_minutes
        except Exception as e:
            logger.warning(f"Erreur lors de la vérification du statut en ligne: {e}")
            return False
    
    def _telemetry_doc_to_dict(self, doc, bus_id: str) -> Dict[str, Any]:
        """
        Convertit un document de télémetrie Firestore en dictionnaire
        
        Args:
            doc: Document Firestore de télémetrie
            bus_id: ID du bus
        
        Returns:
            Dictionnaire avec les données formatées
        """
        data = doc.to_dict()
        
        # Convertir le timestamp si c'est un objet Firestore
        timestamp = data.get("timestamp")
        if hasattr(timestamp, 'isoformat'):
            timestamp = timestamp.isoformat()
        elif timestamp is None:
            timestamp = doc.id  # Utiliser l'ID du document comme fallback
        
        # Récupérer la capacité maximale depuis le document bus
        capacity_max = self._get_bus_capacity(bus_id)
        
        # Vérifier si le bus est en ligne
        is_online = self._is_bus_online(timestamp)
        
        return {
            "id": doc.id,
            "timestamp": timestamp,
            "bus_id": bus_id,
            "is_online": is_online,  # Ajouter le statut en ligne/hors ligne
            "gps": data.get("gps"),
            "speed": data.get("speed", 0),
            "temperature": data.get("temperature"),
            "humidity": data.get("humidity"),  # Ajouter l'humidité
            "peopleIn": data.get("peopleIn", 0),
            "peopleOut": data.get("peopleOut", 0),
            "currentOccupancy": data.get("currentOccupancy", 0),
            "acceleration": data.get("acceleration"),
            "gyro": data.get("gyro"),
            "magnetic": data.get("magnetic"),
            "status": data.get("status", "unknown"),
            "station_departure": data.get("station_departure"),
            "station_arrival": data.get("station_arrival"),
            "expected_arrival_time": data.get("expected_arrival_time"),
            "actual_arrival_time": data.get("actual_arrival_time"),
            "passengers": {
                "count": data.get("currentOccupancy", 0),
                "max": capacity_max,  # Récupéré depuis le document bus
                "is_full": data.get("status") == "full"
            },
            "sensors": {
                "gps": {
                    "latitude": data.get("gps", {}).get("lat") if data.get("gps") else None,
                    "longitude": data.get("gps", {}).get("lng") if data.get("gps") else None,
                    "speed": data.get("speed", 0)
                },
                "dht22": {
                    "temperature": data.get("temperature"),
                    "humidity": data.get("humidity")  # Ajouter l'humidité
                },
                "mpu9250": {
                    "accelerometer": data.get("acceleration"),
                    "gyroscope": data.get("gyro"),
                    "magnetometer": data.get("magnetic")
                }
            }
        }
    
    def get_all_buses_status(self) -> List[Dict[str, Any]]:
        """
        Récupère tous les bus avec leur dernière donnée et leur statut (en ligne/hors ligne)
        
        Returns:
            Liste des bus avec leur statut
        """
        try:
            buses_ref = self.db.collection("buses")
            buses = buses_ref.stream()
            
            all_buses = []
            for bus_doc in buses:
                bus_id = bus_doc.id
                bus_data = bus_doc.to_dict()
                
                # Récupérer la dernière télémetrie
                telemetry_ref = bus_doc.reference.collection("telemetry")
                query = telemetry_ref.order_by("timestamp", direction=Query.DESCENDING).limit(1)
                docs = list(query.stream())
                
                if docs:
                    # Il y a des données de télémetrie
                    latest_data = self._telemetry_doc_to_dict(docs[0], bus_id)
                    all_buses.append(latest_data)
                else:
                    # Pas de données de télémetrie, le bus est hors ligne
                    all_buses.append({
                        "bus_id": bus_id,
                        "is_online": False,
                        "timestamp": None,
                        "passengers": {
                            "count": 0,
                            "max": bus_data.get("capacityMax"),
                            "is_full": False
                        },
                        "sensors": {
                            "gps": None,
                            "dht22": None,
                            "mpu9250": None
                        },
                        "status": "offline"
                    })
            
            return all_buses
        
        except Exception as e:
            logger.error(f"❌ Erreur lors de la récupération de tous les bus: {e}")
            raise
    
    def close(self):
        """Ferme la connexion (Firestore n'a pas besoin de fermeture explicite)"""
        logger.info("Connexion Firestore fermée (pas d'action nécessaire)")
