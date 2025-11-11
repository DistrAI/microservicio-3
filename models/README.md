# 📦 Modelos de Deep Learning

Este directorio contiene los modelos pre-entrenados utilizados por VisionIA.

## Modelos Incluidos

### 1. YOLOv8 (Detección de Objetos)
- **Archivo**: `yolov8n.pt`
- **Tamaño**: ~6 MB
- **Uso**: Detección de objetos en imágenes de entregas
- **Descarga**: Automática con `scripts/download_models.py`

### 2. BERT Multilingual (Análisis de Sentimiento)
- **Modelo**: `nlptown/bert-base-multilingual-uncased-sentiment`
- **Ubicación**: Cache de Hugging Face (~500 MB)
- **Uso**: Clasificación de sentimientos en textos
- **Idiomas**: Español, Inglés, y más

### 3. Spacy (NLP Avanzado)
- **Modelo**: `es_core_news_sm` o `es_core_news_lg`
- **Tamaño**: 12 MB (sm) / 500 MB (lg)
- **Uso**: Extracción de entidades, tokenización, POS tagging
- **Idioma**: Español

### 4. MobileNetV3 (Clasificación de Productos)
- **Archivo**: `product_classifier.pth` (opcional, si se entrena custom)
- **Base**: MobileNetV3-Small pre-entrenado en ImageNet
- **Uso**: Clasificación de productos específicos del negocio

## Descargar Modelos

```bash
# Descargar todos los modelos
python scripts/download_models.py
```

## Ubicaciones de Cache

### Hugging Face Transformers
- **Linux/Mac**: `~/.cache/huggingface/`
- **Windows**: `C:\Users\{usuario}\.cache\huggingface\`

### Spacy
- **Linux/Mac**: `~/spacy_data/`
- **Windows**: `C:\Users\{usuario}\spacy_data\`

### Ultralytics (YOLO)
- **Carpeta**: `./models/`

## Entrenar Modelos Custom

### Clasificador de Productos

```python
# Ver scripts/train_custom.py (crear según necesidad)
from app.models.product_classifier import ProductClassifier
import torch

# 1. Preparar dataset
# 2. Entrenar modelo
# 3. Guardar pesos

classifier = ProductClassifier()
classifier.load_model(num_classes=10)

# Entrenar...
torch.save(classifier.model.state_dict(), 'models/product_classifier.pth')
```

## Configuración

Editar `.env` para cambiar modelos:

```env
YOLO_MODEL=yolov8n.pt
SENTIMENT_MODEL=nlptown/bert-base-multilingual-uncased-sentiment
PRODUCT_CLASSIFIER_MODEL=mobilenet_v3_small
SPACY_MODEL=es_core_news_lg
```

## Variantes de YOLO

- `yolov8n.pt` - Nano (6 MB, más rápido)
- `yolov8s.pt` - Small (22 MB)
- `yolov8m.pt` - Medium (52 MB)
- `yolov8l.pt` - Large (87 MB)
- `yolov8x.pt` - Extra Large (131 MB, más preciso)

## Requisitos de Hardware

### Mínimo (CPU)
- RAM: 8 GB
- Storage: 5 GB
- Inferencia: 200-500ms por imagen

### Recomendado (GPU)
- GPU: NVIDIA con 4GB VRAM
- RAM: 16 GB
- Storage: 10 GB
- Inferencia: 50-100ms por imagen

## Optimización

### Usar ONNX para producción
```python
# Exportar YOLO a ONNX
from ultralytics import YOLO

model = YOLO('yolov8n.pt')
model.export(format='onnx')
```

### Cuantización
```python
# Reducir tamaño de modelos PyTorch
import torch

model = torch.load('model.pth')
quantized_model = torch.quantization.quantize_dynamic(
    model, {torch.nn.Linear}, dtype=torch.qint8
)
```

## Troubleshooting

### Error: "Model not found"
```bash
python scripts/download_models.py
```

### Error: "CUDA out of memory"
```python
# Usar CPU en vez de GPU
# Editar app/config.py o .env
device = "cpu"
```

### Modelos muy lentos
1. Usar versión más pequeña (yolov8n en vez de yolov8x)
2. Reducir resolución de imágenes
3. Usar GPU si está disponible
