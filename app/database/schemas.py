"""
Schemas de MongoDB usando Beanie ODM
"""
from beanie import Document
from pydantic import BaseModel, Field
from datetime import datetime
from typing import List, Optional, Dict, Any
from enum import Enum


class SentimentLabel(str, Enum):
    """Etiquetas de sentimiento"""
    POSITIVE = "positivo"
    NEGATIVE = "negativo"
    NEUTRAL = "neutral"


class VerificationStatus(str, Enum):
    """Estado de verificación de entrega"""
    VERIFIED = "verificado"
    REJECTED = "rechazado"
    PENDING = "pendiente"


# ============= Modelos Base =============

class BoundingBox(BaseModel):
    """Caja delimitadora para objetos detectados"""
    x: float
    y: float
    width: float
    height: float


class DetectedObject(BaseModel):
    """Objeto detectado en una imagen"""
    class_name: str
    confidence: float
    bounding_box: BoundingBox


class ProductMatch(BaseModel):
    """Producto coincidente en verificación"""
    product_name: str
    expected: bool
    detected: bool
    confidence: float


# ============= Documentos MongoDB =============

class DeliveryVerification(Document):
    """Verificación de entrega mediante visión artificial"""
    
    delivery_id: str = Field(..., description="ID de la entrega")
    order_id: Optional[str] = Field(None, description="ID del pedido")
    driver_id: Optional[str] = Field(None, description="ID del repartidor")
    
    # Imagen
    image_url: str = Field(..., description="URL de la imagen")
    image_hash: Optional[str] = Field(None, description="Hash de la imagen")
    
    # Resultados de detección
    detected_objects: List[DetectedObject] = Field(default_factory=list)
    product_matches: List[ProductMatch] = Field(default_factory=list)
    
    # Productos esperados vs detectados
    expected_products: List[str] = Field(default_factory=list)
    detected_products: List[str] = Field(default_factory=list)
    
    # Verificación
    status: VerificationStatus = Field(default=VerificationStatus.PENDING)
    verification_score: float = Field(default=0.0, ge=0.0, le=1.0)
    is_valid: bool = Field(default=False)
    
    # Metadata
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    processing_time_ms: Optional[int] = None
    
    # Notas
    notes: Optional[str] = None
    errors: List[str] = Field(default_factory=list)
    
    class Settings:
        name = "delivery_verifications"
        indexes = [
            "delivery_id",
            "order_id",
            "driver_id",
            "timestamp",
            "status"
        ]


class SentimentAnalysis(Document):
    """Análisis de sentimiento de textos"""
    
    text: str = Field(..., description="Texto analizado")
    text_hash: Optional[str] = Field(None, description="Hash del texto")
    
    # Análisis
    sentiment: SentimentLabel = Field(..., description="Sentimiento detectado")
    confidence: float = Field(..., ge=0.0, le=1.0)
    scores: Dict[str, float] = Field(default_factory=dict)  # {positivo: 0.8, negativo: 0.1, neutral: 0.1}
    
    # Metadata
    source: Optional[str] = Field(None, description="Origen del texto (email, social, etc)")
    customer_id: Optional[str] = Field(None, description="ID del cliente")
    product_id: Optional[str] = Field(None, description="ID del producto")
    order_id: Optional[str] = Field(None, description="ID del pedido")
    
    # Entidades extraídas
    entities: Dict[str, List[str]] = Field(default_factory=dict)  # {producto: [...], problema: [...]}
    keywords: List[str] = Field(default_factory=list)
    
    # Detección de quejas
    is_complaint: bool = Field(default=False)
    complaint_categories: List[str] = Field(default_factory=list)  # ["entrega", "calidad", "atencion"]
    urgency_level: Optional[str] = Field(None)  # "baja", "media", "alta"
    
    # Idioma
    language: str = Field(default="es")
    
    # Timestamps
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    processing_time_ms: Optional[int] = None
    
    class Settings:
        name = "sentiment_analyses"
        indexes = [
            "customer_id",
            "product_id",
            "order_id",
            "sentiment",
            "is_complaint",
            "timestamp",
            "source"
        ]


class ObjectDetection(Document):
    """Detección genérica de objetos en imágenes"""
    
    image_url: str = Field(..., description="URL de la imagen")
    image_hash: Optional[str] = Field(None)
    
    # Objetos detectados
    objects: List[DetectedObject] = Field(default_factory=list)
    total_objects: int = Field(default=0)
    
    # Análisis de imagen
    image_width: Optional[int] = None
    image_height: Optional[int] = None
    image_format: Optional[str] = None
    image_size_bytes: Optional[int] = None
    
    # Contexto
    context: Optional[str] = Field(None, description="Contexto de la imagen")
    tags: List[str] = Field(default_factory=list)
    
    # Timestamps
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    processing_time_ms: Optional[int] = None
    
    class Settings:
        name = "object_detections"
        indexes = [
            "timestamp",
            "tags"
        ]


class ProductClassification(Document):
    """Clasificación de productos mediante imágenes"""
    
    image_url: str = Field(..., description="URL de la imagen del producto")
    image_hash: Optional[str] = Field(None)
    
    # Clasificación
    predicted_class: str = Field(..., description="Clase predicha")
    confidence: float = Field(..., ge=0.0, le=1.0)
    top_predictions: List[Dict[str, Any]] = Field(default_factory=list)  # [{class: "A", conf: 0.9}, ...]
    
    # Producto real (si se conoce)
    actual_product_id: Optional[str] = None
    actual_product_name: Optional[str] = None
    is_correct: Optional[bool] = None
    
    # Features extraídos
    features: Optional[List[float]] = None
    embedding_model: Optional[str] = None
    
    # Metadata
    barcode: Optional[str] = None
    qr_code: Optional[str] = None
    
    # Timestamps
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    processing_time_ms: Optional[int] = None
    
    class Settings:
        name = "product_classifications"
        indexes = [
            "predicted_class",
            "actual_product_id",
            "barcode",
            "timestamp"
        ]


# ============= Modelos de Request/Response (Pydantic) =============

class ImageUploadRequest(BaseModel):
    """Request para subir una imagen"""
    image_base64: str = Field(..., description="Imagen codificada en base64")
    filename: Optional[str] = None


class DeliveryVerificationRequest(BaseModel):
    """Request para verificar entrega"""
    delivery_id: str
    order_id: Optional[str] = None
    driver_id: Optional[str] = None
    image_base64: str
    expected_products: List[str]
    latitude: Optional[float] = None
    longitude: Optional[float] = None


class SentimentAnalysisRequest(BaseModel):
    """Request para análisis de sentimiento"""
    text: str = Field(..., max_length=5000)
    source: Optional[str] = None
    customer_id: Optional[str] = None
    product_id: Optional[str] = None
    order_id: Optional[str] = None


class ObjectDetectionRequest(BaseModel):
    """Request para detección de objetos"""
    image_base64: str
    context: Optional[str] = None
    min_confidence: float = Field(default=0.5, ge=0.0, le=1.0)


class BarcodeDetectionRequest(BaseModel):
    """Request para detección de código de barras"""
    image_base64: str


class SentimentStatsResponse(BaseModel):
    """Estadísticas de sentimientos"""
    total_analyses: int
    positive_count: int
    negative_count: int
    neutral_count: int
    positive_percentage: float
    negative_percentage: float
    neutral_percentage: float
    avg_confidence: float
    complaint_count: int
    complaint_percentage: float
