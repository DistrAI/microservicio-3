"""
Endpoints de Visión Artificial
Detección de objetos, verificación de entregas, códigos de barras
"""
from fastapi import APIRouter, HTTPException, status
from loguru import logger
import time
from datetime import datetime
from typing import List

from app.database.schemas import (
    DeliveryVerificationRequest,
    ObjectDetectionRequest,
    BarcodeDetectionRequest,
    DeliveryVerification,
    ObjectDetection,
    ProductClassification,
    VerificationStatus,
    ProductMatch
)
from app.models.object_detector import object_detector
from app.models.product_classifier import product_classifier
from app.utils.image_processor import image_processor

router = APIRouter(prefix="/api/v1/vision", tags=["Vision AI"])


@router.post("/verify-delivery", response_model=dict, status_code=status.HTTP_200_OK)
async def verify_delivery(request: DeliveryVerificationRequest):
    """
    Verificar una entrega mediante reconocimiento de productos en foto
    
    - **delivery_id**: ID de la entrega
    - **order_id**: ID del pedido (opcional)
    - **driver_id**: ID del repartidor (opcional)
    - **image_base64**: Imagen codificada en base64
    - **expected_products**: Lista de productos esperados
    - **latitude**: Latitud GPS (opcional)
    - **longitude**: Longitud GPS (opcional)
    
    Returns:
        Resultado de la verificación con objetos detectados
    """
    start_time = time.time()
    
    try:
        logger.info(f"📸 Verificando entrega: {request.delivery_id}")
        
        # Validar imagen
        is_valid, msg = image_processor.validate_image(request.image_base64)
        if not is_valid:
            raise HTTPException(status_code=400, detail=msg)
        
        # Convertir base64 a imagen
        image = image_processor.base64_to_image(request.image_base64)
        
        # Calcular hash de la imagen
        image_hash = image_processor.calculate_image_hash(image)
        
        # Guardar imagen
        filename = f"delivery_{request.delivery_id}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.jpg"
        image_path = image_processor.save_image(image, filename, "uploads/deliveries")
        
        # Detectar objetos
        detected_objects = object_detector.detect(image)
        
        # Contar objetos por clase
        object_counts = object_detector.count_objects_by_class(detected_objects)
        
        # Verificar productos esperados
        product_matches = []
        detected_products = []
        
        for obj in detected_objects:
            detected_products.append(obj.class_name)
        
        # Comparar con productos esperados
        for expected in request.expected_products:
            found = False
            confidence = 0.0
            
            for obj in detected_objects:
                # Búsqueda simple por nombre (mejorar con embeddings)
                if expected.lower() in obj.class_name.lower():
                    found = True
                    confidence = obj.confidence
                    break
            
            product_matches.append(ProductMatch(
                product_name=expected,
                expected=True,
                detected=found,
                confidence=confidence
            ))
        
        # Calcular score de verificación
        matched_count = sum(1 for m in product_matches if m.detected)
        verification_score = matched_count / len(request.expected_products) if request.expected_products else 0.0
        
        # Determinar status
        if verification_score >= 0.8:
            verification_status = VerificationStatus.VERIFIED
            is_valid_delivery = True
        elif verification_score >= 0.5:
            verification_status = VerificationStatus.PENDING
            is_valid_delivery = False
        else:
            verification_status = VerificationStatus.REJECTED
            is_valid_delivery = False
        
        # Crear documento de verificación
        verification = DeliveryVerification(
            delivery_id=request.delivery_id,
            order_id=request.order_id,
            driver_id=request.driver_id,
            image_url=str(image_path),
            image_hash=image_hash,
            detected_objects=detected_objects,
            product_matches=product_matches,
            expected_products=request.expected_products,
            detected_products=detected_products,
            status=verification_status,
            verification_score=verification_score,
            is_valid=is_valid_delivery,
            latitude=request.latitude,
            longitude=request.longitude,
            processing_time_ms=int((time.time() - start_time) * 1000)
        )
        
        # Guardar en MongoDB
        await verification.save()
        
        logger.success(f"✅ Entrega verificada: {request.delivery_id} - Score: {verification_score:.2f}")
        
        return {
            "success": True,
            "delivery_id": request.delivery_id,
            "status": verification_status.value,
            "is_valid": is_valid_delivery,
            "verification_score": verification_score,
            "expected_products": request.expected_products,
            "detected_products": detected_products,
            "product_matches": [
                {
                    "product": m.product_name,
                    "detected": m.detected,
                    "confidence": m.confidence
                }
                for m in product_matches
            ],
            "total_objects_detected": len(detected_objects),
            "object_counts": object_counts,
            "image_url": str(image_path),
            "processing_time_ms": verification.processing_time_ms
        }
        
    except Exception as e:
        logger.error(f"❌ Error verificando entrega: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/detect-objects", response_model=dict, status_code=status.HTTP_200_OK)
