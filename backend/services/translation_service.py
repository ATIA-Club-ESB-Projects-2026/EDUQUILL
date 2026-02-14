"""
Translation Service - Using Google Translate API
"""
import logging
import hashlib
from typing import Dict, List, Optional, Any
import langdetect
from langdetect import DetectorFactory
import langid
from deep_translator import GoogleTranslator

DetectorFactory.seed = 0
logger = logging.getLogger(__name__)


class TranslationService:
    """Service for language detection and translation using Google Translate."""

    def __init__(self, cache_size: int = 1000):
        self.cache_size = cache_size
        self.translation_cache = {}
        
        # Langues supportées par Google Translate
        self.supported_languages = {
            'en': 'English', 'fr': 'French', 'ar': 'Arabic', 'es': 'Spanish',
            'de': 'German', 'it': 'Italian', 'pt': 'Portuguese', 'ru': 'Russian',
            'zh-CN': 'Chinese (Simplified)', 'ja': 'Japanese', 'ko': 'Korean',
            'nl': 'Dutch', 'tr': 'Turkish', 'pl': 'Polish', 'uk': 'Ukrainian',
            'vi': 'Vietnamese', 'th': 'Thai', 'hi': 'Hindi', 'ro': 'Romanian',
            'he': 'Hebrew', 'fa': 'Persian', 'bn': 'Bengali', 'ur': 'Urdu'
        }
        
        logger.info(f"TranslationService initialized (Google Translate) with {len(self.supported_languages)} languages")

    def _get_cache_key(self, text: str, source_lang: str, target_lang: str) -> str:
        """Generate cache key."""
        text_hash = hashlib.md5(text.encode('utf-8')).hexdigest()
        return f"{text_hash}:{source_lang}:{target_lang}"

    async def detect_language(self, text: str) -> Dict[str, Any]:
        """
        Detect language with Arabic-specific handling.
        """
        if not text or len(text.strip()) < 3:
            return {'detected_lang': 'en', 'confidence': 0.5, 'alternatives': []}

        # Détection spéciale pour l'arabe (caractères Unicode)
        arabic_chars = sum(1 for c in text if '\u0600' <= c <= '\u06FF')
        total_chars = len([c for c in text if c.isalpha()])
        
        if total_chars > 0 and (arabic_chars / total_chars) > 0.3:
            logger.info(f"🔍 Arabic detected by character analysis: {arabic_chars}/{total_chars}")
            return {
                'detected_lang': 'ar',
                'confidence': 0.99,
                'alternatives': []
            }

        # Détection pour le chinois
        chinese_chars = sum(1 for c in text if '\u4e00' <= c <= '\u9fff')
        if total_chars > 0 and (chinese_chars / total_chars) > 0.3:
            logger.info(f"🔍 Chinese detected: {chinese_chars}/{total_chars}")
            return {
                'detected_lang': 'zh-CN',
                'confidence': 0.99,
                'alternatives': []
            }

        results = []

        # Méthode 1: langdetect
        try:
            lang_detect = langdetect.detect_langs(text)
            if lang_detect:
                for item in lang_detect[:3]:
                    results.append({
                        'lang': item.lang,
                        'confidence': item.prob,
                        'method': 'langdetect'
                    })
        except Exception as e:
            logger.debug(f"langdetect failed: {e}")

        # Méthode 2: langid
        try:
            lang_id_result, confidence = langid.classify(text)
            results.append({
                'lang': lang_id_result,
                'confidence': confidence,
                'method': 'langid'
            })
        except Exception as e:
            logger.debug(f"langid failed: {e}")

        if not results:
            return {'detected_lang': 'en', 'confidence': 0.5, 'alternatives': []}

        results.sort(key=lambda x: x['confidence'], reverse=True)
        best = results[0]
        
        logger.info(f"🔍 Language: {best['lang']} (conf: {best['confidence']:.2f}, method: {best['method']})")
        
        return {
            'detected_lang': best['lang'],
            'confidence': best['confidence'],
            'alternatives': results[1:3]
        }

    async def translate_with_google(
        self,
        text: str,
        source_lang: str,
        target_lang: str
    ) -> Optional[str]:
        """
        Translate using Google Translate API (via deep-translator).
        """
        try:
            logger.info(f"🌐 Google Translate: {source_lang} → {target_lang}")
            
            # Normaliser les codes de langue pour Google
            # Google utilise 'zh-CN' pour chinois, pas 'zh'
            if source_lang == 'zh':
                source_lang = 'zh-CN'
            if target_lang == 'zh':
                target_lang = 'zh-CN'
            
            # Créer le traducteur
            translator = GoogleTranslator(source=source_lang, target=target_lang)
            
            # Traduire
            translation = translator.translate(text)
            
            if not translation:
                logger.error("Google Translate returned empty translation")
                return None
            
            logger.info(f"✅ Google translation successful: {translation[:100]}...")
            return translation
            
        except Exception as e:
            logger.error(f"❌ Google translation failed: {e}", exc_info=True)
            return None

    async def translate(
        self,
        text: str,
        source_lang: str,
        target_lang: str,
        method: str = 'google',  # Utiliser Google par défaut
        llm_manager = None
    ) -> str:
        """
        Main translation method using Google Translate.
        """
        # Si langues identiques
        if source_lang == target_lang:
            logger.debug(f"Source=Target={source_lang}, returning original")
            return text

        # Vérifier le cache
        cache_key = self._get_cache_key(text, source_lang, target_lang)
        if cache_key in self.translation_cache:
            logger.debug("✅ Cache hit")
            return self.translation_cache[cache_key]

        # Traduire avec Google
        translation = await self.translate_with_google(text, source_lang, target_lang)

        # Si échec, retourner le texte original
        if not translation:
            logger.warning("⚠️ Translation failed, returning original")
            translation = text

        # Mettre en cache
        if len(self.translation_cache) >= self.cache_size:
            self.translation_cache.pop(next(iter(self.translation_cache)))
        
        self.translation_cache[cache_key] = translation
        return translation

    def get_supported_languages(self) -> Dict[str, str]:
        """Get supported languages."""
        return self.supported_languages.copy()