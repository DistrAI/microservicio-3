"""
VisionIA - Microservicio de Deep Learning
FastAPI Application
"""
from fastapi import FastAPI, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from contextlib import asynccontextmanager
from loguru import logger
import sys
import time

from app.config import settings
from app.database.mongodb import mongodb
from app.api import vision, nlp
from app.models.object_detector import object_detector
from app.models.sentiment_analyzer import sentiment_analyzer
from app.models.product_classifier import product_classifier


# Configurar logging
logger.remove()
logger.add(
    sys.stdout,
    format="<green>{time:YYYY-MM-DD HH:mm:ss}</green> | <level>{level: <8}</level> | <cyan>{name}</cyan>:<cyan>{function}</cyan> | <level>{message}</level>",
    level=settings.log_level
)
logger.add(
    settings.log_file,
    format="{time:YYYY-MM-DD HH:mm:ss} | {level: <8} | {name}:{function} | {message}",
    level=settings.log_level,
    rotation="100 MB",
    retention="30 days"
)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Eventos de inicio y cierre de la aplicación"""
    
    # Startup
    logger.info("=" * 70)
    logger.info("🚀 Iniciando VisionIA - Microservicio de Deep Learning")
    logger.info("=" * 70)
    
    try:
        # Conectar a MongoDB
        await mongodb.connect()
        
        # Cargar modelos de ML/DL
        logger.info("📦 Cargando modelos de Deep Learning...")
        object_detector.load_model()
        sentiment_analyzer.load_models()
        product_classifier.load_model()
        logger.success("✅ Modelos cargados exitosamente")
        
        logger.success("=" * 70)
        logger.success(f"✅ VisionIA iniciado correctamente en {settings.host}:{settings.port}")
        logger.success("=" * 70)
        
    except Exception as e:
        logger.error(f"❌ Error al iniciar la aplicación: {e}")
        raise
    
    yield
    
    # Shutdown
    logger.info("🔌 Cerrando VisionIA...")
    await mongodb.disconnect()
    logger.info("👋 VisionIA cerrado correctamente")


# Crear aplicación FastAPI
app = FastAPI(
    title=settings.app_name,
    description="Microservicio de Deep Learning para visión artificial y procesamiento de lenguaje natural",
    version=settings.version,
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc",
    openapi_url="/openapi.json"
)

# Configurar CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.get_cors_origins(),
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Middleware para logging de requests
@app.middleware("http")
async def log_requests(request: Request, call_next):
    """Middleware para logging de requests"""
    start_time = time.time()
    
    # Log request
    logger.info(f"➡️  {request.method} {request.url.path}")
    
    # Procesar request
    response = await call_next(request)
    
    # Log response
    process_time = time.time() - start_time
    logger.info(f"⬅️  {request.method} {request.url.path} - {response.status_code} - {process_time:.3f}s")
    
    return response


# Incluir routers
app.include_router(vision.router)
app.include_router(nlp.router)


# Endpoints raíz
@app.get("/", tags=["Root"])
async def root():
    """Endpoint raíz - Información del servicio"""
    return {
        "service": settings.app_name,
        "version": settings.version,
        "status": "running",
        "description": "Microservicio de Deep Learning para DistribuyoIA",
        "features": [
            "Visión Artificial - Reconocimiento de productos",
            "Detección de objetos (YOLOv8)",
            "Clasificación de productos (MobileNetV3)",
            "Análisis de sentimiento (BERT)",
            "Procesamiento de lenguaje natural (NLP)",
            "Detección de códigos de barras/QR",
            "Extracción de entidades",
            "Detección de quejas automática"
        ],
        "endpoints": {
            "vision": "/api/v1/vision",
            "nlp": "/api/v1/nlp",
            "docs": "/docs",
            "health": "/health"
        }
    }


@app.get("/health", tags=["Health"])
async def health_check():
    """Health check endpoint"""
    try:
        # Verificar MongoDB
        db = await mongodb.get_database()
        await db.command('ping')
        mongodb_status = "ok"
    except Exception as e:
        mongodb_status = f"error: {str(e)}"
    
    # Verificar modelos
    models_status = {
        "object_detector": object_detector.is_loaded,
        "sentiment_analyzer": sentiment_analyzer.is_loaded,
        "product_classifier": product_classifier.is_loaded
    }
    
    all_models_loaded = all(models_status.values())
    
    return {
        "status": "healthy" if mongodb_status == "ok" and all_models_loaded else "degraded",
        "service": settings.app_name,
        "version": settings.version,
        "mongodb": mongodb_status,
        "models": models_status
    }


@app.get("/api/v1/info", tags=["Info"])
async def get_api_info():
    """Información detallada de la API"""
    return {
        "service": settings.app_name,
        "version": settings.version,
        "configuration": {
            "max_image_size": f"{settings.max_image_size / 1024 / 1024:.1f} MB",
            "max_text_length": settings.max_text_length,
            "allowed_image_extensions": settings.get_allowed_extensions(),
            "supported_languages": settings.get_supported_languages()
        },
        "models": {
            "yolo": settings.yolo_model,
            "sentiment": settings.sentiment_model,
            "product_classifier": settings.product_classifier_model,
            "spacy": settings.spacy_model
        },
        "integrations": {
            "gestor_api": settings.gestor_api_url,
            "analitica_api": settings.analitica_api_url
        }
    }


# Manejadores de errores
@app.exception_handler(404)
async def not_found_handler(request: Request, exc):
    """Manejador de errores 404"""
    return JSONResponse(
        status_code=status.HTTP_404_NOT_FOUND,
        content={
            "error": "Not Found",
            "message": f"El endpoint {request.url.path} no existe",
            "docs": "/docs"
        }
    )


@app.exception_handler(500)
async def internal_error_handler(request: Request, exc):
    """Manejador de errores 500"""
    logger.error(f"Error interno del servidor: {exc}")
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={
            "error": "Internal Server Error",
            "message": "Ha ocurrido un error interno en el servidor"
        }
    )


if __name__ == "__main__":
    import uvicorn
    
    uvicorn.run(
        "app.main:app",
        host=settings.host,
        port=settings.port,
        reload=settings.reload,
        log_level=settings.log_level.lower()
    )