async def detect_objects(request: ObjectDetectionRequest):
    """
    Detectar objetos en una imagen
    
    - **image_base64**: Imagen codificada en base64
    - **context**: Contexto de la imagen (opcional)
    - **min_confidence**: Confianza mínima (default: 0.5)
    
    Returns:
        Lista de objetos detectados
    """
    start_time = time.time()
    
    try:
        logger.info("🔍 Detectando objetos en imagen...")
        
        # Validar imagen
        is_valid, msg = image_processor.validate_image(request.image_base64)
        if not is_valid:
            raise HTTPException(status_code=400, detail=msg)
        
        # Convertir base64 a imagen
        image = image_processor.base64_to_image(request.image_base64)
        
        # Calcular hash
        image_hash = image_processor.calculate_image_hash(image)
        
        # Guardar imagen
        filename = f"detection_{datetime.now().strftime('%Y%m%d_%H%M%S')}.jpg"
        image_path = image_processor.save_image(image, filename, "uploads/detections")
        
        # Detectar objetos
        detected_objects = object_detector.detect(image, confidence=request.min_confidence)
        
        # Filtrar por confianza
        filtered_objects = object_detector.filter_by_confidence(
            detected_objects,
            request.min_confidence
        )
        
        # Obtener dimensiones de imagen
        height, width = image.shape[:2]
        
        # Crear documento de detección
        detection = ObjectDetection(
            image_url=str(image_path),
            image_hash=image_hash,
            objects=filtered_objects,
            total_objects=len(filtered_objects),
            image_width=width,
            image_height=height,
            image_format="jpg",
            context=request.context,
            processing_time_ms=int((time.time() - start_time) * 1000)
        )
        
        # Guardar en MongoDB
        await detection.save()
        
        # Contar por clase
        object_counts = object_detector.count_objects_by_class(filtered_objects)
        
        logger.success(f"✅ Detectados {len(filtered_objects)} objetos")
        
        return {
            "success": True,
            "total_objects": len(filtered_objects),
            "objects": [
                {
                    "class": obj.class_name,
                    "confidence": obj.confidence,
                    "bounding_box": {
                        "x": obj.bounding_box.x,
                        "y": obj.bounding_box.y,
                        "width": obj.bounding_box.width,
                        "height": obj.bounding_box.height
                    }
                }
                for obj in filtered_objects
            ],
            "object_counts": object_counts,
            "image_dimensions": {"width": width, "height": height},
            "image_url": str(image_path),
            "processing_time_ms": detection.processing_time_ms
        }
        
    except Exception as e:
        logger.error(f"❌ Error detectando objetos: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/scan-barcode", response_model=dict, status_code=status.HTTP_200_OK)
