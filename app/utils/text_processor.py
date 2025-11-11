"""
Utilidades para procesamiento de texto
"""
import re
import hashlib
from typing import List, Dict
from loguru import logger


class TextProcessor:
    """Procesador de texto y NLP utilities"""
    
    @staticmethod
    def clean_text(text: str) -> str:
        """
        Limpiar texto eliminando caracteres no deseados
        
        Args:
            text: Texto original
        
        Returns:
            Texto limpio
        """
        # Remover múltiples espacios
        text = re.sub(r'\s+', ' ', text)
        
        # Remover URLs
        text = re.sub(r'http\S+|www\S+', '', text)
        
        # Remover emails
        text = re.sub(r'\S+@\S+', '', text)
        
        # Remover caracteres especiales excepto puntuación básica
        text = re.sub(r'[^\w\s.,!?¿¡áéíóúñÁÉÍÓÚÑ-]', '', text)
        
        return text.strip()
    
    @staticmethod
    def calculate_text_hash(text: str) -> str:
        """
        Calcular hash único del texto
        
        Args:
            text: Texto
        
        Returns:
            Hash MD5
        """
        return hashlib.md5(text.encode()).hexdigest()
    
    @staticmethod
    def extract_hashtags(text: str) -> List[str]:
        """
        Extraer hashtags del texto
        
        Args:
            text: Texto con hashtags
        
        Returns:
            Lista de hashtags
        """
        hashtags = re.findall(r'#(\w+)', text)
        return hashtags
    
    @staticmethod
    def extract_mentions(text: str) -> List[str]:
        """
        Extraer menciones (@usuario) del texto
        
        Args:
            text: Texto con menciones
        
        Returns:
            Lista de usuarios mencionados
        """
        mentions = re.findall(r'@(\w+)', text)
        return mentions
    
    @staticmethod
    def truncate_text(text: str, max_length: int = 100, suffix: str = "...") -> str:
        """
        Truncar texto a una longitud máxima
        
        Args:
            text: Texto original
            max_length: Longitud máxima
            suffix: Sufijo a agregar
        
        Returns:
            Texto truncado
        """
        if len(text) <= max_length:
            return text
        
        return text[:max_length - len(suffix)] + suffix
    
    @staticmethod
    def detect_language(text: str) -> str:
        """
        Detectar idioma del texto (simple heurística)
        
        Args:
            text: Texto a analizar
        
        Returns:
            Código de idioma (es, en, etc.)
        """
        # Palabras comunes en español
        spanish_words = ['el', 'la', 'de', 'que', 'y', 'a', 'en', 'un', 'ser', 'se', 'no', 'por']
        
        # Palabras comunes en inglés
        english_words = ['the', 'be', 'to', 'of', 'and', 'a', 'in', 'that', 'have', 'i', 'it', 'for']
        
        text_lower = text.lower()
        
        spanish_count = sum(1 for word in spanish_words if f' {word} ' in f' {text_lower} ')
        english_count = sum(1 for word in english_words if f' {word} ' in f' {text_lower} ')
        
        if spanish_count > english_count:
            return 'es'
        elif english_count > spanish_count:
            return 'en'
        else:
            return 'es'  # Default español
    
    @staticmethod
    def count_words(text: str) -> int:
        """
        Contar palabras en el texto
        
        Args:
            text: Texto
        
        Returns:
            Número de palabras
        """
        words = re.findall(r'\w+', text)
        return len(words)
    
    @staticmethod
    def count_sentences(text: str) -> int:
        """
        Contar oraciones en el texto
        
        Args:
            text: Texto
        
        Returns:
            Número de oraciones
        """
        sentences = re.split(r'[.!?]+', text)
        return len([s for s in sentences if s.strip()])
    
    @staticmethod
    def extract_emails(text: str) -> List[str]:
        """
        Extraer emails del texto
        
        Args:
            text: Texto
        
        Returns:
            Lista de emails
        """
        emails = re.findall(r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b', text)
        return emails
    
    @staticmethod
    def extract_phone_numbers(text: str) -> List[str]:
        """
        Extraer números de teléfono del texto
        
        Args:
            text: Texto
        
        Returns:
            Lista de teléfonos
        """
        # Patrones comunes de teléfonos
        patterns = [
            r'\+?\d{1,3}[-.\s]?\(?\d{1,4}\)?[-.\s]?\d{1,4}[-.\s]?\d{1,9}',
            r'\b\d{10}\b',
            r'\b\d{3}[-.\s]\d{3}[-.\s]\d{4}\b'
        ]
        
        phones = []
        for pattern in patterns:
            phones.extend(re.findall(pattern, text))
        
        return list(set(phones))  # Eliminar duplicados
    
    @staticmethod
    def get_text_stats(text: str) -> Dict:
        """
        Obtener estadísticas del texto
        
        Args:
            text: Texto a analizar
        
        Returns:
            Diccionario con estadísticas
        """
        return {
            "length": len(text),
            "words": TextProcessor.count_words(text),
            "sentences": TextProcessor.count_sentences(text),
            "paragraphs": len(text.split('\n\n')),
            "hashtags": len(TextProcessor.extract_hashtags(text)),
            "mentions": len(TextProcessor.extract_mentions(text)),
            "emails": len(TextProcessor.extract_emails(text)),
            "phones": len(TextProcessor.extract_phone_numbers(text)),
            "language": TextProcessor.detect_language(text)
        }


# Instancia global
text_processor = TextProcessor()
