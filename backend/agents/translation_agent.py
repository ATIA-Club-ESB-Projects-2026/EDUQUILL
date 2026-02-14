"""
Translation Agent.

This module implements an AI agent for multilingual support
and translation services.

TODO:
- Implement text translation
- Add language detection
- Integrate with translation services (Google Translate, DeepL, etc.)
- Support translation of chat conversations
- Implement context-aware translation
- Add support for technical/educational terminology
- Cache translations for efficiency
"""

# from backend.agents.base_agent import BaseAgent
# from backend.core.llm_manager import LLMManager

# class TranslationAgent(BaseAgent):
#     """Agent for multilingual support and translation."""
    
#     def __init__(self, llm_manager: LLMManager):
#         """
#         Initialize translation agent.
        
#         Args:
#             llm_manager: LLM manager instance (can also use LLM for translation)
#         """
#         pass

# TODO: Implement language detection
# TODO: Integrate with translation APIs (Google Translate, DeepL)
# TODO: Implement LLM-based translation as fallback
# TODO: Add support for translating conversations with context
# TODO: Implement translation caching
# TODO: Handle technical/educational terminology
# TODO: Support batch translation
# TODO: Add quality assessment for translations
"""
Translation Agent.
This agent handles multilingual support for EduQuill.
"""

import logging
from typing import Dict, List, Optional, Any, Tuple
import json

from backend.agents.base_agent import BaseAgent
from backend.services.translation_service import TranslationService
from backend.services.retrieval import rag_answer
from backend.core.memory import add_message
from backend.core.llm_manager import LLMManager

logger = logging.getLogger(__name__)


def clean_for_json(obj: Any) -> Any:
    """
    Convertit récursivement tous les types en types JSON-sérialisables.
    """
    if obj is None:
        return None
    
    # Types de base Python
    if isinstance(obj, (str, int, float, bool)):
        return obj
    
    # Dictionnaires
    if isinstance(obj, dict):
        return {str(k): clean_for_json(v) for k, v in obj.items()}
    
    # Listes et tuples
    if isinstance(obj, (list, tuple)):
        return [clean_for_json(item) for item in obj]
    
    # Types numpy (numpy.float32, numpy.int64, etc.)
    if hasattr(obj, 'item'):
        return obj.item()
    
    # Tableaux numpy
    if hasattr(obj, 'tolist'):
        return obj.tolist()
    
    # Fallback: conversion en string
    try:
        json.dumps(obj)
        return obj
    except (TypeError, ValueError):
        return str(obj)


