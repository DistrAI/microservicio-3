# 👁️ VisionIA - Microservicio de Deep Learning

## Descripción
Microservicio de inteligencia artificial enfocado en visión artificial y procesamiento de lenguaje natural (NLP) para DistribuyoIA.

## Funcionalidades

### 🎯 Visión Artificial
- **Reconocimiento de productos**: Verifica entregas mediante fotos
- **Detección de objetos**: Identifica productos y cantidades
- **Códigos QR/Barras**: Escaneo automático
- **Prueba de entrega**: Validación fotográfica

### 📝 NLP Profundo
- **Análisis de sentimiento**: Clasifica opiniones (positivo/negativo/neutro)
- **Detección de quejas**: Identifica problemas comunes
- **Extracción de entidades**: Productos, marcas, problemas
- **Multilenguaje**: Español e inglés

## Stack Tecnológico

- **Framework**: FastAPI 0.104+
- **Deep Learning**: 
  - TensorFlow 2.15+ / PyTorch 2.1+
  - Transformers (Hugging Face)
  - OpenCV 4.8+
- **NLP**: 
  - Spacy 3.7+
  - NLTK 3.8+
  - BERT multilingüe
- **Base de Datos**: MongoDB 7.0+
- **Procesamiento**: NumPy, Pillow
- **Deploy**: Docker, Azure

## Estructura del Proyecto

```
microservicio-3/
├── app/
│   ├── __init__.py
│   ├── main.py                 # FastAPI app
│   ├── config.py               # Configuración
│   ├── api/
│   │   ├── __init__.py
│   │   ├── vision.py           # Endpoints de visión
│   │   └── nlp.py              # Endpoints de NLP
│   ├── models/
│   │   ├── __init__.py
│   │   ├── object_detector.py  # YOLOv8 / MobileNet
│   │   ├── sentiment_analyzer.py # BERT
│   │   └── product_classifier.py # ResNet
│   ├── database/
│   │   ├── __init__.py
│   │   ├── mongodb.py          # Conexión MongoDB
│   │   └── schemas.py          # Modelos Pydantic
│   └── utils/
│       ├── __init__.py
│       ├── image_processor.py  # OpenCV utilities
│       └── text_processor.py   # NLP utilities
├── models/                     # Modelos pre-entrenados (.h5, .pt)
├── uploads/                    # Imágenes temporales
├── scripts/
│   ├── download_models.py      # Descarga modelos
│   ├── test_api.py            # Tests
│   └── train_custom.py        # Entrenamiento custom
├── tests/
├── requirements.txt
├── Dockerfile
├── docker-compose.yml
└── .env.example
```

## Instalación

### 1. Clonar e instalar dependencias
```bash
cd microservicio-3
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate
pip install -r requirements.txt
```

### 2. Descargar modelos pre-entrenados
```bash
python scripts/download_models.py
```

### 3. Configurar MongoDB
```bash
# Copiar configuración
cp .env.example .env

# Editar .env con tu conexión MongoDB
# MONGODB_URL=mongodb://localhost:27017
# DATABASE_NAME=visionia_db
```

### 4. Ejecutar servidor
```bash
uvicorn app.main:app --reload --host 0.0.0.0 --port 8002
```

## Endpoints Principales

### Visión Artificial

#### POST `/api/v1/vision/verify-delivery`
Verifica una entrega mediante foto
```json
{
  "delivery_id": "DEL123",
  "image": "base64_encoded_image",
  "expected_products": ["Producto A", "Producto B"]
}
```

#### POST `/api/v1/vision/detect-objects`
Detecta objetos en una imagen
```json
{
  "image": "base64_encoded_image"
}
```

#### POST `/api/v1/vision/scan-barcode`
Escanea códigos de barras/QR
```json
{
  "image": "base64_encoded_image"
}
```

### NLP

#### POST `/api/v1/nlp/analyze-sentiment`
Analiza sentimiento de un texto
```json
{
  "text": "El servicio fue excelente, muy rápido",
  "source": "email",
  "customer_id": "CUST123"
}
```

#### POST `/api/v1/nlp/extract-complaints`
Extrae quejas de textos
```json
{
  "texts": ["Llegó tarde", "Producto dañado"]
}
```

#### GET `/api/v1/nlp/sentiment-stats`
Estadísticas de sentimientos

## Docker

```bash
# Build
docker-compose build

# Run
docker-compose up -d

# Logs
docker-compose logs -f visionia-api
```

## Tests

```bash
# Tests unitarios
pytest tests/

# Tests de integración
python scripts/test_api.py
```

## Modelos Usados

### Visión Artificial
- **YOLOv8**: Detección de objetos en tiempo real
- **MobileNetV3**: Clasificación ligera para móviles
- **ResNet50**: Clasificación de productos custom
- **PyzBar**: Lectura de códigos de barras

### NLP
- **BERT Multilingual**: Análisis de sentimiento
- **Spacy es_core_news_lg**: Procesamiento español
- **DistilBERT**: Versión optimizada para producción

## Integración con otros microservicios

- **GestorAPI**: Recibe IDs de entregas y productos
- **AnaliticaIA**: Envía métricas de satisfacción
- **ConectorIA**: Alertas en tiempo real
- **DashboardApp**: Visualización de resultados
- **App Móvil**: Captura de fotos y envío

## Variables de Entorno

```env
# API
PORT=8002
DEBUG=False

# MongoDB
MONGODB_URL=mongodb://localhost:27017
DATABASE_NAME=visionia_db

# Modelos
MODELS_PATH=./models
UPLOAD_PATH=./uploads

# Azure (Opcional)
AZURE_STORAGE_CONNECTION_STRING=
AZURE_COGNITIVE_KEY=

# Integración
GESTOR_API_URL=http://localhost:8080
ANALITICA_API_URL=http://localhost:8000
```

## Licencia
MIT

## Autor
DistribuyoIA Team
