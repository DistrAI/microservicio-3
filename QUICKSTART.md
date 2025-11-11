# 🚀 Guía Rápida - VisionIA

## Instalación Rápida

### 1. Instalar dependencias
```bash
cd microservicio-3
python -m venv venv

# Windows
venv\Scripts\activate

# Linux/Mac
source venv/bin/activate

pip install -r requirements.txt
```

### 2. Descargar modelos
```bash
python scripts/download_models.py
```

### 3. Configurar entorno
```bash
# Copiar configuración
copy .env.example .env

# Editar .env con tus configuraciones
# Mínimo requerido:
# MONGODB_URL=mongodb://localhost:27017
```

### 4. Ejecutar servidor
```bash
uvicorn app.main:app --reload
```

## Acceder a la API

- **Servidor**: http://localhost:8002
- **Documentación**: http://localhost:8002/docs
- **Health Check**: http://localhost:8002/health

## Docker (Recomendado)

```bash
# Build e iniciar
docker-compose up --build -d

# Ver logs
docker-compose logs -f visionia-api

# Detener
docker-compose down
```

## Pruebas

```bash
# Tests automatizados
python scripts/test_api.py
```

## Ejemplos de Uso

### 1. Verificar Entrega (Visión)

```python
import requests
import base64

# Leer imagen
with open("foto_entrega.jpg", "rb") as f:
    img_base64 = base64.b64encode(f.read()).decode()

# Request
response = requests.post(
    "http://localhost:8002/api/v1/vision/verify-delivery",
    json={
        "delivery_id": "DEL001",
        "image_base64": f"data:image/jpeg;base64,{img_base64}",
        "expected_products": ["Caja Grande", "Paquete"]
    }
)

print(response.json())
```

### 2. Análisis de Sentimiento (NLP)

```python
import requests

response = requests.post(
    "http://localhost:8002/api/v1/nlp/analyze-sentiment",
    json={
        "text": "El servicio fue excelente, muy rápido y profesional",
        "customer_id": "CUST123"
    }
)

print(response.json())
```

### 3. Detección de Objetos

```python
import requests
import base64

with open("imagen.jpg", "rb") as f:
    img_base64 = base64.b64encode(f.read()).decode()

response = requests.post(
    "http://localhost:8002/api/v1/vision/detect-objects",
    json={
        "image_base64": f"data:image/jpeg;base64,{img_base64}",
        "min_confidence": 0.5
    }
)

print(response.json())
```

## Endpoints Principales

### Visión Artificial
- `POST /api/v1/vision/verify-delivery` - Verificar entrega
- `POST /api/v1/vision/detect-objects` - Detectar objetos
- `POST /api/v1/vision/scan-barcode` - Escanear código
- `GET /api/v1/vision/stats` - Estadísticas

### NLP
- `POST /api/v1/nlp/analyze-sentiment` - Analizar sentimiento
- `POST /api/v1/nlp/analyze-batch` - Análisis en lote
- `GET /api/v1/nlp/sentiment-stats` - Estadísticas
- `GET /api/v1/nlp/complaints` - Ver quejas

## Solución de Problemas

### MongoDB no conecta
```bash
# Verificar que MongoDB esté corriendo
docker ps | grep mongo

# O iniciar MongoDB local
mongod --dbpath ./data
```

### Modelos no cargan
```bash
# Re-descargar modelos
python scripts/download_models.py

# Verificar permisos de carpeta models/
ls -la models/
```

### Error de memoria con modelos
```bash
# Usar YOLOv8 nano (más ligero)
# Editar .env:
# YOLO_MODEL=yolov8n.pt
```

## Integración con otros microservicios

```python
# Ejemplo: Enviar sentimiento a AnaliticaIA
import httpx

async def send_to_analitica(sentiment_data):
    async with httpx.AsyncClient() as client:
        response = await client.post(
            "http://localhost:8000/api/v1/metrics/sentiment",
            json=sentiment_data
        )
        return response.json()
```

## Performance

- **Detección de objetos**: ~100-300ms por imagen
- **Análisis de sentimiento**: ~50-150ms por texto
- **Verificación de entrega**: ~200-500ms

## Recursos

- **Documentación completa**: `/docs`
- **API Schema**: `/openapi.json`
- **Health Check**: `/health`
