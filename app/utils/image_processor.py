"""
Utilidades para procesamiento de imágenes
"""
import cv2
import numpy as np
from PIL import Image
import base64
from io import BytesIO
from loguru import logger
from pathlib import Path
from typing import Optional, Tuple
from pyzbar import pyzbar
import hashlib

from app.config import settings


class ImageProcessor:
    """Procesador de imágenes"""
    
    @staticmethod
    def base64_to_image(base64_str: str) -> np.ndarray:
        """
        Convertir string base64 a imagen numpy
        
        Args:
            base64_str: String en base64
        
        Returns:
            Imagen en formato numpy array (BGR)
        """
        try:
            # Remover prefijo si existe (data:image/jpeg;base64,)
            if ',' in base64_str:
                base64_str = base64_str.split(',')[1]
            
            # Decodificar
            img_bytes = base64.b64decode(base64_str)
            nparr = np.frombuffer(img_bytes, np.uint8)
            image = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
            
            if image is None:
                raise ValueError("No se pudo decodificar la imagen")
            
            return image
            
        except Exception as e:
            logger.error(f"❌ Error convirtiendo base64 a imagen: {e}")
            raise
    
    @staticmethod
    def image_to_base64(image: np.ndarray, format: str = 'JPEG') -> str:
        """
        Convertir imagen numpy a string base64
        
        Args:
            image: Imagen en formato numpy
            format: Formato de salida (JPEG, PNG)
        
        Returns:
            String en base64
        """
        try:
            # Convertir BGR a RGB
            if len(image.shape) == 3 and image.shape[2] == 3:
                image_rgb = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
            else:
                image_rgb = image
            
            # Convertir a PIL
            pil_image = Image.fromarray(image_rgb)
            
            # Convertir a bytes
            buffered = BytesIO()
            pil_image.save(buffered, format=format, quality=settings.image_quality)
            
            # Encodear a base64
            img_str = base64.b64encode(buffered.getvalue()).decode()
            
            return f"data:image/{format.lower()};base64,{img_str}"
            
        except Exception as e:
            logger.error(f"❌ Error convirtiendo imagen a base64: {e}")
            raise
    
    @staticmethod
    def resize_image(
        image: np.ndarray, 
        max_dimension: Optional[int] = None
    ) -> np.ndarray:
        """
        Redimensionar imagen manteniendo aspect ratio
        
        Args:
            image: Imagen original
            max_dimension: Dimensión máxima
        
        Returns:
            Imagen redimensionada
        """
        max_dim = max_dimension or settings.max_image_dimension
        height, width = image.shape[:2]
        
        if height <= max_dim and width <= max_dim:
            return image
        
        # Calcular nuevo tamaño
        if height > width:
            new_height = max_dim
            new_width = int(width * (max_dim / height))
        else:
            new_width = max_dim
            new_height = int(height * (max_dim / width))
        
        resized = cv2.resize(image, (new_width, new_height), interpolation=cv2.INTER_AREA)
        return resized
    
    @staticmethod
    def enhance_image(image: np.ndarray) -> np.ndarray:
        """
        Mejorar calidad de imagen
        
        Args:
            image: Imagen original
        
        Returns:
            Imagen mejorada
        """
        # Convertir a LAB
        lab = cv2.cvtColor(image, cv2.COLOR_BGR2LAB)
        l, a, b = cv2.split(lab)
        
        # Aplicar CLAHE (Contrast Limited Adaptive Histogram Equalization)
        clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
        l = clahe.apply(l)
        
        # Fusionar canales
        enhanced = cv2.merge([l, a, b])
        enhanced = cv2.cvtColor(enhanced, cv2.COLOR_LAB2BGR)
        
        return enhanced
    
    @staticmethod
    def detect_blur(image: np.ndarray) -> Tuple[bool, float]:
        """
        Detectar si una imagen está borrosa
        
        Args:
            image: Imagen a analizar
        
        Returns:
            Tupla de (es_borrosa, score)
        """
        # Convertir a escala de grises
        gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
        
        # Calcular Laplacian variance
        laplacian_var = cv2.Laplacian(gray, cv2.CV_64F).var()
        
        # Umbral típico: menos de 100 es borroso
        is_blurry = laplacian_var < 100
        
        return is_blurry, float(laplacian_var)
    
    @staticmethod
    def detect_barcodes(image: np.ndarray) -> list:
        """
        Detectar códigos de barras y QR en la imagen
        
        Args:
            image: Imagen a analizar
        
        Returns:
            Lista de códigos detectados
        """
        try:
            barcodes = pyzbar.decode(image)
            
            results = []
            for barcode in barcodes:
                barcode_data = barcode.data.decode('utf-8')
                barcode_type = barcode.type
                
                # Obtener ubicación
                x, y, w, h = barcode.rect
                
                results.append({
                    "data": barcode_data,
                    "type": barcode_type,
                    "location": {
                        "x": x,
                        "y": y,
                        "width": w,
                        "height": h
                    }
                })
            
            return results
            
        except Exception as e:
            logger.error(f"❌ Error detectando códigos: {e}")
            return []
    
    @staticmethod
    def calculate_image_hash(image: np.ndarray) -> str:
        """
        Calcular hash único de la imagen
        
        Args:
            image: Imagen
        
        Returns:
            Hash MD5 de la imagen
        """
        # Convertir imagen a bytes
        success, buffer = cv2.imencode('.jpg', image)
        if not success:
            raise ValueError("Error al encodear imagen")
        
        # Calcular hash
        image_bytes = buffer.tobytes()
        hash_md5 = hashlib.md5(image_bytes).hexdigest()
        
        return hash_md5
    
    @staticmethod
    def save_image(
        image: np.ndarray, 
        filename: str,
        folder: str = "uploads"
    ) -> Path:
        """
        Guardar imagen en disco
        
        Args:
            image: Imagen a guardar
            filename: Nombre del archivo
            folder: Carpeta destino
        
        Returns:
            Path del archivo guardado
        """
        folder_path = Path(folder)
        folder_path.mkdir(parents=True, exist_ok=True)
        
        file_path = folder_path / filename
        cv2.imwrite(str(file_path), image)
        
        logger.info(f"💾 Imagen guardada: {file_path}")
        return file_path
    
    @staticmethod
    def validate_image(base64_str: str) -> Tuple[bool, str]:
        """
        Validar imagen antes de procesarla
        
        Args:
            base64_str: String en base64
        
        Returns:
            Tupla de (es_válida, mensaje)
        """
        try:
            # Calcular tamaño
            if ',' in base64_str:
                base64_data = base64_str.split(',')[1]
            else:
                base64_data = base64_str
            
            img_bytes = base64.b64decode(base64_data)
            size_bytes = len(img_bytes)
            
            # Validar tamaño
            if size_bytes > settings.max_image_size:
                return False, f"Imagen muy grande ({size_bytes} bytes, máx {settings.max_image_size})"
            
            # Intentar decodificar
            nparr = np.frombuffer(img_bytes, np.uint8)
            image = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
            
            if image is None:
                return False, "No se pudo decodificar la imagen"
            
            # Validar dimensiones
            height, width = image.shape[:2]
            if height < 50 or width < 50:
                return False, "Imagen muy pequeña (mínimo 50x50)"
            
            return True, "OK"
            
        except Exception as e:
            return False, f"Error validando imagen: {str(e)}"
    
    @staticmethod
    def draw_bounding_boxes(
        image: np.ndarray,
        objects: list,
        color: Tuple[int, int, int] = (0, 255, 0),
        thickness: int = 2
    ) -> np.ndarray:
        """
        Dibujar bounding boxes en la imagen
        
        Args:
            image: Imagen base
            objects: Lista de objetos detectados
            color: Color del box (BGR)
            thickness: Grosor de línea
        
        Returns:
            Imagen con boxes dibujados
        """
        result = image.copy()
        
        for obj in objects:
            bbox = obj.bounding_box
            x1 = int(bbox.x)
            y1 = int(bbox.y)
            x2 = int(bbox.x + bbox.width)
            y2 = int(bbox.y + bbox.height)
            
            # Dibujar rectángulo
            cv2.rectangle(result, (x1, y1), (x2, y2), color, thickness)
            
            # Dibujar label
            label = f"{obj.class_name}: {obj.confidence:.2f}"
            cv2.putText(
                result,
                label,
                (x1, y1 - 10),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.5,
                color,
                2
            )
        
        return result


# Instancia global
image_processor = ImageProcessor()
