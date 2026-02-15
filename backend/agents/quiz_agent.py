"""
Quiz Generator Agent.

Uses the Groq LLM to generate quiz questions from topics or uploaded
documents retrieved via ChromaDB RAG.
Supports MCQ, True/False, Short Answer, and mixed question types.
"""

import json
import logging
from typing import List, Literal, Optional

from langchain_core.messages import SystemMessage, HumanMessage

from backend.core.llm_manager import get_llm, get_groq_api_key, DEFAULT_MODEL, DEFAULT_PROVIDER
from backend.services.rag_fast import query_rag

logger = logging.getLogger(__name__)

QuestionType = Literal["mcq", "true_false", "short_answer"]
Difficulty = Literal["easy", "medium", "hard"]

_SYSTEM_PROMPT = """\
You are an expert educational quiz generator. Based on the provided topic and/or
source material, generate high-quality quiz questions.

You must output ONLY valid JSON — no markdown, no explanation.

Output format (strict JSON):
{
  "questions": [
    {
      "type": "mcq",
      "question": "Clear question text",
      "options": ["A) ...", "B) ...", "C) ...", "D) ..."],
      "correct_answer": "A) ...",
      "explanation": "1-2 sentence explanation of why this is correct",
      "difficulty": "easy|medium|hard"
    },
    {
      "type": "true_false",
      "question": "Statement that is true or false",
      "options": ["True", "False"],
      "correct_answer": "True",
      "explanation": "Why this is true/false",
      "difficulty": "easy|medium|hard"
    },
    {
      "type": "short_answer",
      "question": "Open-ended question requiring a short written answer",
      "options": null,
      "correct_answer": "Expected answer covering key points",
      "explanation": "Key concepts the answer should cover",
      "difficulty": "easy|medium|hard"
    }
  ]
}

Rules:
1. Generate EXACTLY the requested number of questions.
2. Ensure questions test genuine understanding, not just rote memorisation.
3. MCQ options should be plausible — avoid obviously wrong distractors.
4. For short answer: provide a model answer and key rubric points in explanation.
5. Scale difficulty as requested: easy = recall, medium = application, hard = analysis/synthesis.
6. Questions should be diverse — avoid repetition.
7. If source material is provided, questions MUST be grounded in it.
8. Each MCQ must have exactly 4 options (A, B, C, D).
9. Output ONLY the JSON object. No markdown fences, no commentary.
"""


def _build_user_prompt(
    topic: str,
    num_questions: int,
    question_type: str,
    difficulty: Difficulty,
    context: Optional[str] = None,
) -> str:
    """Build the user message for the LLM."""
    parts = [f"## Quiz Generation Request\n"]
    parts.append(f"**Topic:** {topic}")
    parts.append(f"**Number of questions:** {num_questions}")
    parts.append(f"**Difficulty:** {difficulty}")

    if question_type == "mixed":
        parts.append("**Question types:** Mix of MCQ, True/False, and Short Answer")
    elif question_type == "mcq":
        parts.append("**Question types:** Multiple Choice only (4 options each)")
    elif question_type == "true_false":
        parts.append("**Question types:** True/False only")
    elif question_type == "short_answer":
        parts.append("**Question types:** Short Answer only")

    if context:
        parts.append(f"\n**Source Material (use this to generate questions):**\n{context}")
    else:
        parts.append("\nNo source material provided — generate questions based on general knowledge of the topic.")

    parts.append(f"\nGenerate exactly {num_questions} questions. Output only JSON.")
    return "\n".join(parts)


async def generate_quiz(
    topic: str,
    num_questions: int = 5,
    question_type: str = "mixed",
    difficulty: Difficulty = "medium",
    use_documents: bool = True,
    doc_type: Optional[str] = None,
    model: Optional[str] = None,
    provider_type: Optional[str] = None,
    api_key: Optional[str] = None,
) -> dict:
    """
    Generate quiz questions using the LLM.

    Parameters
    ----------
    topic : str – subject/chapter to generate questions about
    num_questions : int – how many questions to generate
    question_type : str – mcq | true_false | short_answer | mixed
    difficulty : str – easy | medium | hard
    use_documents : bool – whether to retrieve context from uploaded docs
    doc_type : str – optional chroma doc_type filter
    model, provider_type, api_key – LLM overrides

    Returns
    -------
    dict with "questions" list and "context_used" flag
    """
    context = None
    sources = []

    # Try to retrieve relevant content from uploaded documents
    if use_documents:
        try:
            context_text, rag_sources, _timings = query_rag(
                question=topic,
                top_k=8,
                max_context_chars=6000,
                doc_type=doc_type,
            )
            if context_text and context_text.strip():
                context = context_text
                sources = rag_sources
                logger.info("Retrieved %d document chunks for quiz on '%s'", len(rag_sources), topic)
        except Exception as e:
            logger.warning("RAG retrieval failed for quiz gen: %s", e)

    user_msg = _build_user_prompt(topic, num_questions, question_type, difficulty, context)

    llm = get_llm(
        model=model or DEFAULT_MODEL,
        provider_type=provider_type or DEFAULT_PROVIDER,
        api_key=api_key or get_groq_api_key(),
        temperature=0.7,
    )

    logger.info("Generating %d %s questions on '%s' (difficulty=%s)", num_questions, question_type, topic, difficulty)

    response = await llm.ainvoke([
        SystemMessage(content=_SYSTEM_PROMPT),
        HumanMessage(content=user_msg),
    ])

    raw = response.content.strip()
    # Strip markdown fences
    if raw.startswith("```"):
        raw = raw.split("\n", 1)[1] if "\n" in raw else raw[3:]
    if raw.endswith("```"):
        raw = raw[:-3]
    raw = raw.strip()

    try:
        data = json.loads(raw)
    except json.JSONDecodeError:
        logger.error("LLM returned invalid JSON for quiz: %s", raw[:500])
        raise ValueError("Failed to generate quiz — LLM returned invalid output. Try again.")

    questions = data.get("questions", [])

    # Validate and clean up
    validated = []
    for i, q in enumerate(questions):
        if not isinstance(q, dict) or "question" not in q:
            continue
        validated.append({
            "id": i + 1,
            "type": q.get("type", "mcq"),
            "question": q.get("question", ""),
            "options": q.get("options") if q.get("options") else None,
            "correct_answer": q.get("correct_answer", ""),
            "explanation": q.get("explanation", ""),
            "difficulty": q.get("difficulty", difficulty),
        })

    if not validated:
        raise ValueError("No valid questions generated. Try a different topic or adjust settings.")

    return {
        "questions": validated,
        "topic": topic,
        "difficulty": difficulty,
        "question_type": question_type,
        "context_used": context is not None,
        "source_count": len(sources),
    }
