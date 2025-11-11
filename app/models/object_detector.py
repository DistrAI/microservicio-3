"""
Detector de objetos usando YOLOv8
Reconocimiento de productos para verificación de entregas
"""
import cv2
import numpy as np
from ultralytics import YOLO
from loguru import logger
from pathlib import Path
from typing import List, Tuple, Optional
import time

from app.config import settings
from app.database.schemas import DetectedObject, BoundingBox


class ObjectDetector:
    """Detector de objetos usando YOLOv8"""
    
    def __init__(self):
        self.model = None
        self.model_path = settings.models_path / settings.yolo_model
        self.confidence_threshold = settings.confidence_threshold
        self.is_loaded = False
    
    def load_model(self):
        """Cargar modelo YOLO"""
        try:
            if self.is_loaded:
                return
            
            logger.info(f"📦 Cargando modelo YOLO desde: {self.model_path}")
            
            # Si no existe el modelo, descargar uno pre-entrenado
            if not self.model_path.exists():
                logger.warning("⚠️ Modelo no encontrado, descargando YOLOv8 nano...")
                self.model = YOLO('yolov8n.pt')  # Descarga automáticamente
                # Guardar en la ruta configurada
                self.model_path.parent.mkdir(parents=True, exist_ok=True)
            else:
                self.model = YOLO(str(self.model_path))
            
            self.is_loaded = True
            logger.success("✅ Modelo YOLO cargado exitosamente")
            
        except Exception as e:
            logger.error(f"❌ Error cargando modelo YOLO: {e}")
            raise
    
    def detect(
        self, 
        image: np.ndarray, 
        confidence: Optional[float] = None
    ) -> List[DetectedObject]:
        """
        Detectar objetos en una imagen
        
        Args:
            image: Imagen en formato numpy array (BGR)
            confidence: Umbral de confianza (opcional)
        
        Returns:
            Lista de objetos detectados
        """
        if not self.is_loaded:
            self.load_model()
        
        try:
            conf_threshold = confidence or self.confidence_threshold
            
            # Ejecutar detección
            results = self.model.predict(
                image,
                conf=conf_threshold,
                verbose=False
            )
            
            detected_objects = []
            
            # Procesar resultados
            for result in results:
                boxes = result.boxes
                
                for box in boxes:
                    # Obtener coordenadas
                    x1, y1, x2, y2 = box.xyxy[0].cpu().numpy()
                    
                    # Calcular bounding box
                    bbox = BoundingBox(
                        x=float(x1),
                        y=float(y1),
                        width=float(x2 - x1),
                        height=float(y2 - y1)
                    )
                    
                    # Obtener clase y confianza
                    class_id = int(box.cls[0])
                    class_name = result.names[class_id]
                    confidence_score = float(box.conf[0])
                    
                    detected_objects.append(DetectedObject(
                        class_name=class_name,
                        confidence=confidence_score,
                        bounding_box=bbox
                    ))
            
            logger.info(f"🔍 Detectados {len(detected_objects)} objetos")
            return detected_objects
            
        except Exception as e:
            logger.error(f"❌ Error en detección: {e}")
            raise
    
    def detect_from_file(self, image_path: str) -> List[DetectedObject]:
        """
        Detectar objetos desde un archivo de imagen
        
        Args:
            image_path: Ruta al archivo de imagen
        
        Returns:
            Lista de objetos detectados
        """
        image = cv2.imread(image_path)
        if image is None:
            raise ValueError(f"No se pudo cargar la imagen: {image_path}")
        
        return self.detect(image)
    
    def detect_with_visualization(
        self, 
        image: np.ndarray,
        confidence: Optional[float] = None
    ) -> Tuple[List[DetectedObject], np.ndarray]:
        """
        Detectar objetos y generar imagen con visualización
        
        Args:
            image: Imagen en formato numpy array (BGR)
            confidence: Umbral de confianza (opcional)
        
        Returns:
            Tupla de (objetos_detectados, imagen_anotada)
        """
        detected_objects = self.detect(image, confidence)
        
        # Crear copia de la imagen para anotar
        annotated_image = image.copy()
        
        # Dibujar detecciones
        for obj in detected_objects:
            bbox = obj.bounding_box
            x1 = int(bbox.x)
            y1 = int(bbox.y)
            x2 = int(bbox.x + bbox.width)
            y2 = int(bbox.y + bbox.height)
            
            # Dibujar rectángulo
            cv2.rectangle(annotated_image, (x1, y1), (x2, y2), (0, 255, 0), 2)
            
            # Dibujar etiqueta
            label = f"{obj.class_name}: {obj.confidence:.2f}"
            cv2.putText(
                annotated_image, 
                label, 
                (x1, y1 - 10),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.5,
                (0, 255, 0),
                2
            )
        
        return detected_objects, annotated_image
    
    def count_objects_by_class(self, detected_objects: List[DetectedObject]) -> dict:
        """
        Contar objetos por clase
        
        Args:
            detected_objects: Lista de objetos detectados
        
        Returns:
            Diccionario con conteos por clase
        """
        counts = {}
        for obj in detected_objects:
            counts[obj.class_name] = counts.get(obj.class_name, 0) + 1
        return counts
    
    def filter_by_confidence(
        self, 
        detected_objects: List[DetectedObject],
        min_confidence: float
    ) -> List[DetectedObject]:
        """
        Filtrar objetos por confianza mínima
        
        Args:
            detected_objects: Lista de objetos detectados
            min_confidence: Confianza mínima
        
        Returns:
            Lista filtrada de objetos
        """
        return [
            obj for obj in detected_objects 
            if obj.confidence >= min_confidence
        ]
    
    def get_model_info(self) -> dict:
        """Obtener información del modelo"""
        if not self.is_loaded:
            self.load_model()
        
        return {
            "model_type": "YOLOv8",
            "model_path": str(self.model_path),
            "confidence_threshold": self.confidence_threshold,
            "classes_count": len(self.model.names) if self.model else 0,
            "is_loaded": self.is_loaded
        }


# Instancia global del detector
object_detector = ObjectDetector()
