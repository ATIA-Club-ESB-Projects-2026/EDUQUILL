"""
Assessment / Auto-Grader Agent.

Uses the Groq LLM to evaluate student answers against rubrics.
MCQ / True-False → instant match grading (no LLM call needed).
Short answer / essay → LLM semantic grading with feedback.
"""

import json
import logging
from typing import List, Literal, Optional

from langchain_core.messages import SystemMessage, HumanMessage

from backend.core.llm_manager import get_llm, get_groq_api_key, DEFAULT_MODEL, DEFAULT_PROVIDER

logger = logging.getLogger(__name__)

RUBRIC_PROMPTS = {
    "accuracy": (
        "Focus on factual accuracy. Award higher scores for precisely correct "
        "information and deduct for inaccuracies or misconceptions."
    ),
    "critical_thinking": (
        "Evaluate depth of analysis, logical reasoning, ability to synthesise "
        "information, and whether the student goes beyond surface-level description."
    ),
    "technical": (
        "Assess technical correctness — proper terminology, correct methodology, "
        "accurate formulas, valid code logic (if applicable)."
    ),
    "conciseness": (
        "Evaluate clarity and conciseness. Reward well-structured, succinct answers "
        "that communicate key points without unnecessary padding."
    ),
    "comprehensive": (
        "Use a balanced approach covering accuracy, depth, structure, and clarity. "
        "Consider completeness of the response."
    ),
}

_GRADING_SYSTEM_PROMPT = """\
You are an expert academic assessor. Grade the student's answer to the question
below and provide constructive feedback.

Rubric focus: {rubric_description}

You must output ONLY valid JSON — no markdown, no commentary.

Output format:
{{
  "score": <number from 0 to 10>,
  "max_score": 10,
  "percentage": <number 0-100>,
  "grade_letter": "A|B|C|D|F",
  "feedback": "Detailed constructive feedback explaining the score",
  "strengths": ["point 1", "point 2"],
  "improvements": ["suggestion 1", "suggestion 2"],
  "key_concepts_covered": ["concept 1", "concept 2"],
  "key_concepts_missing": ["concept 1", "concept 2"]
}}

Grading scale:
 9-10: Excellent (A) — comprehensive, accurate, insightful
 7-8:  Good (B) — mostly correct with minor gaps
 5-6:  Satisfactory (C) — covers basics but lacks depth or has some errors
 3-4:  Below Average (D) — significant gaps or errors
 0-2:  Failing (F) — mostly incorrect or irrelevant

Rules:
1. Be fair but rigorous.
2. Feedback MUST be constructive — point out what is right AND what to improve.
3. Output ONLY JSON. No markdown fences, no explanations outside the JSON.
"""


def _letter_grade(score: float) -> str:
    if score >= 9:
        return "A"
    if score >= 7:
        return "B"
    if score >= 5:
        return "C"
    if score >= 3:
        return "D"
    return "F"


def grade_objective(
    student_answer: str,
    correct_answer: str,
    question_type: str = "mcq",
) -> dict:
    """
    Grade an MCQ or True/False answer instantly without LLM.
    Returns a grading dict.
    """
    is_correct = student_answer.strip().lower() == correct_answer.strip().lower()
    score = 10 if is_correct else 0
    return {
        "score": score,
        "max_score": 10,
        "percentage": score * 10,
        "grade_letter": "A" if is_correct else "F",
        "feedback": (
            "Correct! Well done."
            if is_correct
            else f"Incorrect. The correct answer is: {correct_answer}"
        ),
        "strengths": ["Correct answer selected"] if is_correct else [],
        "improvements": [] if is_correct else ["Review this topic and try again"],
        "key_concepts_covered": [] if not is_correct else ["Answered correctly"],
        "key_concepts_missing": ["Correct answer"] if not is_correct else [],
        "is_correct": is_correct,
    }


