"""
Clasificador de productos usando CNN (MobileNetV3)
Reconoce productos específicos para el negocio
"""
import torch
import torch.nn as nn
import torchvision.models as models
import torchvision.transforms as transforms
from PIL import Image
import cv2
import numpy as np
from loguru import logger
from pathlib import Path
from typing import List, Dict, Tuple, Optional

from app.config import settings


class ProductClassifier:
    """Clasificador de productos usando MobileNetV3"""
    
    def __init__(self):
        self.model = None
        self.transform = None
        self.classes = []  # Lista de clases de productos
        self.is_loaded = False
        self.device = torch.device('cuda' if torch.cuda.is_available() else 'cpu')
        
        # Definir transformaciones de imagen
        self.transform = transforms.Compose([
            transforms.Resize((224, 224)),
            transforms.ToTensor(),
            transforms.Normalize(
                mean=[0.485, 0.456, 0.406],
                std=[0.229, 0.224, 0.225]
            )
        ])
    
    def load_model(self, num_classes: int = 10):
        """
        Cargar modelo pre-entrenado de MobileNetV3
        
        Args:
            num_classes: Número de clases de productos
        """
        try:
            if self.is_loaded:
                return
            
            logger.info("📦 Cargando modelo MobileNetV3...")
            
            # Cargar modelo pre-entrenado
            self.model = models.mobilenet_v3_small(pretrained=True)
            
            # Modificar última capa para nuestras clases
            num_features = self.model.classifier[0].in_features
            self.model.classifier = nn.Sequential(
                nn.Linear(num_features, 1024),
                nn.Hardswish(),
                nn.Dropout(p=0.2),
                nn.Linear(1024, num_classes)
            )
            
            # Mover a dispositivo
            self.model = self.model.to(self.device)
            self.model.eval()
            
            # Cargar pesos personalizados si existen
            custom_weights = settings.models_path / "product_classifier.pth"
            if custom_weights.exists():
                logger.info(f"Cargando pesos custom desde: {custom_weights}")
                state_dict = torch.load(custom_weights, map_location=self.device)
                self.model.load_state_dict(state_dict)
            
            # Clases de productos (ejemplo - debería cargarse desde config)
            self.classes = self._load_classes()
            
            self.is_loaded = True
            logger.success(f"✅ Modelo MobileNetV3 cargado ({num_classes} clases)")
            
        except Exception as e:
            logger.error(f"❌ Error cargando modelo: {e}")
            raise
    
    def _load_classes(self) -> List[str]:
        """Cargar lista de clases de productos"""
        classes_file = settings.models_path / "product_classes.txt"
        
        if classes_file.exists():
            with open(classes_file, 'r', encoding='utf-8') as f:
                return [line.strip() for line in f.readlines()]
        else:
            # Clases de ejemplo
            return [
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
    
    def preprocess_image(self, image: np.ndarray) -> torch.Tensor:
        """
        Preprocesar imagen para el modelo
        
        Args:
            image: Imagen en formato numpy array (BGR)
        
        Returns:
            Tensor procesado
        """
        # Convertir BGR a RGB
        if len(image.shape) == 3 and image.shape[2] == 3:
            image = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
        
        # Convertir a PIL
        pil_image = Image.fromarray(image)
        
        # Aplicar transformaciones
        tensor = self.transform(pil_image)
        
        # Añadir dimensión de batch
        tensor = tensor.unsqueeze(0)
        
        return tensor.to(self.device)
    
    def classify(
        self, 
        image: np.ndarray,
        top_k: int = 5
    ) -> List[Dict[str, float]]:
        """
        Clasificar una imagen de producto
        
        Args:
            image: Imagen en formato numpy array
            top_k: Número de predicciones principales
        
        Returns:
            Lista de predicciones con clase y confianza
        """
        if not self.is_loaded:
            self.load_model(len(self.classes))
        
        try:
            # Preprocesar imagen
            tensor = self.preprocess_image(image)
            
            # Inferencia
            with torch.no_grad():
                outputs = self.model(tensor)
                probabilities = torch.nn.functional.softmax(outputs, dim=1)
            
            # Obtener top-k predicciones
            top_probs, top_indices = torch.topk(probabilities, min(top_k, len(self.classes)))
            
            predictions = []
            for prob, idx in zip(top_probs[0], top_indices[0]):
                predictions.append({
                    "class": self.classes[idx.item()],
                    "confidence": float(prob.item())
                })
            
            logger.info(f"🔍 Clasificación: {predictions[0]['class']} ({predictions[0]['confidence']:.2f})")
            return predictions
            
        except Exception as e:
            logger.error(f"❌ Error en clasificación: {e}")
            raise
    
    def classify_from_file(self, image_path: str, top_k: int = 5) -> List[Dict[str, float]]:
        """
        Clasificar desde un archivo de imagen
        
        Args:
            image_path: Ruta al archivo
            top_k: Número de predicciones principales
        
        Returns:
            Lista de predicciones
        """
        image = cv2.imread(image_path)
        if image is None:
            raise ValueError(f"No se pudo cargar la imagen: {image_path}")
        
        return self.classify(image, top_k)
    
    def extract_features(self, image: np.ndarray) -> np.ndarray:
        """
        Extraer features (embeddings) de una imagen
        
        Args:
            image: Imagen en formato numpy array
        
        Returns:
            Vector de features
        """
        if not self.is_loaded:
            self.load_model(len(self.classes))
        
        try:
            tensor = self.preprocess_image(image)
            
            # Remover última capa (clasificador)
            feature_extractor = nn.Sequential(*list(self.model.children())[:-1])
            feature_extractor = feature_extractor.to(self.device)
            feature_extractor.eval()
            
            with torch.no_grad():
                features = feature_extractor(tensor)
                features = features.squeeze().cpu().numpy()
            
            return features
            
        except Exception as e:
            logger.error(f"❌ Error extrayendo features: {e}")
            raise
    
    def compare_products(
        self, 
        image1: np.ndarray, 
        image2: np.ndarray
    ) -> float:
        """
        Comparar similaridad entre dos productos
        
        Args:
            image1: Primera imagen
            image2: Segunda imagen
        
        Returns:
            Score de similaridad (0-1)
        """
        try:
            # Extraer features
            features1 = self.extract_features(image1)
            features2 = self.extract_features(image2)
            
            # Calcular similaridad coseno
            similarity = np.dot(features1, features2) / (
                np.linalg.norm(features1) * np.linalg.norm(features2)
            )
            
            return float(similarity)
            
        except Exception as e:
            logger.error(f"❌ Error comparando productos: {e}")
            return 0.0
    
    def verify_product(
        self,
        image: np.ndarray,
        expected_class: str,
        confidence_threshold: float = 0.5
    ) -> Tuple[bool, float]:
        """
        Verificar si un producto corresponde a la clase esperada
        
        Args:
            image: Imagen del producto
            expected_class: Clase esperada
            confidence_threshold: Umbral de confianza
        
        Returns:
            Tupla de (es_correcto, confianza)
        """
        predictions = self.classify(image, top_k=1)
        
        if not predictions:
            return False, 0.0
        
        top_prediction = predictions[0]
        is_correct = (
            top_prediction['class'].lower() == expected_class.lower() and
            top_prediction['confidence'] >= confidence_threshold
        )
        
        return is_correct, top_prediction['confidence']
    
    def get_model_info(self) -> dict:
        """Obtener información del modelo"""
        return {
            "model_type": "MobileNetV3-Small",
            "num_classes": len(self.classes),
            "classes": self.classes,
            "device": str(self.device),
            "is_loaded": self.is_loaded
        }


# Instancia global del clasificador
product_classifier = ProductClassifier()
