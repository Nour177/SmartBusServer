# Guide d'utilisation - Système d'estimation ETA pour Smart Bus

Ce guide vous explique comment utiliser le système d'estimation de temps d'arrivée (ETA) basé sur le Machine Learning.

## 📋 Prérequis

- Python 3.8 ou supérieur
- Accès à Firebase Firestore (configuré)
- Les fichiers du projet SmartBusServer

---

## 🚀 Étapes d'installation et d'utilisation

### Étape 1 : Installer les dépendances

Installez toutes les dépendances nécessaires, y compris celles pour le Machine Learning :

```bash
pip install -r requirements.txt
```

Les nouvelles dépendances installées incluent :
- `pandas` - Pour la manipulation des données
- `scikit-learn` - Pour le modèle ML
- `joblib` - Pour sauvegarder/charger le modèle
- `numpy` - Pour les calculs numériques

---

### Étape 2 : Générer le dataset d'entraînement

Le modèle ML a besoin d'un dataset pour apprendre. Générez-le :

```bash
cd model
python dataset.py
```

Cela crée le fichier `smart_bus_dataset_randomized.csv` avec 2000 exemples de données.

**Résultat attendu :**
```
Count of data points per day of week (0=Mon, 6=Sun):
0    285
1    285
...
Saved to ./smart_bus_dataset_randomized.csv
```

---

### Étape 3 : Entraîner le modèle ML

Entraînez le modèle avec le dataset généré :

```bash
python train_model.py
```

**Résultat attendu :**
```
Training model... this might take a second...
------------------------------------------------
Model Trained Successfully!
Average Error: +/- X.XX minutes
------------------------------------------------
Model saved as 'model/bus_eta_model.pkl'
```

Le modèle est maintenant sauvegardé dans `model/bus_eta_model.pkl`.

**Note :** Le modèle doit être dans le dossier `model/` pour être détecté automatiquement.

---

### Étape 4 : Vérifier la configuration Firebase

Assurez-vous que votre fichier de configuration Firebase est correct :

```bash
# Vérifiez que firebase_config.py existe et est configuré
# Vérifiez que le fichier JSON de credentials Firebase est présent
```

---

### Étape 5 : Démarrer le serveur

Démarrez le serveur FastAPI :

```bash
python main.py
```

Ou avec uvicorn directement :

```bash
uvicorn main:app --host 0.0.0.0 --port 8000 --reload
```

**Vérification :**
- Le serveur démarre sur `http://localhost:8000`
- Vous devriez voir dans les logs : `✅ Modèle ETA chargé depuis model/bus_eta_model.pkl`
- Si le modèle n'est pas trouvé, vous verrez un avertissement mais le serveur fonctionnera quand même

**Test de santé :**
```bash
curl http://localhost:8000/api/health
```

---

### Étape 6 : Tester avec la simulation (Optionnel)

Pour tester le système sans matériel physique, utilisez le script de simulation :

```bash
python simulate_data.py
```

Le script va :
- Générer des données réalistes pour 2 bus
- Envoyer les données toutes les 5 secondes
- Simuler le mouvement des bus vers leurs stations d'arrivée
- Les données sont compatibles avec le calcul de l'ETA

**Arrêter la simulation :** Appuyez sur `Ctrl+C`

---

### Étape 7 : Accéder au dashboard

Ouvrez votre navigateur et allez à :

```
http://localhost:8000/dashboard/index.html
```

Vous devriez voir :
- Les bus actifs avec leur ETA affiché (badge bleu "ETA: X min (ML)")
- Les statistiques en temps réel

**Pages du dashboard :**
1. **index.html** - Vue d'ensemble avec ETA par bus
2. **bus.html** - Détails d'un bus avec ETA dans les statistiques
3. **second.html** - Statistiques globales avec ETA moyen

---

### Étape 8 : Vérifier l'ETA dans l'API

Testez l'API directement pour voir l'ETA calculé :

