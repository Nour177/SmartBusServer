# Guide : ML sur la carte vs serveur

## 🎯 Recommandation : **GARDER LE ML CÔTÉ SERVEUR**

### Pourquoi ?

1. **Ressources limitées sur Raspberry Pi**
   - Le modèle ML nécessite pandas, scikit-learn, joblib (plusieurs MB)
   - Calculs plus lents sur processeur ARM
   - Risque de surcharge mémoire

2. **Maintenance simplifiée**
   - Un seul endroit pour mettre à jour le modèle
   - Pas besoin de mettre à jour toutes les cartes
   - Débogage plus facile

3. **Performance**
   - Le serveur est plus puissant
   - Calculs plus rapides
   - Pas de problème de mémoire

4. **Latence négligeable**
   - Le calcul ML prend ~10-50ms
   - La latence réseau est similaire
   - L'ETA est mis à jour toutes les 5-10 secondes de toute façon

---

## 📊 Architecture actuelle (recommandée)

```
┌─────────────┐         ┌──────────────┐         ┌─────────────┐
│  Raspberry  │  ────> │   Serveur    │  ────> │  Dashboard  │
│     Pi      │  Données│  (ML ETA)    │  ETA   │             │
└─────────────┘         └──────────────┘         └─────────────┘
```

**Flux :**
1. Carte envoie données capteurs → Serveur
2. Serveur calcule ETA avec ML
3. Serveur stocke données + ETA
4. Dashboard affiche ETA

---

## 🔧 Si vous voulez quand même mettre ML sur la carte

### Option 1 : Version légère (recommandée si nécessaire)

Créer un script minimal sur la carte qui utilise une API REST du serveur :

```python
# Sur la carte Raspberry Pi
import requests
import json

def calculate_eta_on_server(sensor_data, server_url="http://votre-serveur:8000"):
    """
    Envoie les données au serveur qui calcule l'ETA
    """
    try:
        response = requests.post(
            f"{server_url}/api/calculate-eta",
            json=sensor_data,
            timeout=2
        )
        if response.ok:
            result = response.json()
            return result.get("eta_minutes")
    except Exception as e:
        print(f"Erreur calcul ETA: {e}")
    return None

# Utilisation
sensor_data = {
    "bus_id": "BUS001",
    "sensors": {
        "gps": {"latitude": 36.8065, "longitude": 10.1815, "speed": 45.0},
        "dht22": {"temperature": 25.0}
    },
    "passengers": {"count": 15, "max": 50},
    "station_arrival": "Tunis Centre"
}

eta = calculate_eta_on_server(sensor_data)
if eta:
    print(f"ETA: {eta} minutes")
```

### Option 2 : ML directement sur la carte (non recommandé)

**⚠️ Nécessite :**
- Installation de pandas, scikit-learn, joblib sur la carte
- Copie du modèle `.pkl` sur chaque carte
- Mise à jour manuelle de toutes les cartes si le modèle change

**Code minimal :**

```python
# Sur la carte Raspberry Pi
import joblib
import pandas as pd
from datetime import datetime
import math

# Charger le modèle (une seule fois au démarrage)
MODEL_PATH = "/path/to/bus_eta_model.pkl"
model = joblib.load(MODEL_PATH)

def calculate_distance_km(lat1, lon1, lat2, lon2):
    """Formule de Haversine"""
    R = 6371.0
    lat1_rad = math.radians(lat1)
    lon1_rad = math.radians(lon1)
    lat2_rad = math.radians(lat2)
    lon2_rad = math.radians(lon2)
    dlat = lat2_rad - lat1_rad
    dlon = lon2_rad - lon1_rad
    a = math.sin(dlat/2)**2 + math.cos(lat1_rad) * math.cos(lat2_rad) * math.sin(dlon/2)**2
    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1-a))
    return R * c

def calculate_eta_on_card(sensor_data, station_coords):
    """
    Calcule l'ETA directement sur la carte
    """
    try:
        gps = sensor_data["sensors"]["gps"]
        dht22 = sensor_data["sensors"]["dht22"]
        passengers = sensor_data["passengers"]
        
        # Calculer distance
        current_lat = gps["latitude"]
        current_lon = gps["longitude"]
        arrival_lat, arrival_lon = station_coords
        distance_km = calculate_distance_km(
            current_lat, current_lon,
            arrival_lat, arrival_lon
        )
        
        # Préparer données pour le modèle
        now = datetime.now()
        input_data = {
            "day_of_week": now.weekday(),
            "hour_of_day": now.hour,
            "distance_remaining_km": round(distance_km, 2),
            "current_speed_kmh": round(gps.get("speed", 0), 1),
            "temperature_c": round(dht22.get("temperature", 22), 1),
            "people_moving": max(0, min(10, int(passengers.get("count", 0) * 0.1))),
            "current_occupancy": passengers.get("count", 0)
        }
        
        # Prédire
        input_df = pd.DataFrame([input_data])
        predicted_eta = model.predict(input_df)
        eta_minutes = max(0.5, float(predicted_eta[0]))
        
        return round(eta_minutes, 2)
    except Exception as e:
        print(f"Erreur calcul ETA: {e}")
        return None

# Utilisation
STATION_COORDS = {
    "Tunis Centre": (36.8065, 10.1815),
    # ... autres stations
}

sensor_data = {
    "sensors": {
        "gps": {"latitude": 36.8065, "longitude": 10.1815, "speed": 45.0},
        "dht22": {"temperature": 25.0}
    },
    "passengers": {"count": 15, "max": 50}
}

eta = calculate_eta_on_card(sensor_data, STATION_COORDS["Tunis Centre"])
print(f"ETA calculé sur la carte: {eta} minutes")
```

---

## ✅ Conclusion

**Recommandation finale : GARDER LE ML CÔTÉ SERVEUR**

- ✅ Plus simple à maintenir
- ✅ Meilleures performances
- ✅ Mise à jour centralisée
- ✅ Pas de problème de ressources

Le calcul ML côté serveur est déjà implémenté et fonctionne bien. La latence est négligeable et l'architecture est plus robuste.

---

## 🔄 Si vous voulez quand même tester côté carte

1. Copiez `model/bus_eta_model.pkl` sur la carte
2. Installez les dépendances : `pip install pandas scikit-learn joblib numpy`
3. Utilisez le code de l'Option 2 ci-dessus
4. **Attention** : Cela peut ralentir la carte et consommer plus de mémoire