async def scan_barcode(request: BarcodeDetectionRequest):
    """
    Escanear códigos de barras o QR en una imagen
    
    - **image_base64**: Imagen codificada en base64
    
    Returns:
        Lista de códigos detectados
    """
    try:
        logger.info("📊 Escaneando códigos de barras...")
        
        # Validar imagen
        is_valid, msg = image_processor.validate_image(request.image_base64)
        if not is_valid:
            raise HTTPException(status_code=400, detail=msg)
        
        # Convertir base64 a imagen
        image = image_processor.base64_to_image(request.image_base64)
        
        # Detectar códigos
        barcodes = image_processor.detect_barcodes(image)
        
        if not barcodes:
            return {
                "success": True,
                "message": "No se detectaron códigos de barras",
                "barcodes": []
            }
        
        logger.success(f"✅ Detectados {len(barcodes)} códigos")
        
        return {
            "success": True,
            "total_barcodes": len(barcodes),
            "barcodes": barcodes
        }
        
    except Exception as e:
        logger.error(f"❌ Error escaneando códigos: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/history/{delivery_id}", response_model=dict, status_code=status.HTTP_200_OK)
async def get_delivery_history(delivery_id: str):
    """
    Obtener historial de verificaciones de una entrega
    
    - **delivery_id**: ID de la entrega
    
    Returns:
        Historial de verificaciones
    """
    try:
        logger.info(f"📋 Consultando historial de entrega: {delivery_id}")
        
        # Buscar verificaciones
        verifications = await DeliveryVerification.find(
            DeliveryVerification.delivery_id == delivery_id
        ).sort(-DeliveryVerification.timestamp).to_list()
        
        if not verifications:
            raise HTTPException(
                status_code=404,
                detail=f"No se encontraron verificaciones para la entrega {delivery_id}"
            )
        
        return {
            "success": True,
            "delivery_id": delivery_id,
            "total_verifications": len(verifications),
            "verifications": [
                {
                    "timestamp": v.timestamp.isoformat(),
                    "status": v.status.value,
                    "verification_score": v.verification_score,
                    "is_valid": v.is_valid,
                    "detected_products": v.detected_products,
                    "image_url": v.image_url
                }
                for v in verifications
            ]
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"❌ Error consultando historial: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/stats", response_model=dict, status_code=status.HTTP_200_OK)
async def get_verification_stats():
    """
    Obtener estadísticas de verificaciones
    
    Returns:
        Estadísticas generales
    """
    try:
        logger.info("📊 Consultando estadísticas de verificaciones...")
        
        # Contar verificaciones totales
        total = await DeliveryVerification.count()
        
        # Contar por status
        verified = await DeliveryVerification.find(
            DeliveryVerification.status == VerificationStatus.VERIFIED
        ).count()
        
        rejected = await DeliveryVerification.find(
            DeliveryVerification.status == VerificationStatus.REJECTED
        ).count()
        
        pending = await DeliveryVerification.find(
            DeliveryVerification.status == VerificationStatus.PENDING
        ).count()
        
        # Calcular score promedio
        all_verifications = await DeliveryVerification.find_all().to_list()
        avg_score = sum(v.verification_score for v in all_verifications) / total if total > 0 else 0.0
        
        return {
            "success": True,
            "total_verifications": total,
            "verified": verified,
            "rejected": rejected,
            "pending": pending,
            "avg_verification_score": round(avg_score, 2),
            "verified_percentage": round((verified / total * 100), 2) if total > 0 else 0,
            "rejected_percentage": round((rejected / total * 100), 2) if total > 0 else 0
        }
        
    except Exception as e:
        logger.error(f"❌ Error consultando estadísticas: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/model-info", response_model=dict, status_code=status.HTTP_200_OK)
async def get_model_info():
    """
    Obtener información de los modelos de visión
    
    Returns:
        Información de modelos cargados
    """
    try:
        return {
            "success": True,
            "object_detector": object_detector.get_model_info(),
            "product_classifier": product_classifier.get_model_info()
        }
    except Exception as e:
        logger.error(f"❌ Error obteniendo info de modelos: {e}")
        raise HTTPException(status_code=500, detail=str(e))
