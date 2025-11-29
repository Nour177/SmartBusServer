"""
Modèles Pydantic pour valider les données reçues du Smart Bus
"""

from pydantic import BaseModel, Field
from typing import Optional, Dict, Any
from datetime import datetime


class GPSData(BaseModel):
    """Données GPS"""
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    altitude: Optional[float] = None
    speed: Optional[float] = None
    fix_quality: Optional[int] = None
    satellites: Optional[int] = None
    timestamp: Optional[str] = None


class DHT22Data(BaseModel):
    """Données du capteur DHT22 (température et humidité)"""
    temperature: Optional[float] = None
    humidity: Optional[float] = None


class MPU9250Data(BaseModel):
    """Données du capteur MPU9250 (accéléromètre, gyroscope, magnétomètre)"""
    accelerometer: Optional[Dict[str, float]] = None
    gyroscope: Optional[Dict[str, float]] = None
    magnetometer: Optional[Dict[str, float]] = None
    temperature: Optional[float] = None


class UltrasonicData(BaseModel):
    """Données du capteur ultrasonique"""
    distance: Optional[float] = None
    door_type: Optional[str] = None  # 'entree' ou 'sortie'


class PassengersData(BaseModel):
    """Données sur les passagers"""
    count: int = Field(ge=0, description="Nombre actuel de passagers")
    max: int = Field(gt=0, description="Capacité maximale")
    is_full: bool = Field(description="Indique si le bus est plein")


class SensorsData(BaseModel):
    """Données de tous les capteurs"""
    gps: Optional[GPSData] = None
    dht22: Optional[DHT22Data] = None
    mpu9250: Optional[MPU9250Data] = None
    ultrasonic_entry: Optional[UltrasonicData] = None
    ultrasonic_exit: Optional[UltrasonicData] = None


class BusData(BaseModel):
    """Structure complète des données du Smart Bus"""
    timestamp: str = Field(description="Horodatage ISO de la collecte")
    bus_id: str = Field(default="Bus1", description="Identifiant du bus")
    sensors: SensorsData = Field(description="Données de tous les capteurs")
    passengers: PassengersData = Field(description="Données sur les passagers")
    station_departure: Optional[str] = Field(default=None, description="Station de départ")
    station_arrival: Optional[str] = Field(default=None, description="Station d'arrivée")
    expected_arrival_time: Optional[str] = Field(default=None, description="Heure d'arrivée prévue (ISO)")
    actual_arrival_time: Optional[str] = Field(default=None, description="Heure d'arrivée réelle (ISO)")
    
    class Config:
        json_schema_extra = {
            "example": {
                "timestamp": "2025-01-17T10:30:00",
                "bus_id": "Bus1",
                "sensors": {
                    "gps": {
                        "latitude": 48.8566,
                        "longitude": 2.3522,
                        "altitude": 35.0,
                        "speed": 50.5,
                        "fix_quality": 2,
                        "satellites": 8
                    },
                    "dht22": {
                        "temperature": 22.5,
                        "humidity": 45.0
                    },
                    "mpu9250": {
                        "accelerometer": {"x": 0.1, "y": 0.2, "z": 9.8},
                        "gyroscope": {"x": 0.0, "y": 0.0, "z": 0.0}
                    },
                    "ultrasonic_entry": {
                        "distance": 5.0,
                        "door_type": "entree"
                    },
                    "ultrasonic_exit": {
                        "distance": 10.0,
                        "door_type": "sortie"
                    }
                },
                "passengers": {
                    "count": 3,
                    "max": 10,
                    "is_full": False
                }
            }
        }

