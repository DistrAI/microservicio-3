"""
Endpoints de NLP
Análisis de sentimientos, detección de quejas, extracción de entidades
"""
from fastapi import APIRouter, HTTPException, status, Query
from loguru import logger
import time
from datetime import datetime
from typing import List, Optional

from app.database.schemas import (
    SentimentAnalysisRequest,
    SentimentAnalysis,
    SentimentStatsResponse,
    SentimentLabel
)
from app.models.sentiment_analyzer import sentiment_analyzer
from app.utils.text_processor import text_processor

router = APIRouter(prefix="/api/v1/nlp", tags=["NLP"])


@router.post("/analyze-sentiment", response_model=dict, status_code=status.HTTP_200_OK)
async def analyze_sentiment(request: SentimentAnalysisRequest):
    """
    Analizar sentimiento de un texto
    
    - **text**: Texto a analizar (máx 5000 caracteres)
    - **source**: Origen del texto (email, social, etc) - opcional
    - **customer_id**: ID del cliente - opcional
    - **product_id**: ID del producto - opcional
    - **order_id**: ID del pedido - opcional
    
    Returns:
        Análisis completo con sentimiento, entidades y quejas
    """
    start_time = time.time()
    
    try:
        logger.info("📝 Analizando sentimiento del texto...")
        
        # Validar texto
        if not request.text or len(request.text.strip()) < 10:
            raise HTTPException(
                status_code=400,
                detail="El texto debe tener al menos 10 caracteres"
            )
        
        # Limpiar texto
        clean_text = text_processor.clean_text(request.text)
        
        # Calcular hash
        text_hash = text_processor.calculate_text_hash(clean_text)
        
        # Detectar idioma
        language = text_processor.detect_language(clean_text)
        
        # Análisis de sentimiento
        sentiment, confidence, scores = sentiment_analyzer.analyze_sentiment(clean_text)
        
        # Extraer entidades
        entities = sentiment_analyzer.extract_entities(clean_text)
        
        # Extraer keywords
        keywords = sentiment_analyzer.extract_keywords(clean_text)
        
        # Detectar quejas
        is_complaint, complaint_categories, urgency = sentiment_analyzer.detect_complaint(clean_text)
        
        # Crear documento de análisis
        analysis = SentimentAnalysis(
            text=request.text,
            text_hash=text_hash,
            sentiment=sentiment,
            confidence=confidence,
            scores=scores,
            source=request.source,
            customer_id=request.customer_id,
            product_id=request.product_id,
            order_id=request.order_id,
            entities=entities,
            keywords=keywords,
            is_complaint=is_complaint,
            complaint_categories=complaint_categories,
            urgency_level=urgency,
            language=language,
            processing_time_ms=int((time.time() - start_time) * 1000)
        )
        
        # Guardar en MongoDB
        await analysis.save()
        
        logger.success(f"✅ Sentimiento: {sentiment.value} ({confidence:.2f})")
        
        return {
            "success": True,
            "sentiment": sentiment.value,
            "confidence": confidence,
            "scores": scores,
            "entities": entities,
            "keywords": keywords,
            "is_complaint": is_complaint,
            "complaint_details": {
                "categories": complaint_categories,
                "urgency_level": urgency
            } if is_complaint else None,
            "language": language,
            "text_stats": text_processor.get_text_stats(request.text),
            "processing_time_ms": analysis.processing_time_ms
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"❌ Error analizando sentimiento: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/analyze-batch", response_model=dict, status_code=status.HTTP_200_OK)
async def analyze_batch(texts: List[str]):
    """
    Analizar sentimiento de múltiples textos en lote
    
    - **texts**: Lista de textos a analizar
    
    Returns:
        Lista de análisis
    """
    try:
        logger.info(f"📝 Analizando {len(texts)} textos en lote...")
        
        if len(texts) > 100:
            raise HTTPException(
                status_code=400,
                detail="Máximo 100 textos por lote"
            )
        
        # Analizar en lote
        results = sentiment_analyzer.analyze_batch(texts)
        
        logger.success(f"✅ Analizados {len(results)} textos")
        
        return {
            "success": True,
            "total_analyzed": len(results),
            "results": results
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"❌ Error analizando lote: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/sentiment-stats", response_model=SentimentStatsResponse, status_code=status.HTTP_200_OK)
async def get_sentiment_stats(
    customer_id: Optional[str] = Query(None, description="Filtrar por cliente"),
    product_id: Optional[str] = Query(None, description="Filtrar por producto"),
    order_id: Optional[str] = Query(None, description="Filtrar por pedido"),
    source: Optional[str] = Query(None, description="Filtrar por fuente")
):
    """
    Obtener estadísticas de análisis de sentimientos
    
    - **customer_id**: Filtrar por cliente (opcional)
    - **product_id**: Filtrar por producto (opcional)
    - **order_id**: Filtrar por pedido (opcional)
    - **source**: Filtrar por fuente (opcional)
    
    Returns:
        Estadísticas detalladas
    """
    try:
        logger.info("📊 Consultando estadísticas de sentimientos...")
        
        # Construir filtros
        filters = {}
        if customer_id:
            filters['customer_id'] = customer_id
        if product_id:
            filters['product_id'] = product_id
        if order_id:
            filters['order_id'] = order_id
        if source:
            filters['source'] = source
        
        # Consultar análisis
        if filters:
            analyses = await SentimentAnalysis.find(filters).to_list()
        else:
            analyses = await SentimentAnalysis.find_all().to_list()
        
        total = len(analyses)
        
        if total == 0:
            return SentimentStatsResponse(
                total_analyses=0,
                positive_count=0,
                negative_count=0,
                neutral_count=0,
                positive_percentage=0.0,
                negative_percentage=0.0,
                neutral_percentage=0.0,
                avg_confidence=0.0,
                complaint_count=0,
                complaint_percentage=0.0
            )
        
        # Calcular conteos
        positive_count = sum(1 for a in analyses if a.sentiment == SentimentLabel.POSITIVE)
        negative_count = sum(1 for a in analyses if a.sentiment == SentimentLabel.NEGATIVE)
        neutral_count = sum(1 for a in analyses if a.sentiment == SentimentLabel.NEUTRAL)
        complaint_count = sum(1 for a in analyses if a.is_complaint)
        
        # Calcular promedios
        avg_confidence = sum(a.confidence for a in analyses) / total
        
        return SentimentStatsResponse(
            total_analyses=total,
            positive_count=positive_count,
            negative_count=negative_count,
            neutral_count=neutral_count,
            positive_percentage=round((positive_count / total) * 100, 2),
            negative_percentage=round((negative_count / total) * 100, 2),
            neutral_percentage=round((neutral_count / total) * 100, 2),
            avg_confidence=round(avg_confidence, 2),
            complaint_count=complaint_count,
            complaint_percentage=round((complaint_count / total) * 100, 2)
        )
        
    except Exception as e:
        logger.error(f"❌ Error consultando estadísticas: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/complaints", response_model=dict, status_code=status.HTTP_200_OK)
