"""
Analizador de sentimientos usando BERT Multilingual
Análisis de feedback de clientes y detección de quejas
"""
from transformers import AutoTokenizer, AutoModelForSequenceClassification, pipeline
import torch
from loguru import logger
from typing import Dict, List, Tuple
import re
import spacy
from collections import Counter

from app.config import settings
from app.database.schemas import SentimentLabel


class SentimentAnalyzer:
    """Analizador de sentimientos con BERT y NLP"""
    
    def __init__(self):
        self.model = None
        self.tokenizer = None
        self.sentiment_pipeline = None
        self.nlp = None  # Spacy para NLP avanzado
        self.is_loaded = False
        
        # Palabras clave para detección de quejas
        self.complaint_keywords = {
            "entrega": ["tarde", "retraso", "demora", "perdido", "nunca llegó", "no llegó"],
            "calidad": ["roto", "dañado", "defectuoso", "malo", "mala calidad", "problema"],
            "atencion": ["servicio", "atención", "respuesta", "ignorado", "mal trato"],
            "producto": ["incorrecto", "equivocado", "faltan", "no es", "diferente"]
        }
        
        # Palabras para detectar urgencia
        self.urgency_keywords = {
            "alta": ["urgente", "inmediato", "ya", "ahora", "rápido", "cuanto antes"],
            "media": ["pronto", "espero", "necesito", "cuando"],
            "baja": ["eventualmente", "algún día", "cuando puedas"]
        }
    
    def load_models(self):
        """Cargar modelos de BERT y Spacy"""
        try:
            if self.is_loaded:
                return
            
            logger.info("📦 Cargando modelos de NLP...")
            
            # Cargar BERT para análisis de sentimiento
            model_name = settings.sentiment_model
            logger.info(f"Cargando BERT: {model_name}")
            
            self.tokenizer = AutoTokenizer.from_pretrained(model_name)
            self.model = AutoModelForSequenceClassification.from_pretrained(model_name)
            
            # Crear pipeline de sentimientos
            self.sentiment_pipeline = pipeline(
                "sentiment-analysis",
                model=self.model,
                tokenizer=self.tokenizer,
                device=0 if torch.cuda.is_available() else -1
            )
            
            # Cargar Spacy para NLP avanzado
            try:
                logger.info(f"Cargando Spacy: {settings.spacy_model}")
                self.nlp = spacy.load(settings.spacy_model)
            except OSError:
                logger.warning("⚠️ Modelo Spacy no encontrado, usando modelo base")
                self.nlp = spacy.load("es_core_news_sm")
            
            self.is_loaded = True
            logger.success("✅ Modelos NLP cargados exitosamente")
            
        except Exception as e:
            logger.error(f"❌ Error cargando modelos NLP: {e}")
            raise
    
    def preprocess_text(self, text: str) -> str:
        """Preprocesar texto"""
        # Limpiar texto
        text = text.strip()
        text = re.sub(r'\s+', ' ', text)  # Múltiples espacios
        text = re.sub(r'http\S+', '', text)  # URLs
        
        # Limitar longitud
        if len(text) > settings.max_text_length:
            text = text[:settings.max_text_length]
        
        return text
    
    def analyze_sentiment(self, text: str) -> Tuple[SentimentLabel, float, Dict[str, float]]:
        """
        Analizar sentimiento de un texto
        
        Args:
            text: Texto a analizar
        
        Returns:
            Tupla de (sentimiento, confianza, scores)
        """
        if not self.is_loaded:
            self.load_models()
        
        try:
            # Preprocesar
            text = self.preprocess_text(text)
            
            if not text:
                return SentimentLabel.NEUTRAL, 0.0, {}
            
            # Analizar con BERT
            result = self.sentiment_pipeline(text)[0]
            
            # Convertir resultado a nuestro formato
            # El modelo retorna 1-5 estrellas, convertimos a positivo/negativo/neutral
            label_map = {
                "1 star": (SentimentLabel.NEGATIVE, 0.9),
                "2 stars": (SentimentLabel.NEGATIVE, 0.6),
                "3 stars": (SentimentLabel.NEUTRAL, 0.7),
                "4 stars": (SentimentLabel.POSITIVE, 0.6),
                "5 stars": (SentimentLabel.POSITIVE, 0.9)
            }
            
            sentiment, base_confidence = label_map.get(
                result['label'], 
                (SentimentLabel.NEUTRAL, result['score'])
            )
            
            # Calcular scores por categoría
            scores = self._calculate_sentiment_scores(text, sentiment, result['score'])
            
            return sentiment, result['score'], scores
            
        except Exception as e:
            logger.error(f"❌ Error en análisis de sentimiento: {e}")
            return SentimentLabel.NEUTRAL, 0.0, {}
    
    def _calculate_sentiment_scores(
        self, 
        text: str, 
        sentiment: SentimentLabel,
        confidence: float
    ) -> Dict[str, float]:
        """Calcular scores detallados por sentimiento"""
        scores = {
            "positivo": 0.0,
            "negativo": 0.0,
            "neutral": 0.0
        }
        
        if sentiment == SentimentLabel.POSITIVE:
            scores["positivo"] = confidence
            scores["negativo"] = (1 - confidence) * 0.3
            scores["neutral"] = (1 - confidence) * 0.7
        elif sentiment == SentimentLabel.NEGATIVE:
            scores["negativo"] = confidence
            scores["positivo"] = (1 - confidence) * 0.3
            scores["neutral"] = (1 - confidence) * 0.7
        else:  # NEUTRAL
            scores["neutral"] = confidence
            scores["positivo"] = (1 - confidence) * 0.5
            scores["negativo"] = (1 - confidence) * 0.5
        
        return scores
    
    def extract_entities(self, text: str) -> Dict[str, List[str]]:
        """
        Extraer entidades del texto usando Spacy
        
        Args:
            text: Texto a analizar
        
        Returns:
            Diccionario de entidades por tipo
        """
        if not self.is_loaded:
            self.load_models()
        
        try:
            doc = self.nlp(text)
            
            entities = {
                "personas": [],
                "organizaciones": [],
                "lugares": [],
                "productos": [],
                "fechas": []
            }
            
            for ent in doc.ents:
                if ent.label_ == "PER":
                    entities["personas"].append(ent.text)
                elif ent.label_ == "ORG":
                    entities["organizaciones"].append(ent.text)
                elif ent.label_ == "LOC":
                    entities["lugares"].append(ent.text)
                elif ent.label_ in ["MISC", "PRODUCT"]:
                    entities["productos"].append(ent.text)
                elif ent.label_ == "DATE":
                    entities["fechas"].append(ent.text)
            
            return entities
            
        except Exception as e:
            logger.error(f"❌ Error extrayendo entidades: {e}")
            return {}
    
    def extract_keywords(self, text: str, top_n: int = 10) -> List[str]:
        """
        Extraer palabras clave del texto
        
        Args:
            text: Texto a analizar
            top_n: Número de palabras clave a retornar
        
        Returns:
            Lista de palabras clave
        """
        if not self.is_loaded:
            self.load_models()
        
        try:
            doc = self.nlp(text)
            
            # Filtrar por tipo de palabra (sustantivos, adjetivos, verbos)
            words = [
                token.lemma_.lower() 
                for token in doc 
                if token.pos_ in ['NOUN', 'ADJ', 'VERB'] 
                and not token.is_stop 
                and len(token.text) > 3
            ]
            
            # Contar frecuencias
            word_freq = Counter(words)
            
            # Retornar las más comunes
            return [word for word, _ in word_freq.most_common(top_n)]
            
        except Exception as e:
            logger.error(f"❌ Error extrayendo keywords: {e}")
            return []
    
    def detect_complaint(self, text: str) -> Tuple[bool, List[str], str]:
        """
        Detectar si el texto es una queja
        
        Args:
            text: Texto a analizar
        
        Returns:
            Tupla de (es_queja, categorías, nivel_urgencia)
        """
        text_lower = text.lower()
        
        # Detectar categorías de queja
        categories = []
        for category, keywords in self.complaint_keywords.items():
            if any(keyword in text_lower for keyword in keywords):
                categories.append(category)
        
        is_complaint = len(categories) > 0
        
        # Detectar nivel de urgencia
        urgency = "baja"
        for level, keywords in self.urgency_keywords.items():
            if any(keyword in text_lower for keyword in keywords):
                urgency = level
                break
        
        return is_complaint, categories, urgency
    
    def analyze_batch(self, texts: List[str]) -> List[Dict]:
        """
        Analizar múltiples textos en lote
        
        Args:
            texts: Lista de textos
        
        Returns:
            Lista de resultados
        """
        results = []
        
        for text in texts:
            sentiment, confidence, scores = self.analyze_sentiment(text)
            entities = self.extract_entities(text)
            keywords = self.extract_keywords(text)
            is_complaint, categories, urgency = self.detect_complaint(text)
            
            results.append({
                "text": text[:100] + "..." if len(text) > 100 else text,
                "sentiment": sentiment,
                "confidence": confidence,
                "scores": scores,
                "entities": entities,
                "keywords": keywords,
                "is_complaint": is_complaint,
                "complaint_categories": categories,
                "urgency_level": urgency
            })
        
        return results
    
    def get_model_info(self) -> dict:
        """Obtener información del modelo"""
        return {
            "bert_model": settings.sentiment_model,
            "spacy_model": settings.spacy_model,
            "max_text_length": settings.max_text_length,
            "supported_languages": settings.get_supported_languages(),
            "is_loaded": self.is_loaded,
            "device": "cuda" if torch.cuda.is_available() else "cpu"
        }


# Instancia global del analizador
sentiment_analyzer = SentimentAnalyzer()