**Récupérer tous les bus avec ETA :**
```bash
curl http://localhost:8000/api/buses
```

**Récupérer un bus spécifique avec ETA :**
```bash
curl http://localhost:8000/api/latest?bus_id=Bus1
```

Vous devriez voir `"eta_minutes": X.XX` dans la réponse JSON.

---

## 🔍 Vérification et dépannage

### Le modèle n'est pas chargé

**Symptôme :** Avertissement dans les logs : `⚠️ Modèle ETA non trouvé`

**Solutions :**
1. Vérifiez que `model/bus_eta_model.pkl` existe
2. Si absent, exécutez `model/train_model.py` depuis le dossier `model/`
3. Vérifiez les permissions du fichier

### L'ETA n'apparaît pas dans le dashboard

**Vérifications :**
1. Le modèle est-il chargé ? (vérifiez les logs du serveur)
2. Les bus ont-ils des données GPS valides ?
3. Les bus ont-ils une `station_arrival` définie ?
4. Ouvrez la console du navigateur (F12) pour voir les erreurs

### L'ETA semble incorrect

**Causes possibles :**
1. Le modèle a été entraîné avec des données différentes
2. Les coordonnées GPS des stations ne correspondent pas
3. Les données simulées ne sont pas réalistes

**Solution :** Réentraînez le modèle avec des données plus représentatives

---

## 📊 Structure des données ETA

Le modèle ML utilise ces entrées pour calculer l'ETA :

- `day_of_week` (0-6) - Jour de la semaine
- `hour_of_day` (0-23) - Heure de la journée
- `distance_remaining_km` - Distance restante en km
- `current_speed_kmh` - Vitesse actuelle en km/h
- `temperature_c` - Température en °C
- `people_moving` - Nombre de personnes en mouvement
- `current_occupancy` - Occupation actuelle du bus

**Sortie :** `eta_minutes` - Temps d'arrivée estimé en minutes

---

## 🎯 Fonctionnalités disponibles

### Dans le dashboard

1. **index.html**
   - Badge ETA sur chaque carte de bus
   - Format : "ETA: X min (ML)"

2. **bus.html**
   - ETA dans les cartes de bus
   - ETA dans les statistiques détaillées (alerte info)

3. **second.html**
   - Carte statistique "ETA moyen (ML)"
   - Affichage du nombre de bus avec ETA disponible

### Dans l'API

- `/api/buses` - Retourne tous les bus avec leur ETA
- `/api/latest?bus_id=X` - Retourne le dernier état d'un bus avec ETA

---

## 📝 Notes importantes

1. **Le modèle doit être entraîné** avant que l'ETA soit disponible
2. **Les stations doivent avoir des coordonnées GPS** dans `eta_service.py`
3. **Les bus doivent avoir une `station_arrival`** pour calculer la distance
4. **L'ETA est calculé uniquement pour les bus actifs** (en ligne)

---

## 🔄 Mise à jour du modèle

Si vous voulez améliorer le modèle :

1. Collectez plus de données réelles
2. Mettez à jour `model/dataset.py` avec vos données
3. Réentraînez avec `model/train_model.py`
4. Redémarrez le serveur

---

## ✅ Checklist de vérification

- [ ] Dépendances installées (`pip install -r requirements.txt`)
- [ ] Dataset généré (`model/dataset.py`)
- [ ] Modèle entraîné (`model/train_model.py`)
- [ ] Fichier `model/bus_eta_model.pkl` existe
- [ ] Serveur démarre sans erreur
- [ ] Logs montrent "✅ Modèle ETA chargé"
- [ ] Dashboard accessible
- [ ] ETA visible dans le dashboard
- [ ] API retourne `eta_minutes` dans les réponses

---

## 🆘 Support

En cas de problème :
1. Vérifiez les logs du serveur
2. Vérifiez la console du navigateur (F12)
3. Testez l'API directement avec curl
4. Vérifiez que le modèle est bien chargé

---

**Bon test ! 🚌✨**




