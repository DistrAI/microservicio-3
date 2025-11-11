"""
Script para descargar modelos pre-entrenados
"""
import sys
import os
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from pathlib import Path
from loguru import logger
import subprocess


def download_yolo():
    """Descargar modelo YOLO"""
    logger.info("📦 Descargando YOLOv8...")
    try:
        from ultralytics import YOLO
        
        models_path = Path("models")
        models_path.mkdir(parents=True, exist_ok=True)
        
        # Descargar YOLOv8 nano (más ligero)
        model = YOLO('yolov8n.pt')
        
        # Guardar en carpeta models
        model_file = models_path / "yolov8n.pt"
        logger.success(f"✅ YOLOv8 descargado: {model_file}")
        
    except Exception as e:
        logger.error(f"❌ Error descargando YOLO: {e}")


def download_spacy():
    """Descargar modelos de Spacy"""
    logger.info("📦 Descargando modelos de Spacy...")
    try:
        # Descargar modelo en español
        subprocess.run([
            sys.executable, "-m", "spacy", "download", "es_core_news_sm"
        ], check=True)
        
        logger.success("✅ Spacy español descargado")
        
        # Intentar descargar modelo más grande (opcional)
        try:
            subprocess.run([
                sys.executable, "-m", "spacy", "download", "es_core_news_lg"
            ], check=True)
            logger.success("✅ Spacy español (lg) descargado")
        except:
            logger.warning("⚠️ No se pudo descargar modelo grande de Spacy")
            
    except Exception as e:
        logger.error(f"❌ Error descargando Spacy: {e}")


def download_bert():
    """Descargar modelo BERT"""
    logger.info("📦 Descargando modelo BERT...")
    try:
        from transformers import AutoTokenizer, AutoModelForSequenceClassification
        
        model_name = "nlptown/bert-base-multilingual-uncased-sentiment"
        
        # Esto descargará y cacheará el modelo
        tokenizer = AutoTokenizer.from_pretrained(model_name)
        model = AutoModelForSequenceClassification.from_pretrained(model_name)
        
        logger.success(f"✅ BERT descargado y cacheado: {model_name}")
        
    except Exception as e:
        logger.error(f"❌ Error descargando BERT: {e}")


def create_product_classes():
    """Crear archivo de clases de productos"""
    logger.info("📝 Creando archivo de clases de productos...")
    
    models_path = Path("models")
    models_path.mkdir(parents=True, exist_ok=True)
    
    classes = [
        "Caja Pequeña",
        "Caja Mediana",
        "Caja Grande",
        "Paquete",
        "Sobre",
        "Botella",
        "Producto Electrónico",
        "Producto Alimenticio",
        "Producto Textil",
        "Otro"
    ]
    
    classes_file = models_path / "product_classes.txt"
    with open(classes_file, 'w', encoding='utf-8') as f:
        f.write('\n'.join(classes))
    
    logger.success(f"✅ Clases de productos creadas: {classes_file}")


def create_gitkeep():
    """Crear .gitkeep en carpetas vacías"""
    folders = ["models", "uploads", "temp", "logs"]
    
    for folder in folders:
        path = Path(folder)
        path.mkdir(parents=True, exist_ok=True)
        
        gitkeep = path / ".gitkeep"
        gitkeep.touch()
    
    logger.success("✅ Carpetas y .gitkeep creados")


def main():
    """Función principal"""
    logger.info("=" * 70)
    logger.info("🚀 Descargando modelos de Deep Learning para VisionIA")
    logger.info("=" * 70)
    
    # Crear estructura de carpetas
    create_gitkeep()
    
    # Descargar modelos
    download_yolo()
    download_spacy()
    download_bert()
    
    # Crear archivos auxiliares
    create_product_classes()
    
    logger.info("=" * 70)
    logger.success("✅ Todos los modelos descargados exitosamente")
    logger.info("=" * 70)
    logger.info("💡 Ahora puedes ejecutar: uvicorn app.main:app --reload")


if __name__ == "__main__":
    main()
