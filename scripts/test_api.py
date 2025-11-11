"""
Script de tests automatizados para VisionIA
Verifica que todos los endpoints funcionen correctamente
"""
import sys
import os
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

import requests
import json
import base64
from loguru import logger
from typing import Dict
from pathlib import Path
import numpy as np
import cv2


# Configuración
API_URL = "http://localhost:8002"
API_V1 = f"{API_URL}/api/v1"


class APITester:
    """Clase para ejecutar tests de la API"""
    
    def __init__(self):
        self.passed = 0
        self.failed = 0
        self.results = []
    
    def test(self, name: str, method: str, url: str, data: Dict = None, expected_status: int = 200):
        """Ejecutar un test individual"""
        logger.info(f"\n{'='*70}")
        logger.info(f"🧪 Test: {name}")
        logger.info(f"{'='*70}")
        
        try:
            if method == "GET":
                response = requests.get(url)
            elif method == "POST":
                response = requests.post(url, json=data)
            else:
                raise ValueError(f"Método no soportado: {method}")
            
            # Verificar status code
            if response.status_code == expected_status:
                logger.success(f"✅ PASSED - Status: {response.status_code}")
                self.passed += 1
                self.results.append({"test": name, "status": "PASSED"})
                
                # Mostrar respuesta
                try:
                    response_data = response.json()
                    logger.info(f"Response: {json.dumps(response_data, indent=2, ensure_ascii=False)[:500]}...")
                except:
                    logger.info(f"Response: {response.text[:500]}...")
            else:
                logger.error(f"❌ FAILED - Expected {expected_status}, got {response.status_code}")
                logger.error(f"Response: {response.text[:500]}")
                self.failed += 1
                self.results.append({"test": name, "status": "FAILED"})
        
        except Exception as e:
            logger.error(f"❌ FAILED - Error: {e}")
            self.failed += 1
            self.results.append({"test": name, "status": "FAILED"})
    
    def print_summary(self):
        """Imprimir resumen de tests"""
        logger.info(f"\n{'='*70}")
        logger.info("📊 RESUMEN DE TESTS")
        logger.info(f"{'='*70}")
        logger.info(f"✅ Passed: {self.passed}")
        logger.info(f"❌ Failed: {self.failed}")
        logger.info(f"📈 Total: {self.passed + self.failed}")
        logger.info(f"{'='*70}\n")


def create_test_image() -> str:
    """Crear imagen de prueba en base64"""
    # Crear imagen simple con OpenCV
    img = np.zeros((480, 640, 3), dtype=np.uint8)
    
    # Dibujar rectángulos de colores
    cv2.rectangle(img, (50, 50), (200, 200), (255, 0, 0), -1)  # Azul
    cv2.rectangle(img, (250, 50), (400, 200), (0, 255, 0), -1)  # Verde
    cv2.rectangle(img, (450, 50), (590, 200), (0, 0, 255), -1)  # Rojo
    
    # Añadir texto
    cv2.putText(img, "Test Image", (200, 300), cv2.FONT_HERSHEY_SIMPLEX, 2, (255, 255, 255), 3)
    
    # Convertir a base64
    _, buffer = cv2.imencode('.jpg', img)
    img_base64 = base64.b64encode(buffer).decode('utf-8')
    
    return f"data:image/jpeg;base64,{img_base64}"


def main():
    """Función principal de tests"""
    tester = APITester()
    
    logger.info("=" * 70)
    logger.info("🚀 Iniciando tests de VisionIA API")
    logger.info("=" * 70)
    
    # 1. Test de root
    tester.test(
        "Root endpoint",
        "GET",
        API_URL
    )
    
    # 2. Test de health
    tester.test(
        "Health check",
        "GET",
        f"{API_URL}/health"
    )
    
    # 3. Test de info
    tester.test(
        "API info",
        "GET",
        f"{API_V1}/info"
    )
    
    # 4. Test de model info - Vision
    tester.test(
        "Vision model info",
        "GET",
        f"{API_V1}/vision/model-info"
    )
    
    # 5. Test de model info - NLP
    tester.test(
        "NLP model info",
        "GET",
        f"{API_V1}/nlp/model-info"
    )
    
    # Crear imagen de prueba
    test_image = create_test_image()
    
    # 6. Test de detección de objetos
    tester.test(
        "Object detection",
        "POST",
        f"{API_V1}/vision/detect-objects",
        data={
            "image_base64": test_image,
            "context": "test image",
            "min_confidence": 0.3
        }
    )
    
    # 7. Test de verificación de entrega
    tester.test(
        "Delivery verification",
        "POST",
        f"{API_V1}/vision/verify-delivery",
        data={
            "delivery_id": "TEST001",
            "order_id": "ORD001",
            "driver_id": "DRV001",
            "image_base64": test_image,
            "expected_products": ["Caja Grande", "Paquete"],
            "latitude": 19.4326,
            "longitude": -99.1332
        }
    )
    
    # 8. Test de análisis de sentimiento - Positivo
    tester.test(
        "Sentiment analysis - Positive",
        "POST",
        f"{API_V1}/nlp/analyze-sentiment",
        data={
            "text": "El servicio fue excelente, muy rápido y el producto llegó en perfecto estado. Totalmente recomendado!",
            "source": "email",
            "customer_id": "CUST001"
        }
    )
    
    # 9. Test de análisis de sentimiento - Negativo
    tester.test(
        "Sentiment analysis - Negative",
        "POST",
        f"{API_V1}/nlp/analyze-sentiment",
        data={
            "text": "Pésimo servicio, el producto llegó tarde y en mal estado. Muy decepcionado con la empresa.",
            "source": "social",
            "customer_id": "CUST002"
        }
    )
    
    # 10. Test de análisis de sentimiento - Con queja
    tester.test(
        "Sentiment analysis - Complaint",
        "POST",
        f"{API_V1}/nlp/analyze-sentiment",
        data={
            "text": "Urgente: Mi pedido no ha llegado después de una semana. El producto está dañado y nadie responde mis llamadas.",
            "source": "email",
            "customer_id": "CUST003",
            "order_id": "ORD002"
        }
    )
    
    # 11. Test de análisis en lote
    tester.test(
        "Batch sentiment analysis",
        "POST",
        f"{API_V1}/nlp/analyze-batch",
        data=[
            "Muy buen servicio",
            "Producto de mala calidad",
            "Todo bien, gracias",
            "No llegó mi pedido",
            "Excelente atención al cliente"
        ]
    )
    
    # 12. Test de estadísticas de sentimientos
    tester.test(
        "Sentiment statistics",
        "GET",
        f"{API_V1}/nlp/sentiment-stats"
    )
    
    # 13. Test de quejas
    tester.test(
        "Get complaints",
        "GET",
        f"{API_V1}/nlp/complaints?limit=10"
    )
    
    # 14. Test de keywords trending
    tester.test(
        "Trending keywords",
        "GET",
        f"{API_V1}/nlp/trending-keywords?limit=10"
    )
    
    # 15. Test de estadísticas de verificación
    tester.test(
        "Verification statistics",
        "GET",
        f"{API_V1}/vision/stats"
    )
    
    # Imprimir resumen
    tester.print_summary()
    
    # Retornar código de salida
    return 0 if tester.failed == 0 else 1


if __name__ == "__main__":
    exit(main())