async def get_complaints(
    category: Optional[str] = Query(None, description="Filtrar por categoría"),
    urgency: Optional[str] = Query(None, description="Filtrar por urgencia"),
    limit: int = Query(50, ge=1, le=100, description="Límite de resultados")
):
    """
    Obtener quejas detectadas
    
    - **category**: Filtrar por categoría (entrega, calidad, atencion, producto)
    - **urgency**: Filtrar por urgencia (alta, media, baja)
    - **limit**: Límite de resultados (1-100)
    
    Returns:
        Lista de quejas
    """
    try:
        logger.info("📋 Consultando quejas...")
        
        # Filtrar quejas
        query = SentimentAnalysis.find(SentimentAnalysis.is_complaint == True)
        
        if category:
            query = query.find(SentimentAnalysis.complaint_categories == category)
        
        if urgency:
            query = query.find(SentimentAnalysis.urgency_level == urgency)
        
        # Ordenar por timestamp descendente
        complaints = await query.sort(-SentimentAnalysis.timestamp).limit(limit).to_list()
        
        return {
            "success": True,
            "total_complaints": len(complaints),
            "complaints": [
                {
                    "id": str(c.id),
                    "text": text_processor.truncate_text(c.text, 100),
                    "sentiment": c.sentiment.value,
                    "confidence": c.confidence,
                    "categories": c.complaint_categories,
                    "urgency_level": c.urgency_level,
                    "customer_id": c.customer_id,
                    "product_id": c.product_id,
                    "order_id": c.order_id,
                    "source": c.source,
                    "timestamp": c.timestamp.isoformat(),
                    "keywords": c.keywords[:5]  # Top 5 keywords
                }
                for c in complaints
            ]
        }
        
    except Exception as e:
        logger.error(f"❌ Error consultando quejas: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/trending-keywords", response_model=dict, status_code=status.HTTP_200_OK)
