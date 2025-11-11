"""
Conexión y configuración de MongoDB
"""
from motor.motor_asyncio import AsyncIOMotorClient
from beanie import init_beanie
from loguru import logger
from app.config import settings
from app.database.schemas import (
    DeliveryVerification,
    SentimentAnalysis,
    ObjectDetection,
    ProductClassification
)


class MongoDB:
    """Manejador de conexión MongoDB"""
    
    client: AsyncIOMotorClient = None
    database = None
    
    @classmethod
    async def connect(cls):
        """Conectar a MongoDB"""
        try:
            logger.info(f"🔌 Conectando a MongoDB: {settings.mongodb_url}")
            cls.client = AsyncIOMotorClient(settings.mongodb_url)
            cls.database = cls.client[settings.database_name]
            
            # Inicializar Beanie ODM
            await init_beanie(
                database=cls.database,
                document_models=[
                    DeliveryVerification,
                    SentimentAnalysis,
                    ObjectDetection,
                    ProductClassification
                ]
            )
            
            # Verificar conexión
            await cls.client.admin.command('ping')
            logger.success("✅ MongoDB conectado exitosamente")
            
        except Exception as e:
            logger.error(f"❌ Error conectando a MongoDB: {e}")
            raise
    
    @classmethod
    async def disconnect(cls):
        """Desconectar de MongoDB"""
        if cls.client:
            cls.client.close()
            logger.info("🔌 MongoDB desconectado")
    
    @classmethod
    async def get_database(cls):
        """Obtener instancia de la base de datos"""
        return cls.database


# Instancia global
mongodb = MongoDB()


async def get_db():
    """Dependency para obtener la base de datos"""
    return await mongodb.get_database()
