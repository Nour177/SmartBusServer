"""
Serveur FastAPI pour recevoir les données du Smart Bus IoT
À exécuter sur le PC pour recevoir les données de la carte Raspberry Pi
"""

from fastapi import FastAPI, HTTPException
from fastapi.responses import HTMLResponse, RedirectResponse, FileResponse
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
from datetime import datetime
from typing import List, Optional
import logging
from pathlib import Path

from models import BusData
from database import Database
from eta_service import ETAService

# Configuration du logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Initialisation de la base de données et du service ETA (globaux)
db = None
eta_service = None

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Gestion du cycle de vie de l'application"""
    # Startup
    global db, eta_service
    db = Database()
    eta_service = ETAService()
    logger.info("🚀 Serveur Smart Bus démarré")
    yield
    # Shutdown
    if db:
        db.close()
        logger.info("🛑 Serveur arrêté proprement")

# Initialisation de FastAPI
app = FastAPI(
    title="Smart Bus IoT API",
    description="API pour recevoir et gérer les données du Smart Bus",
    version="1.0.0",
    lifespan=lifespan
)

# Configuration CORS pour permettre les requêtes depuis la carte
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # En production, spécifier les origines autorisées
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Servir les fichiers statiques du dashboard
dashboard_path = Path(__file__).parent / "dashboard"
try:
    app.mount("/dashboard", StaticFiles(directory=str(dashboard_path), html=True), name="dashboard")
except Exception as e:
    logger.warning(f"Could not mount static files: {e}")


@app.get("/", response_class=RedirectResponse)
async def root():
    """Redirige vers le dashboard"""
    return RedirectResponse(url="/dashboard/index.html")


@app.get("/api/health")
async def health_check():
    """Vérifie que le serveur fonctionne"""
    return {
        "status": "healthy",
        "timestamp": datetime.now().isoformat(),
        "database": "connected" if db and db.is_connected() else "disconnected"
    }


@app.post("/api/data", status_code=202)
async def receive_data(data: BusData):
    """
    Reçoit les données du Smart Bus depuis la carte
    OPTIMISÉ : Répond immédiatement (202 Accepted) et traite Firebase en arrière-plan
    
    Args:
        data: Données du bus (capteurs, passagers, etc.)
    
    Returns:
        Confirmation de réception immédiate
    """
    try:
        if db is None:
            raise HTTPException(status_code=503, detail="Base de données non initialisée")
        
        # Répondre immédiatement (202 Accepted) pour éviter les timeouts
        # Le traitement Firebase se fera en arrière-plan
        import asyncio
        import threading
        
        # Fonction pour traiter en arrière-plan
        def process_in_background():
            try:
                db.insert_data(data)
                logger.info(
                    f"✅ Données sauvegardées - Bus: {data.bus_id}, "
                    f"Passagers: {data.passengers.count}/{data.passengers.max}, "
                    f"Timestamp: {data.timestamp}"
                )
            except Exception as e:
                logger.error(f"❌ Erreur lors de la sauvegarde en arrière-plan: {e}")
        
        # Lancer le traitement en arrière-plan dans un thread
        thread = threading.Thread(target=process_in_background, daemon=True)
        thread.start()
        
        # Répondre immédiatement
        return {
            "status": "accepted",
            "message": "Données reçues, traitement en cours",
            "bus_id": data.bus_id,
            "timestamp": data.timestamp
        }
    
    except Exception as e:
        logger.error(f"❌ Erreur lors de la réception des données: {e}")
        raise HTTPException(status_code=500, detail=f"Erreur serveur: {str(e)}")


@app.get("/api/latest")
async def get_latest(bus_id: Optional[str] = None):
    """
    Récupère la dernière donnée reçue
    
    Args:
        bus_id: ID du bus (optionnel, retourne le dernier de tous les bus si non spécifié)
    
    Returns:
        Dernière donnée du bus avec ETA calculé
    """
    try:
        if db is None:
            raise HTTPException(status_code=503, detail="Base de données non initialisée")
        latest = db.get_latest(bus_id)
        if latest is None:
            raise HTTPException(status_code=404, detail="Aucune donnée trouvée")
        
        # Calculer l'ETA si le service est disponible
        if eta_service is not None:
            eta = eta_service.calculate_eta(latest)
            if eta is not None:
                latest["eta_minutes"] = eta
        
        return latest
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Erreur lors de la récupération des dernières données: {e}")
        raise HTTPException(status_code=500, detail=f"Erreur serveur: {str(e)}")


@app.get("/api/history")
async def get_history(
    bus_id: Optional[str] = None,
    limit: int = 100,
    offset: int = 0
):
    """
    Récupère l'historique des données
    
    Args:
        bus_id: ID du bus (optionnel)
        limit: Nombre maximum de résultats (défaut: 100)
        offset: Nombre de résultats à ignorer (pour pagination)
    
    Returns:
        Liste des données historiques
    """
    try:
        if db is None:
            raise HTTPException(status_code=503, detail="Base de données non initialisée")
        history = db.get_history(bus_id, limit, offset)
        return {
            "count": len(history),
            "limit": limit,
            "offset": offset,
            "data": history
        }
    except Exception as e:
        logger.error(f"Erreur lors de la récupération de l'historique: {e}")
        raise HTTPException(status_code=500, detail=f"Erreur serveur: {str(e)}")


@app.get("/api/stats")
async def get_stats(bus_id: Optional[str] = None):
    """
    Récupère les statistiques des données
    
    Args:
        bus_id: ID du bus (optionnel)
    
    Returns:
        Statistiques (nombre total, moyenne passagers, etc.)
    """
    try:
        if db is None:
            raise HTTPException(status_code=503, detail="Base de données non initialisée")
        stats = db.get_stats(bus_id)
        return stats
    except Exception as e:
        logger.error(f"Erreur lors de la récupération des statistiques: {e}")
        raise HTTPException(status_code=500, detail=f"Erreur serveur: {str(e)}")


@app.get("/api/buses")
async def get_all_buses():
    """
    Récupère tous les bus avec leur statut (en ligne/hors ligne) et leur ETA
    
    Returns:
        Liste de tous les bus avec leur dernière donnée, leur statut et leur ETA
    """
    try:
        if db is None:
            raise HTTPException(status_code=503, detail="Base de données non initialisée")
        buses = db.get_all_buses_status()
        
        # Calculer l'ETA pour chaque bus actif
        if eta_service is not None:
            for bus in buses:
                # Calculer l'ETA seulement pour les bus en ligne
                if bus.get("is_online", False):
                    eta = eta_service.calculate_eta(bus)
                    if eta is not None:
                        bus["eta_minutes"] = eta
        
        return {
            "count": len(buses),
            "buses": buses
        }
    except Exception as e:
        logger.error(f"Erreur lors de la récupération de tous les bus: {e}")
        raise HTTPException(status_code=500, detail=f"Erreur serveur: {str(e)}")


@app.get("/dashboard", response_class=RedirectResponse)
async def dashboard():
    """Redirige vers la page principale du dashboard"""
    return RedirectResponse(url="/dashboard/index.html")


if __name__ == "__main__":
    import uvicorn
    # Démarrer le serveur sur toutes les interfaces (0.0.0.0) pour accepter les connexions de la carte
    # Note: reload=False car reload nécessite d'être lancé avec "uvicorn main:app --reload"
    uvicorn.run(app, host="0.0.0.0", port=8000, reload=False)