class TranslationAgent(BaseAgent):
    """
    Agent for handling multilingual queries and responses.
    """

    def __init__(self, llm_manager: Optional[LLMManager] = None):
        super().__init__()
        self.name = "Translation Agent"
        self.description = "Handles multilingual queries and translations"
        self.translation_service = TranslationService(cache_size=1000)
        self.llm_manager = llm_manager or LLMManager()
        logger.info("TranslationAgent initialized")

    async def detect_language(self, text: str) -> Dict[str, Any]:
        """Detect the language of input text."""
        try:
            result = await self.translation_service.detect_language(text)
            return clean_for_json(result)
        except Exception as e:
            logger.error(f"Language detection error: {e}")
            return {
                'detected_lang': 'en',
                'confidence': 0.5,
                'alternatives': []
            }

    async def translate(
        self,
        text: str,
        source_lang: Optional[str],
        target_lang: str
    ) -> Dict[str, Any]:
        """Translate text from source to target language."""
        
        # Pas besoin de traduction si même langue
        if source_lang and source_lang == target_lang:
            return {
                'original_text': text,
                'translated_text': text,
                'source_lang': source_lang,
                'target_lang': target_lang,
                'confidence': 1.0
            }

        # Auto-détection si nécessaire
        if not source_lang:
            detection = await self.detect_language(text)
            source_lang = detection['detected_lang']
            logger.info(f"Auto-detected language: {source_lang}")
            
            if source_lang == target_lang:
                return {
                    'original_text': text,
                    'translated_text': text,
                    'source_lang': source_lang,
                    'target_lang': target_lang,
                    'confidence': detection['confidence']
                }

        # Traduction
        try:
            translated = await self.translation_service.translate(
                text=text,
                source_lang=source_lang,
                target_lang=target_lang,
                method='auto',
                llm_manager=self.llm_manager
            )
            
            return clean_for_json({
                'original_text': text,
                'translated_text': translated,
                'source_lang': source_lang,
                'target_lang': target_lang,
                'confidence': 0.95
            })
        except Exception as e:
            logger.error(f"Translation failed: {e}", exc_info=True)
            return {
                'original_text': text,
                'translated_text': text,
                'source_lang': source_lang,
                'target_lang': target_lang,
                'error': str(e)
            }

    async def process_multilingual_query(
        self,
        query: str,
        session_id: str = "default",
        user_lang: Optional[str] = None,
        k: int = 5,
        include_sources: bool = True,
        model: str = "llama3",
        provider_type: str = "ollama",
        api_key: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Process a query that might be in a non-English language.
        """
        try:
            logger.info(f"🚀 Starting multilingual query processing")
            logger.info(f"Query: {query[:100]}...")
            logger.info(f"User lang: {user_lang}")
            
            # ÉTAPE 1: Déterminer la langue
            if not user_lang:
                logger.info("Detecting language...")
                detection = await self.detect_language(query)
                user_lang = detection['detected_lang']
                logger.info(f"✅ Langue détectée: {user_lang}")
            else:
                logger.info(f"✅ Langue fournie: {user_lang}")

            original_query = query
            query_for_rag = query
            needs_translation = False

            # ÉTAPE 2: Traduire vers l'anglais si nécessaire
            if user_lang != 'en':
                logger.info(f"🔄 Traduction nécessaire: {user_lang} -> en")
                translation_result = await self.translate(
                    text=query,
                    source_lang=user_lang,
                    target_lang='en'
                )
                query_for_rag = translation_result['translated_text']
                needs_translation = True
                logger.info(f"✅ Requête traduite: {query_for_rag[:100]}...")
            else:
                logger.info("✅ Requête déjà en anglais")

            # ÉTAPE 3: Traitement RAG (only search course materials, not timetables)
            logger.info(f"🤖 Appel RAG avec: {query_for_rag[:100]}...")
            
            answer_en, data = await rag_answer(
                query=query_for_rag,
                k=k,
                session_id=session_id,
                model=model,
                provider_type=provider_type,
                api_key=api_key,
                doc_type="course_material",
            )
            
            logger.info(f"✅ Réponse RAG obtenue: {answer_en[:100]}...")

            # ÉTAPE 4: Traduire la réponse si nécessaire
            final_answer = answer_en
            if needs_translation:
                logger.info(f"🔄 Traduction réponse: en -> {user_lang}")
                response_translation = await self.translate(
                    text=answer_en,
                    source_lang='en',
                    target_lang=user_lang
                )
                final_answer = response_translation['translated_text']
                logger.info(f"✅ Réponse traduite: {final_answer[:100]}...")

            # ÉTAPE 5: Formater les sources avec nettoyage JSON
            logger.info("📚 Formatage des sources...")
            sources = []
            
            if include_sources and data:
                docs = data.get('docs', [])
                metadatas = data.get('metadatas', [])
                scores = data.get('scores', [])
                
                logger.info(f"Sources trouvées: {len(docs)}")
                
                for i, (text, meta, score) in enumerate(zip(docs, metadatas, scores)):
                    try:
                        # Conversion STRICTE en types Python natifs
                        source = {
                            'doc_id': str(meta.get('doc_id', '')),
                            'title': str(meta.get('title', f'Document {i+1}')),
                            'chunk_index': int(meta.get('chunk_index', -1)),
                            'text': str(text[:200] + "..." if len(text) > 200 else text),
                            'score': float(score) if score is not None else 0.0
                        }
                        sources.append(source)
                    except Exception as e:
                        logger.error(f"Erreur formatage source {i}: {e}")
                        continue
            
            logger.info(f"✅ {len(sources)} sources formatées")

            # ÉTAPE 6: Sauvegarder en mémoire
            logger.info("💾 Sauvegarde en mémoire...")
            add_message(session_id, original_query, final_answer)

            # ÉTAPE 7: Construire la réponse finale
            logger.info("📦 Construction de la réponse finale...")
            
            result = {
                'original_query': str(original_query),
                'response': str(final_answer),
                'sources': sources,
                'session_id': str(session_id),
                'user_lang': str(user_lang),
                'needs_translation': bool(needs_translation)
            }
            
            if needs_translation:
                result['translated_query'] = str(query_for_rag)
                result['original_response'] = str(answer_en)

            # ÉTAPE 8: Nettoyer pour JSON
            logger.info("🧹 Nettoyage JSON...")
            result = clean_for_json(result)

            # ÉTAPE 9: Vérifier la sérialisation
            try:
                json.dumps(result)
                logger.info("✅ Réponse JSON-sérialisable validée")
            except Exception as e:
                logger.error(f"❌ Erreur sérialisation JSON: {e}")
                logger.error(f"Problème avec: {type(result)}")
                # Fallback: réponse minimale
                result = {
                    'original_query': str(original_query),
                    'response': str(final_answer),
                    'sources': [],
                    'session_id': str(session_id),
                    'user_lang': str(user_lang),
                    'needs_translation': bool(needs_translation)
                }

            logger.info("✅✅✅ Traitement terminé avec succès")
            return result

        except Exception as e:
            logger.error(f"❌❌❌ Erreur critique dans process_multilingual_query: {e}", exc_info=True)
            return {
                'original_query': str(query),
                'response': f"Désolé, une erreur s'est produite: {str(e)}",
                'sources': [],
                'session_id': str(session_id),
                'user_lang': str(user_lang) if user_lang else 'en',
                'needs_translation': False
            }

    async def process(self, input_data: Dict) -> Dict:
        """Process input data (required by BaseAgent)."""
        return await self.run(input_data)

    async def run(self, input_data: Dict) -> Dict:
        """Main run method."""
        action = input_data.get('action', 'chat')
        
        try:
            if action == 'detect':
                text = input_data.get('text', '')
                if not text:
                    return {'error': 'No text provided'}
                return await self.detect_language(text)
                
            elif action == 'translate':
                text = input_data.get('text', '')
                source_lang = input_data.get('source_lang')
                target_lang = input_data.get('target_lang', 'en')
                
                if not text:
                    return {'error': 'No text provided'}
                if not target_lang:
                    return {'error': 'No target language'}
                    
                return await self.translate(text, source_lang, target_lang)
                
            elif action == 'chat':
                return await self.process_multilingual_query(
                    query=input_data.get('query', ''),
                    session_id=input_data.get('session_id', 'default'),
                    user_lang=input_data.get('user_lang'),
                    k=input_data.get('k', 5),
                    include_sources=input_data.get('include_sources', True),
                    model=input_data.get('model', 'llama3'),
                    provider_type=input_data.get('provider_type', 'ollama'),
                    api_key=input_data.get('api_key')
                )
            else:
                return {'error': f'Unknown action: {action}'}
                
        except Exception as e:
            logger.error(f"Run error: {e}", exc_info=True)
            return {'error': str(e)}


# Convenience function
async def multilingual_chat(
    query: str,
    session_id: str = "default",
    user_lang: Optional[str] = None,
    k: int = 5,
    model: str = "llama3",
    provider_type: str = "ollama",
    api_key: Optional[str] = None
) -> Dict[str, Any]:
    """Convenience function for multilingual chat."""
    agent = TranslationAgent()
    return await agent.process_multilingual_query(
        query=query,
        session_id=session_id,
        user_lang=user_lang,
        k=k,
        model=model,
        provider_type=provider_type,
        api_key=api_key
    )