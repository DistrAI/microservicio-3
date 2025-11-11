"""
Configuración de la aplicación VisionIA
"""
from pydantic_settings import BaseSettings, SettingsConfigDict
from pathlib import Path
from typing import List


class Settings(BaseSettings):
    """Configuración de la aplicación"""
    
    # API Configuration
    app_name: str = "VisionIA"
    version: str = "1.0.0"
    port: int = 8002
    host: str = "0.0.0.0"
    debug: bool = True
    reload: bool = True
    
    # MongoDB Configuration
    mongodb_url: str = "mongodb://localhost:27017"
    database_name: str = "visionia_db"
    mongodb_user: str = ""
    mongodb_password: str = ""
    
    # Paths
    models_path: Path = Path("./models")
    upload_path: Path = Path("./uploads")
    temp_path: Path = Path("./temp")
    
    # Model Configuration
    yolo_model: str = "yolov8n.pt"
    sentiment_model: str = "nlptown/bert-base-multilingual-uncased-sentiment"
    product_classifier_model: str = "mobilenet_v3_small"
    confidence_threshold: float = 0.5
    
    # Image Processing
    max_image_size: int = 10485760  # 10MB
    allowed_extensions: str = "jpg,jpeg,png,webp"
    image_quality: int = 85
    max_image_dimension: int = 2048
    
    # NLP Configuration
    spacy_model: str = "es_core_news_lg"
    max_text_length: int = 5000
    supported_languages: str = "es,en"
    
    # Integration with other microservices
    gestor_api_url: str = "http://localhost:8080"
    gestor_api_key: str = ""
    analitica_api_url: str = "http://localhost:8000"
    analitica_api_key: str = ""
    
    # Azure (Opcional)
    azure_storage_connection_string: str = ""
    azure_storage_container: str = "visionia-images"
    azure_computer_vision_key: str = ""
    azure_computer_vision_endpoint: str = ""
    
    # AWS S3 (Opcional)
    aws_access_key_id: str = ""
    aws_secret_access_key: str = ""
    aws_bucket_name: str = ""
    aws_region: str = "us-east-1"
    
    # Redis
    redis_url: str = "redis://localhost:6379/0"
    cache_enabled: bool = False
    cache_ttl: int = 3600
    
    # Logging
    log_level: str = "INFO"
    log_file: str = "./logs/visionia.log"
    
    # Security
    secret_key: str = "your-secret-key-here-change-in-production"
    api_key: str = "visionia-api-key-change-me"
    cors_origins: str = "http://localhost:3000,http://localhost:5173"
    
    # Performance
    workers: int = 4
    max_concurrent_requests: int = 100
    request_timeout: int = 60
    
    # Monitoring
    enable_metrics: bool = True
    metrics_port: int = 9090
    
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False
    )
    
    def get_cors_origins(self) -> List[str]:
        """Obtener lista de orígenes CORS permitidos"""
        return [origin.strip() for origin in self.cors_origins.split(",")]
    
    def get_allowed_extensions(self) -> List[str]:
        """Obtener lista de extensiones permitidas"""
        return [ext.strip() for ext in self.allowed_extensions.split(",")]
    
    def get_supported_languages(self) -> List[str]:
        """Obtener lista de idiomas soportados"""
        return [lang.strip() for lang in self.supported_languages.split(",")]
    
    def ensure_directories(self):
        """Crear directorios necesarios si no existen"""
        self.models_path.mkdir(parents=True, exist_ok=True)
        self.upload_path.mkdir(parents=True, exist_ok=True)
        self.temp_path.mkdir(parents=True, exist_ok=True)
        Path("./logs").mkdir(parents=True, exist_ok=True)


# Instancia global de configuración
settings = Settings()

# Crear directorios al iniciar
settings.ensure_directories()