async def get_trending_keywords(
    sentiment: Optional[str] = Query(None, description="Filtrar por sentimiento"),
    limit: int = Query(20, ge=1, le=50, description="Límite de keywords")
):
    """
    Obtener palabras clave más mencionadas
    
    - **sentiment**: Filtrar por sentimiento (positivo, negativo, neutral)
    - **limit**: Límite de keywords (1-50)
    
    Returns:
        Lista de keywords con frecuencias
    """
    try:
        logger.info("🔤 Consultando keywords trending...")
        
        # Construir query
        if sentiment:
            sentiment_enum = SentimentLabel(sentiment)
            analyses = await SentimentAnalysis.find(
                SentimentAnalysis.sentiment == sentiment_enum
            ).to_list()
        else:
            analyses = await SentimentAnalysis.find_all().to_list()
        
        # Recolectar todas las keywords
        all_keywords = []
        for analysis in analyses:
            all_keywords.extend(analysis.keywords)
        
        # Contar frecuencias
        from collections import Counter
        keyword_counts = Counter(all_keywords)
        
        # Obtener top keywords
        top_keywords = keyword_counts.most_common(limit)
        
        return {
            "success": True,
            "total_keywords": len(keyword_counts),
            "keywords": [
                {"keyword": kw, "count": count}
                for kw, count in top_keywords
            ]
        }
        
    except Exception as e:
        logger.error(f"❌ Error consultando keywords: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/customer-sentiment/{customer_id}", response_model=dict, status_code=status.HTTP_200_OK)
async def get_customer_sentiment(customer_id: str):
    """
    Obtener historial de sentimientos de un cliente
    
    - **customer_id**: ID del cliente
    
    Returns:
        Historial de análisis del cliente
    """
    try:
        logger.info(f"👤 Consultando sentimientos del cliente: {customer_id}")
        
        # Buscar análisis del cliente
        analyses = await SentimentAnalysis.find(
            SentimentAnalysis.customer_id == customer_id
        ).sort(-SentimentAnalysis.timestamp).to_list()
        
        if not analyses:
            raise HTTPException(
                status_code=404,
                detail=f"No se encontraron análisis para el cliente {customer_id}"
            )
        
        # Calcular estadísticas del cliente
        total = len(analyses)
        positive = sum(1 for a in analyses if a.sentiment == SentimentLabel.POSITIVE)
        negative = sum(1 for a in analyses if a.sentiment == SentimentLabel.NEGATIVE)
        complaints = sum(1 for a in analyses if a.is_complaint)
        
        # Sentimiento general
        if positive > negative:
            overall_sentiment = "positivo"
        elif negative > positive:
            overall_sentiment = "negativo"
        else:
            overall_sentiment = "neutral"
        
        return {
            "success": True,
            "customer_id": customer_id,
            "total_analyses": total,
            "overall_sentiment": overall_sentiment,
            "statistics": {
                "positive": positive,
                "negative": negative,
                "neutral": total - positive - negative,
                "complaints": complaints
            },
            "recent_analyses": [
                {
                    "text": text_processor.truncate_text(a.text, 100),
                    "sentiment": a.sentiment.value,
                    "confidence": a.confidence,
                    "is_complaint": a.is_complaint,
                    "timestamp": a.timestamp.isoformat()
                }
                for a in analyses[:10]  # Últimos 10
            ]
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"❌ Error consultando sentimientos del cliente: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/model-info", response_model=dict, status_code=status.HTTP_200_OK)
async def get_nlp_model_info():
    """
    Obtener información de los modelos de NLP
    
    Returns:
        Información de modelos cargados
    """
    try:
        return {
            "success": True,
            "model_info": sentiment_analyzer.get_model_info()
        }
    except Exception as e:
        logger.error(f"❌ Error obteniendo info de modelos: {e}")
        raise HTTPException(status_code=500, detail=str(e))
