# Serveur FastAPI - Smart Bus IoT

Serveur FastAPI pour recevoir et gérer les données du Smart Bus depuis la carte Raspberry Pi.
Les données sont stockées dans **Firebase Firestore** (cloud).

## 📋 Prérequis

- Python 3.8 ou supérieur
- Accès réseau entre la carte et le PC
- **Compte Firebase** avec Firestore activé
- **Fichier de credentials Firebase** (JSON téléchargé depuis Firebase Console)

## 🚀 Installation

1. **Créer un environnement virtuel (recommandé)**
   ```bash
   python -m venv venv
   
   # Windows
   venv\Scripts\activate
   
   # Linux/Mac
   source venv/bin/activate
   ```

2. **Configurer Firebase**
   - Créer un projet sur [Firebase Console](https://console.firebase.google.com/)
   - Activer **Firestore Database**
   - Télécharger le fichier JSON des credentials :
     - Aller dans **Project Settings** → **Service Accounts**
     - Cliquer sur **Generate New Private Key**
     - Télécharger le fichier JSON (ex: `smartbus-firebase-adminsdk.json`)
   - Placer le fichier JSON dans le dossier `server/`

3. **Configurer les variables d'environnement**
   ```bash
   # Copier le fichier d'exemple
   copy env.example .env  # Windows
   # ou
   cp env.example .env    # Linux/Mac
   ```
   
   Éditer `.env` et mettre le nom de votre fichier JSON :
   ```env
   FIREBASE_CREDENTIALS_PATH=smartbus-firebase-adminsdk.json
   FIRESTORE_COLLECTION=bus_data
   ```

4. **Installer les dépendances**
   ```bash
   pip install -r requirements.txt
   ```

## ▶️ Démarrage

### Mode développement (avec rechargement automatique)
```bash
python main.py
```

Ou avec uvicorn directement :
```bash
uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

### Mode production
```bash
uvicorn main:app --host 0.0.0.0 --port 8000
```

## 🌐 Accès

- **API Documentation (Swagger)** : http://localhost:8000/docs
- **Dashboard** : http://localhost:8000/dashboard
- **Health Check** : http://localhost:8000/api/health

## 📡 Endpoints API

### `GET /api/health`
Vérifie que le serveur fonctionne.

### `POST /api/data`
Reçoit les données du Smart Bus.
- **Body** : JSON avec les données des capteurs
- **Response** : Confirmation de réception

### `GET /api/latest?bus_id=Bus1`
Récupère la dernière donnée reçue.
- **Query params** : `bus_id` (optionnel)

### `GET /api/history?bus_id=Bus1&limit=100&offset=0`
Récupère l'historique des données.
- **Query params** :
  - `bus_id` (optionnel)
  - `limit` (défaut: 100)
  - `offset` (défaut: 0)

### `GET /api/stats?bus_id=Bus1`
Récupère les statistiques.
- **Query params** : `bus_id` (optionnel)

## 🔧 Configuration

### Trouver l'adresse IP de votre PC

**Windows** :
```bash
ipconfig
```
Cherchez l'adresse IPv4 (ex: 192.168.1.100)

**Linux/Mac** :
```bash
ifconfig
# ou
ip addr
```

### Configurer la carte

Dans `config/config.json` sur la carte, mettre :
```json
{
  "server": {
    "enabled": true,
    "url": "http://VOTRE_IP_PC:8000",
    "timeout": 5,
    "retry_count": 3,
    "bus_id": "Bus1"
  }
}
```

## 🔥 Firewall

Assurez-vous que le port 8000 est ouvert dans le firewall Windows :

```powershell
# Ouvrir le port 8000
New-NetFirewallRule -DisplayName "Smart Bus API" -Direction Inbound -LocalPort 8000 -Protocol TCP -Action Allow
```

## 📊 Base de données Firebase

Les données sont stockées dans **Firebase Firestore** (cloud).

### Structure Firestore

**Collection** : `bus_data` (configurable dans `.env`)

**Structure d'un document** :
```json
{
  "timestamp": "2025-01-17T10:00:00",
  "bus_id": "Bus1",
  "passenger_count": 3,
  "passenger_max": 10,
  "is_full": false,
  "sensors": {
    "gps": {...},
    "dht22": {...},
    "mpu9250": {...},
    "ultrasonic_entry": {...},
    "ultrasonic_exit": {...}
  },
  "passengers": {
    "count": 3,
    "max": 10,
    "is_full": false
  },
  "created_at": "2025-01-17T10:00:00"
}
```

### Voir les données dans Firebase

1. Aller sur [Firebase Console](https://console.firebase.google.com/)
2. Sélectionner votre projet
3. Aller dans **Firestore Database**
4. Voir la collection `bus_data`

### Index Firestore recommandés

Pour améliorer les performances, créez ces index dans Firebase Console :
- `timestamp` (descending)
- `bus_id` + `timestamp` (composite)

## 🐛 Dépannage

1. **Le serveur ne démarre pas**
   - Vérifiez que le port 8000 n'est pas déjà utilisé
   - Vérifiez que Python 3.8+ est installé
   - **Vérifiez que le fichier JSON Firebase est présent et correct**
   - Vérifiez que le fichier `.env` est configuré

2. **Erreur Firebase**
   - Vérifiez que le fichier JSON des credentials est valide
   - Vérifiez que Firestore est activé dans Firebase Console
   - Vérifiez que le chemin dans `.env` est correct
   - Vérifiez votre connexion Internet (Firebase nécessite Internet)

3. **La carte ne peut pas se connecter**
   - Vérifiez l'adresse IP du PC
   - Vérifiez que le firewall autorise le port 8000
   - Vérifiez que le serveur est démarré avec `--host 0.0.0.0`

4. **Aucune donnée reçue**
   - Vérifiez les logs du serveur
   - Testez avec curl ou Postman
   - Vérifiez la configuration sur la carte
   - Vérifiez que les données apparaissent dans Firebase Console

## 📝 Test avec curl

```bash
# Health check
curl http://localhost:8000/api/health

# Envoyer des données de test
curl -X POST http://localhost:8000/api/data \
  -H "Content-Type: application/json" \
  -d '{
    "timestamp": "2025-01-17T10:00:00",
    "bus_id": "Bus1",
    "sensors": {},
    "passengers": {
      "count": 3,
      "max": 10,
      "is_full": false
    }
  }'

# Récupérer les dernières données
curl http://localhost:8000/api/latest
```

## 🎮 Simulation de données (pour tester le dashboard)

Pour tester le dashboard sans avoir besoin d'une carte physique, vous pouvez utiliser le script de simulation :

```bash
# Démarrer la simulation (génère des données toutes les 5 secondes)
python simulate_data.py
```

### Configuration de la simulation

Vous pouvez modifier les paramètres dans `simulate_data.py` :
- `NUM_BUSES` : Nombre de bus à simuler (défaut: 2)
- `SEND_INTERVAL` : Intervalle entre chaque envoi en secondes (défaut: 5)
- `DURATION_MINUTES` : Durée de la simulation (0 = infini, défaut: 10)

### Exemple d'utilisation

```bash
# Simulation avec 3 bus pendant 5 minutes
# Modifiez NUM_BUSES=3 et DURATION_MINUTES=5 dans simulate_data.py
python simulate_data.py
```

La simulation génère des données réalistes avec :
- ✅ Variation des passagers (montées/descentes)
- ✅ Mouvement GPS progressif
- ✅ Variations de vitesse
- ✅ Température et humidité variables
- ✅ Données de capteurs cohérentes

**Note** : Assurez-vous que le serveur est démarré avant de lancer la simulation.