async def grade_subjective(
    question: str,
    student_answer: str,
    correct_answer: Optional[str] = None,
    rubric: str = "comprehensive",
    model: Optional[str] = None,
    provider_type: Optional[str] = None,
    api_key: Optional[str] = None,
) -> dict:
    """
    Grade a short-answer / essay answer using the LLM.

    Parameters
    ----------
    question : str – the question that was asked
    student_answer : str – the student's response
    correct_answer : str or None – model answer (optional, helps grading)
    rubric : str – one of accuracy | critical_thinking | technical | conciseness | comprehensive
    model, provider_type, api_key – LLM overrides

    Returns
    -------
    dict with score, feedback, strengths, improvements, etc.
    """
    rubric_description = RUBRIC_PROMPTS.get(rubric, RUBRIC_PROMPTS["comprehensive"])

    system = _GRADING_SYSTEM_PROMPT.format(rubric_description=rubric_description)

    parts = [
        f"**Question:** {question}",
        f"\n**Student Answer:** {student_answer}",
    ]
    if correct_answer:
        parts.append(f"\n**Model / Expected Answer:** {correct_answer}")
    user_msg = "\n".join(parts)

    llm = get_llm(
        model=model or DEFAULT_MODEL,
        provider_type=provider_type or DEFAULT_PROVIDER,
        api_key=api_key or get_groq_api_key(),
        temperature=0.3,
    )

    logger.info("Grading subjective answer (rubric=%s)", rubric)

    response = await llm.ainvoke([
        SystemMessage(content=system),
        HumanMessage(content=user_msg),
    ])

    raw = response.content.strip()
    if raw.startswith("```"):
        raw = raw.split("\n", 1)[1] if "\n" in raw else raw[3:]
    if raw.endswith("```"):
        raw = raw[:-3]
    raw = raw.strip()

    try:
        data = json.loads(raw)
    except json.JSONDecodeError:
        logger.error("LLM returned invalid JSON for grading: %s", raw[:500])
        raise ValueError("Grading failed — LLM returned invalid output. Try again.")

    # Normalise
    score = max(0, min(10, float(data.get("score", 5))))
    return {
        "score": round(score, 1),
        "max_score": 10,
        "percentage": round(score * 10),
        "grade_letter": data.get("grade_letter", _letter_grade(score)),
        "feedback": data.get("feedback", ""),
        "strengths": data.get("strengths", []),
        "improvements": data.get("improvements", []),
        "key_concepts_covered": data.get("key_concepts_covered", []),
        "key_concepts_missing": data.get("key_concepts_missing", []),
    }


async def grade_answer(
    question: str,
    student_answer: str,
    correct_answer: Optional[str] = None,
    question_type: str = "short_answer",
    rubric: str = "comprehensive",
    model: Optional[str] = None,
    provider_type: Optional[str] = None,
    api_key: Optional[str] = None,
) -> dict:
    """
    Unified grading entry-point.
    Routes MCQ/True-False to instant grading; short-answer/essay to LLM.
    """
    if question_type in ("mcq", "true_false") and correct_answer:
        return grade_objective(student_answer, correct_answer, question_type)

    return await grade_subjective(
        question=question,
        student_answer=student_answer,
        correct_answer=correct_answer,
        rubric=rubric,
        model=model,
        provider_type=provider_type,
        api_key=api_key,
    )


async def grade_quiz(
    questions: List[dict],
    answers: List[dict],
    rubric: str = "comprehensive",
    model: Optional[str] = None,
    provider_type: Optional[str] = None,
    api_key: Optional[str] = None,
) -> dict:
    """
    Grade a full quiz submission.

    Parameters
    ----------
    questions : list of question dicts (each has type, question, correct_answer, options)
    answers : list of {"question_id": int, "answer": str}
    rubric : rubric type for subjective grading

    Returns
    -------
    dict with per-question results and summary stats
    """
    answer_map = {a["question_id"]: a["answer"] for a in answers}
    results = []
    total_score = 0
    total_possible = 0

    for q in questions:
        qid = q.get("id", 0)
        student_ans = answer_map.get(qid, "")
        if not student_ans:
            results.append({
                "question_id": qid,
                "score": 0,
                "max_score": 10,
                "feedback": "No answer provided.",
                "grade_letter": "F",
            })
            total_possible += 10
            continue

        grade = await grade_answer(
            question=q.get("question", ""),
            student_answer=student_ans,
            correct_answer=q.get("correct_answer"),
            question_type=q.get("type", "short_answer"),
            rubric=rubric,
            model=model,
            provider_type=provider_type,
            api_key=api_key,
        )
        grade["question_id"] = qid
        results.append(grade)
        total_score += grade.get("score", 0)
        total_possible += grade.get("max_score", 10)

    avg = (total_score / total_possible * 10) if total_possible else 0
    return {
        "results": results,
        "total_score": round(total_score, 1),
        "total_possible": total_possible,
        "percentage": round(total_score / total_possible * 100) if total_possible else 0,
        "grade_letter": _letter_grade(avg),
        "questions_graded": len(results),
    }
