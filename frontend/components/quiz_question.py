"""
Quiz Question Component.

Reusable component for displaying quiz questions.

TODO:
- Create question display component
- Add answer input based on question type
- Implement answer validation
"""

# import streamlit as st
# from typing import Dict, List, Optional

# def quiz_question(
#     question: Dict,
#     question_number: int,
#     show_answer: bool = False
# ) -> Optional[str]:
#     """
#     Display a quiz question and get user answer.
    
#     Args:
#         question: Question dictionary
#         question_number: Question number for display
#         show_answer: Whether to show the correct answer
        
#     Returns:
#         User's answer or None
#     """
#     st.subheader(f"Question {question_number}")
#     st.write(question['question_text'])
    
#     user_answer = None
    
#     if question['question_type'] == 'multiple_choice':
#         user_answer = st.radio(
#             "Select your answer:",
#             question['options'],
#             key=f"q_{question['question_id']}"
#         )
    
#     elif question['question_type'] == 'true_false':
#         user_answer = st.radio(
#             "Select your answer:",
#             ["True", "False"],
#             key=f"q_{question['question_id']}"
#         )
    
#     elif question['question_type'] == 'short_answer':
#         user_answer = st.text_area(
#             "Your answer:",
#             key=f"q_{question['question_id']}"
#         )
    
#     if show_answer:
#         st.info(f"Correct Answer: {question['correct_answer']}")
#         st.write(f"Explanation: {question['explanation']}")
    
#     return user_answer

# TODO: Implement question component
# TODO: Add styling
# TODO: Add validation
