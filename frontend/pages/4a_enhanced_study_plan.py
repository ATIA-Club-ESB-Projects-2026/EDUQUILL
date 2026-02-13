"""
Enhanced Study Plan Page with OR-Tools Scheduling.

Beautiful, colorful study planner with:
- Resource uploads (school schedule, exam dates, chapters)
- Interactive calendar view
- OR-Tools optimized scheduling
- Break integration
"""

import streamlit as st
import datetime
from datetime import date, timedelta, time
from typing import Dict, List, Optional
import json
import pandas as pd

# Page config must be first
st.set_page_config(
    page_title="Study Planner - EduQuill",
    page_icon="📅",
    layout="wide"
)

# Initialize session state
if "study_plan_messages" not in st.session_state:
    st.session_state.study_plan_messages = []
if "study_plan_session_id" not in st.session_state:
    st.session_state.study_plan_session_id = f"study_plan_{datetime.datetime.now().strftime('%Y%m%d%H%M%S')}"
if "collected_info" not in st.session_state:
    st.session_state.collected_info = {}
if "current_plan" not in st.session_state:
    st.session_state.current_plan = None
if "info_complete" not in st.session_state:
    st.session_state.info_complete = False
if "uploaded_resources" not in st.session_state:
    st.session_state.uploaded_resources = {
        "school_schedule": None,
        "exam_schedule": None,
        "chapters": [],
        "exams": [],
        "doc_ids": []
    }
if "current_plan_id" not in st.session_state:
    st.session_state.current_plan_id = None
if "session_statuses" not in st.session_state:
    st.session_state.session_statuses = {}  # session_id -> "completed"/"missed"

# Helper functions - defined BEFORE they are used
def create_demo_plan() -> Dict:
    """Create demo study plan."""
    today = date.today()
    sessions = []
    
    subjects = [
        ("Math", "#e74c3c", "Algebra Chapter 1"),
        ("Physics", "#3498db", "Newton's Laws"),
        ("Chemistry", "#27ae60", "Periodic Table"),
        ("Literature", "#9b59b6", "Shakespeare Analysis"),
    ]
    
    sid = 0
    for d in range(7):
        current = today + timedelta(days=d)
        
        # Morning session
        subj, color, topic = subjects[sid % len(subjects)]
        sessions.append({
            "id": f"s_{sid}",
            "date": current.isoformat(),
            "start_time": "09:00",
            "end_time": "10:00",
            "subject": subj,
            "topic": topic,
            "type": "study",
            "color": color
        })
        sid += 1
        
        # Break
        sessions.append({
            "id": f"b_{sid}",
            "date": current.isoformat(),
            "start_time": "10:00",
            "end_time": "10:15",
            "subject": "Break",
            "topic": "☕ Coffee break",
            "type": "break",
            "color": "#95a5a6"
        })
        
        # Afternoon session
        subj, color, topic = subjects[sid % len(subjects)]
        sessions.append({
            "id": f"s_{sid}",
            "date": current.isoformat(),
            "start_time": "10:15",
            "end_time": "11:15",
            "subject": subj,
            "topic": topic,
            "type": "study",
            "color": color
        })
        sid += 1
        
        # Long break
        sessions.append({
            "id": f"lb_{sid}",
            "date": current.isoformat(),
            "start_time": "11:15",
            "end_time": "11:45",
            "subject": "Break",
            "topic": "🍽️ Lunch break",
            "type": "long_break",
            "color": "#bdc3c7"
        })
    
    return {
        "id": "demo",
        "title": "Demo Study Plan",
        "sessions": sessions,
        "overall_progress": 0
    }

# Beautiful CSS styling
st.markdown("""
<style>
    /* Schedule item styling */
    .schedule-item {
        padding: 12px 16px;
        border-radius: 10px;
        margin: 8px 0;
        border-left: 5px solid;
        background: #f8f9fa;
        transition: transform 0.2s, box-shadow 0.2s;
    }
    
    .schedule-item:hover {
        transform: translateX(5px);
        box-shadow: 0 4px 12px rgba(0,0,0,0.15);
    }
    
    /* Time badge */
    .time-badge {
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        color: white;
        padding: 4px 12px;
        border-radius: 20px;
        font-size: 0.85em;
        font-weight: 600;
        display: inline-block;
    }
    
    /* Day header */
    .day-header {
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        color: white;
        padding: 15px 20px;
        border-radius: 12px;
        margin: 20px 0 10px 0;
        font-weight: 600;
        font-size: 1.1em;
        box-shadow: 0 4px 15px rgba(102, 126, 234, 0.4);
    }
    
    /* Chat bubbles */
    .chat-user {
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        color: white;
        padding: 15px 20px;
        border-radius: 20px 20px 5px 20px;
        margin: 10px 0;
        max-width: 80%;
        margin-left: auto;
        box-shadow: 0 2px 10px rgba(102, 126, 234, 0.3);
    }
    
    .chat-assistant {
        background: white;
        color: #2c3e50;
        padding: 15px 20px;
        border-radius: 20px 20px 20px 5px;
        margin: 10px 0;
        max-width: 80%;
        box-shadow: 0 2px 10px rgba(0,0,0,0.1);
        border: 1px solid #e9ecef;
    }
    
    /* Stat cards */
    .stat-card {
        background: white;
        border-radius: 15px;
        padding: 20px;
        text-align: center;
        box-shadow: 0 4px 15px rgba(0,0,0,0.1);
        border: 1px solid #e9ecef;
    }
    
    .stat-number {
        font-size: 2.5em;
        font-weight: 700;
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        background-clip: text;
    }
    
    /* Progress bar */
    .progress-container {
        background: #e9ecef;
        border-radius: 10px;
        height: 10px;
        overflow: hidden;
    }
    
    .progress-fill {
        background: linear-gradient(90deg, #667eea 0%, #764ba2 100%);
        height: 100%;
        border-radius: 10px;
        transition: width 0.5s ease;
    }
    
    /* Subject colors */
    .subject-math { border-left-color: #e74c3c !important; }
    .subject-physics { border-left-color: #3498db !important; }
    .subject-chemistry { border-left-color: #27ae60 !important; }
    .subject-literature { border-left-color: #9b59b6 !important; }
    .subject-history { border-left-color: #f39c12 !important; }
    .subject-break { border-left-color: #95a5a6 !important; background: #f1f3f4 !important; }
    .subject-review { border-left-color: #e74c3c !important; background: #fff5f5 !important; }
    
    /* Info card */
    .info-card {
        background: #f8f9fa;
        border-radius: 10px;
        padding: 15px;
        margin: 10px 0;
        border-left: 4px solid #667eea;
    }
</style>
""", unsafe_allow_html=True)

# Page header
st.markdown("""
<div style="text-align: center; padding: 10px 0 30px 0;">
    <h1 style="font-size: 2.5em; margin-bottom: 10px; background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); -webkit-background-clip: text; -webkit-text-fill-color: transparent;">📅 Smart Study Planner</h1>
    <p style="color: #666; font-size: 1.1em;">Create a personalized, optimized study schedule with AI & OR-Tools</p>
</div>
""", unsafe_allow_html=True)

# Sidebar
with st.sidebar:
    st.markdown("### ⚙️ AI Settings")
    
    provider = st.selectbox("Provider", ["groq", "ollama"], index=0)
    
    if provider == "groq":
        model = st.selectbox(
            "Model",
            ["llama-3.1-8b-instant", "llama-3.1-70b-versatile", "mixtral-8x7b-32768"],
            index=0
        )
        api_key = st.text_input("API Key (optional)", type="password", help="Leave empty if configured in .env")
    else:
        model = st.selectbox("Model", ["llama3", "mistral"], index=0)
        api_key = None
    
    st.divider()
    
    # Resource section
    st.markdown("### 📚 Study Setup")
    
    # ...existing code...
    
    # Auto-extract chapters from uploaded course document
    with st.expander("📖 Upload Course Document (auto-extract chapters)", expanded=False):
        st.caption("Upload a full course document and AI will extract all chapters automatically")
        
        course_docs = st.file_uploader(
            "📄 Upload course files (multi-chapters)",
            type=["pdf", "txt", "png", "jpg", "jpeg"],
            key="course_doc_uploader",
            help="Upload one or more PDF, text, or image files. OCR will be used if needed.",
            accept_multiple_files=True
        )

        if course_docs and st.button("🤖 Extract Chapters with AI", use_container_width=True, key="extract_chapters_btn"):
            with st.spinner("🤖 Uploading and extracting chapters from all documents..."):
                import requests
                for idx, course_doc in enumerate(course_docs):
                    try:
                        ext = course_doc.name.rsplit('.', 1)[-1].lower()
                        mime_map = {'pdf': 'application/pdf', 'txt': 'text/plain', 'png': 'image/png', 'jpg': 'image/jpeg', 'jpeg': 'image/jpeg'}
                        mime_type = mime_map.get(ext, 'application/octet-stream')
                        files = {"file": (course_doc.name, course_doc, mime_type)}
                        upload_resp = requests.post(
                            "http://localhost:8000/api/v1/documents/upload",
                            files=files,
                            timeout=120
                        )
                        if upload_resp.status_code == 200:
                            upload_result = upload_resp.json()
                            doc_id = upload_result.get('doc_id', '')
                            upload_ocr = upload_result.get('ocr_used', False)
                            upload_text = upload_result.get('extracted_text', '')
                            if upload_text:
                                ocr_label = " (OCR utilisé)" if upload_ocr else ""
                                st.info(f"📝 **Texte extrait du document {course_doc.name}{ocr_label} — Vérifiez le contenu :**")
                                st.text_area(
                                    f"Texte brut extrait - {course_doc.name}",
                                    value=upload_text[:2000] + ("..." if len(upload_text) > 2000 else ""),
                                    height=200,
                                    key=f"course_raw_text_{idx}",
                                    disabled=True
                                )
                            if doc_id:
                                if doc_id not in st.session_state.uploaded_resources.get("doc_ids", []):
                                    st.session_state.uploaded_resources.setdefault("doc_ids", []).append(doc_id)
                                st.info(f"📖 Extraction des chapitres pour {course_doc.name}...")
                                extract_resp = requests.post(
                                    "http://localhost:8000/api/v1/study-plan/extract-chapters",
                                    json={
                                        "doc_id": doc_id,
                                        "model": model,
                                        "provider_type": provider,
                                        "api_key": api_key or None
                                    },
                                    timeout=120
                                )
                                if extract_resp.status_code == 200:
                                    extract_result = extract_resp.json()
                                    if extract_result.get("success"):
                                        chapters = extract_result.get("chapters", [])
                                        for ch in chapters:
                                            # Temps en minutes (du LLM) → converti en heures
                                            est_minutes = ch.get("estimated_minutes", 30)
                                            estimated_hours = ch.get("hours", round(est_minutes / 60, 2))
                                            key_concepts = ch.get("key_concepts", [])
                                            summary_text = ch.get("summary", "")
                                            parent_chapter = ch.get("parent_chapter", course_doc.name)

                                            # Objectifs structurés
                                            objectives = [f"Comprendre : {concept}" for concept in key_concepts] if key_concepts else []
                                            if summary_text:
                                                objectives.append("Étudier et maîtriser cette partie")

                                            ch_obj = {
                                                "name": ch.get("name", "Unknown"),
                                                "type": "section",
                                                "parent_chapter": parent_chapter,
                                                "subject": ch.get("subject", "General"),
                                                "hours": estimated_hours,
                                                "estimated_minutes": est_minutes,
                                                "difficulty": ch.get("difficulty", 3),
                                                "key_concepts": key_concepts,
                                                "summary": summary_text,
                                                "doc_id": doc_id,
                                                "doc_name": course_doc.name,
                                                "objectives": objectives
                                            }
                                            st.session_state.uploaded_resources["chapters"].append(ch_obj)

                                        # Résumé d'extraction
                                        parent = chapters[0].get("parent_chapter", course_doc.name) if chapters else course_doc.name
                                        total_min = sum(c.get("estimated_minutes", 30) for c in chapters)
                                        st.success(f"✅ Chapitre **{parent}** — {len(chapters)} parties extraites — Temps total : {total_min} min ({course_doc.name})")

                                        for ch in chapters:
                                            diff_stars = "⭐" * ch.get("difficulty", 3)
                                            mins = ch.get("estimated_minutes", 30)
                                            time_display = f"{mins} min" if mins < 60 else f"{mins // 60}h{mins % 60:02d}"
                                            st.markdown(f"- 📄 **{ch.get('name')}** — {time_display} — {diff_stars}")
                                            if ch.get('summary'):
                                                st.caption(f"  _{ch['summary']}_")
                                    else:
                                        st.warning(f"AI couldn't extract chapters for {course_doc.name}.")
                                else:
                                    st.warning(f"Chapter extraction failed for {course_doc.name}.")
                        else:
                            st.error(f"Upload failed for {course_doc.name}: {upload_resp.text}")
                    except Exception as e:
                        st.warning(f"Error with {course_doc.name}: {e}")
                st.rerun()
    
    # Availability setup
    with st.expander("⏰ Your Schedule", expanded=False):
        st.caption("When are you NOT available to study?")

        # Toggle between manual setup and file upload
        schedule_mode = st.radio(
            "How to set your schedule:",
            ["📝 Manual Setup", "📄 Upload Schedule File"],
            key="schedule_mode",
            horizontal=True
        )

        if schedule_mode == "📝 Manual Setup":
            # Manual configuration (existing)
            school_start = st.time_input("School starts at", value=time(8, 0), key="school_start")
            school_end = st.time_input("School ends at", value=time(16, 0), key="school_end")

            st.markdown("**Available time slots:**")
            available_times = []
            st.caption("Example: Before school, Evenings, Weekends")

            cols = st.columns(3)
            with cols[0]:
                morning = st.checkbox("🌅 Morning (before school)", value=True)
                if morning:
                    available_times.append("morning")
            with cols[1]:
                evening = st.checkbox("🌙 Evening (after school)", value=True)
                if evening:
                    available_times.append("evening")
            with cols[2]:
                weekend = st.checkbox("🎉 Weekends", value=True)
                if weekend:
                    available_times.append("weekend")

            if st.button("💾 Save Manual Schedule", use_container_width=True):
                st.session_state.uploaded_resources["school_schedule"] = {
                    "school_start": school_start.strftime("%H:%M"),
                    "school_end": school_end.strftime("%H:%M"),
                    "available_times": available_times,
                    "method": "manual"
                }
                st.success("✅ Manual schedule saved!")

        else:  # Upload Schedule File
            st.caption("Upload your school schedule (PDF, image, or text file) and AI will extract your availability")

            schedule_file = st.file_uploader(
                "Choose schedule file",
                type=["pdf", "png", "jpg", "jpeg", "txt"],
                key="schedule_uploader",
                help="Upload a PDF, image (PNG/JPG), or text file of your school timetable"
            )

            if schedule_file:
                st.info(f"📄 {schedule_file.name} ({schedule_file.size / 1024:.1f} KB)")

                if st.button("🤖 Process Schedule with AI", use_container_width=True):
                    with st.spinner("🤖 AI analyzing your schedule..."):
                        try:
                            import requests

                            # Detect MIME type
                            ext = schedule_file.name.rsplit('.', 1)[-1].lower()
                            mime_map = {'pdf': 'application/pdf', 'txt': 'text/plain', 'png': 'image/png', 'jpg': 'image/jpeg', 'jpeg': 'image/jpeg'}
                            mime_type = mime_map.get(ext, 'application/octet-stream')

                            # Upload file to backend
                            files = {"file": (schedule_file.name, schedule_file, mime_type)}
                            response = requests.post(
                                "http://localhost:8000/api/v1/documents/upload",
                                files=files,
                                timeout=120
                            )

                            if response.status_code == 200:
                                result = response.json()
                                doc_id = result.get('doc_id', '')
                                upload_text = result.get('extracted_text', '')
                                ocr_used = result.get('ocr_used', False)

                                # Show extracted text for verification
                                if upload_text:
                                    ocr_label = " (OCR utilisé)" if ocr_used else ""
                                    st.info(f"📝 **Texte extrait de l'emploi du temps{ocr_label} — Vérifiez le contenu :**")
                                    st.text_area(
                                        "Contenu extrait de l'emploi du temps",
                                        value=upload_text[:2000] + ("..." if len(upload_text) > 2000 else ""),
                                        height=200,
                                        key="schedule_extracted_text",
                                        disabled=True
                                    )

                                if doc_id:
                                    # Now extract schedule info using AI
                                    st.info("📅 Extracting schedule information...")
                                    try:
                                        extract_resp = requests.post(
                                            "http://localhost:8000/api/v1/study-plan/extract-schedule",
                                            json={
                                                "doc_id": doc_id,
                                                "text_content": upload_text,
                                                "model": model,
                                                "provider_type": provider,
                                                "api_key": api_key or None
                                            },
                                            timeout=120
                                        )

                                        if extract_resp.status_code == 200:
                                            schedule_result = extract_resp.json()
                                            if schedule_result.get("success"):
                                                extracted_schedule = schedule_result.get("schedule", {})
                                                st.session_state.uploaded_resources["school_schedule"] = {
                                                    **extracted_schedule,
                                                    "method": "ai_extracted",
                                                    "doc_id": doc_id
                                                }
                                                st.success("✅ AI extracted your schedule!")
                                                
                                                # Show extracted schedule details
                                                st.markdown("**📅 Schedule extrait :**")
                                                st.markdown(f"- 🏫 École: {extracted_schedule.get('school_start', '?')} → {extracted_schedule.get('school_end', '?')}")
                                                st.markdown(f"- ⏰ Disponible: {', '.join(extracted_schedule.get('available_times', []))}")
                                                if extracted_schedule.get('blocked_slots'):
                                                    st.markdown(f"- 🚫 Créneaux bloqués: {len(extracted_schedule['blocked_slots'])}")
                                                    for slot in extracted_schedule['blocked_slots']:
                                                        day = slot.get('day', '?').capitalize()
                                                        sh = slot.get('start_hour', 0)
                                                        sm = slot.get('start_minute', 0)
                                                        eh = slot.get('end_hour', 0)
                                                        em = slot.get('end_minute', 0)
                                                        subj = slot.get('subject', '')
                                                        st.markdown(f"  - {day}: {sh:02d}:{sm:02d} → {eh:02d}:{em:02d} — {subj}")
                                            else:
                                                st.warning("AI couldn't extract schedule. Try manual setup instead.")
                                        else:
                                            st.warning("Schedule extraction failed. Try manual setup.")

                                    except Exception as e:
                                        st.warning("AI extraction timed out. Try manual setup instead.")
                                else:
                                    st.error("File upload failed")
                            else:
                                st.error(f"Upload failed: {response.text}")

                        except Exception as e:
                            st.warning(f"Error: {e}. Try manual setup instead.")
    
    # Exams
    with st.expander("📝 Add Exams", expanded=False):
        exam_subject = st.text_input("Subject", key="new_exam_subject")
        exam_date = st.date_input("Exam Date", key="new_exam_date", value=date.today() + timedelta(days=14))
        
        # Build list of available chapters from uploaded resources for multiselect
        available_chapters = st.session_state.uploaded_resources.get("chapters", [])
        
        # Group sections by parent chapter
        from collections import OrderedDict
        parent_chapters = OrderedDict()
        for ch in available_chapters:
            parent = ch.get("parent_chapter") or ch.get("doc_name") or "Autres"
            if parent not in parent_chapters:
                parent_chapters[parent] = []
            parent_chapters[parent].append(ch)
        
        if parent_chapters:
            # Selection mode: chapters or individual sections
            select_mode = st.radio(
                "Sélectionner par :",
                ["📖 Chapitres entiers", "📄 Sections individuelles"],
                key="exam_select_mode",
                horizontal=True
            )
            
            if select_mode == "📖 Chapitres entiers":
                chapter_names = list(parent_chapters.keys())
                exam_chapters_selected_parents = st.multiselect(
                    "📚 Chapitres liés à cet examen",
                    options=chapter_names,
                    key="new_exam_chapters_parent",
                    help="Sélectionnez les chapitres entiers — toutes leurs sections seront incluses"
                )
                # Resolve to all section names within selected parent chapters
                linked_chapter_names = []
                for parent_name in exam_chapters_selected_parents:
                    for sec in parent_chapters[parent_name]:
                        linked_chapter_names.append(sec.get("name", "?"))
                
                # Show what will be included
                if exam_chapters_selected_parents:
                    total_sections = len(linked_chapter_names)
                    st.caption(f"✅ {len(exam_chapters_selected_parents)} chapitre(s) → {total_sections} section(s) incluses")
            else:
                # Individual section selection (previous behavior)
                chapter_options = []
                chapter_labels = {}
                for ch in available_chapters:
                    parent = ch.get("parent_chapter") or ch.get("doc_name") or ""
                    section_name = ch.get("name", "?")
                    if parent:
                        label = f"{parent} → {section_name}"
                    else:
                        label = section_name
                    chapter_options.append(label)
                    chapter_labels[label] = {
                        "name": section_name,
                        "parent_chapter": parent
                    }
                
                exam_chapters_selected_sections = st.multiselect(
                    "📚 Sections liées à cet examen",
                    options=chapter_options,
                    key="new_exam_chapters_multi",
                    help="Sélectionnez les sections individuelles à réviser pour cet examen"
                )
                linked_chapter_names = []
                for label in exam_chapters_selected_sections:
                    if label in chapter_labels:
                        linked_chapter_names.append(chapter_labels[label]["name"])
                    else:
                        linked_chapter_names.append(label)
        else:
            st.caption("⚠️ Ajoutez d'abord des documents pour lier les chapitres aux examens")
            exam_chapters_manual = st.text_input("Ou saisir manuellement (séparés par des virgules)", key="new_exam_chapters_manual")
            linked_chapter_names = [c.strip() for c in exam_chapters_manual.split(",")] if exam_chapters_manual else []
        
        if st.button("➕ Add Exam", use_container_width=True):
            if exam_subject:
                if "exams" not in st.session_state.uploaded_resources:
                    st.session_state.uploaded_resources["exams"] = []
                
                st.session_state.uploaded_resources["exams"].append({
                    "subject": exam_subject,
                    "date": exam_date.isoformat(),
                    "chapters": linked_chapter_names
                })
                st.success(f"✅ Examen {exam_subject} ajouté avec {len(linked_chapter_names)} section(s) liée(s) !")
                st.rerun()
            else:
                st.warning("Please enter a subject name")
    
    # Show added resources summary with details
    st.markdown("### 📋 Added Resources")
    
    # Topics list — grouped by parent chapter
    topics = st.session_state.uploaded_resources.get("chapters", [])
    if topics:
        # Regrouper les sections par chapitre parent
        from collections import OrderedDict
        chapters_grouped = OrderedDict()
        for i, topic in enumerate(topics):
            parent = topic.get("parent_chapter") or topic.get("doc_name") or "Autres"
            if parent not in chapters_grouped:
                chapters_grouped[parent] = []
            chapters_grouped[parent].append((i, topic))
        
        st.markdown(f"**📚 {len(chapters_grouped)} Chapitre(s) — {len(topics)} parties**")
        
        for chapter_name, sections in chapters_grouped.items():
            total_min = sum(s.get("estimated_minutes", 30) for _, s in sections)
            time_display = f"{total_min} min" if total_min < 60 else f"{total_min // 60}h{total_min % 60:02d}"
            
            with st.expander(f"📖 {chapter_name} ({len(sections)} parties — {time_display})", expanded=False):
                for i, section in sections:
                    col1, col2 = st.columns([5, 1])
                    with col1:
                        mins = section.get("estimated_minutes", 30)
                        t_disp = f"{mins} min" if mins < 60 else f"{mins // 60}h{mins % 60:02d}"
                        diff_stars = "⭐" * section.get("difficulty", 3)
                        st.caption(f"📄 {section['name']} — {t_disp} — {diff_stars}")
                    with col2:
                        if st.button("🗑️", key=f"del_topic_{i}", help="Supprimer"):
                            st.session_state.uploaded_resources["chapters"].pop(i)
                            st.rerun()
    else:
        st.caption("Aucun chapitre ajouté")
    
    # Exams list with linked chapters
    exams = st.session_state.uploaded_resources.get("exams", [])
    if exams:
        st.markdown(f"**📝 Examens ({len(exams)})**")
        for i, exam in enumerate(exams):
            with st.expander(f"📝 {exam['subject']} — {exam['date']}", expanded=False):
                col1, col2 = st.columns([5, 1])
                with col1:
                    linked = exam.get("chapters", [])
                    if linked:
                        st.markdown(f"**Chapitres liés ({len(linked)}) :**")
                        for ch_name in linked:
                            st.caption(f"  📖 {ch_name}")
                    else:
                        st.caption("⚠️ Aucun chapitre lié")
                with col2:
                    if st.button("🗑️", key=f"del_exam_{i}", help="Supprimer"):
                        st.session_state.uploaded_resources["exams"].pop(i)
                        st.rerun()
    else:
        st.caption("Aucun examen ajouté")
    
    # Clear all button
    if topics or exams:
        if st.button("🗑️ Clear All Resources", type="secondary", use_container_width=True):
            st.session_state.uploaded_resources = {
                "school_schedule": None,
                "exam_schedule": None,
                "chapters": [],
                "exams": [],
                "doc_ids": []
            }
            st.rerun()
    
    st.divider()
    
    # Plan management
    if st.session_state.current_plan:
        st.markdown("### 📊 Current Plan")
        progress = st.session_state.current_plan.get('overall_progress', 0)
        st.progress(progress / 100)
        st.caption(f"{progress:.0f}% complete")
        
        if st.button("🗑️ Clear Plan", use_container_width=True):
            st.session_state.current_plan = None
            st.session_state.current_plan_id = None
            st.session_state.session_statuses = {}
            st.session_state.study_plan_messages = []
            st.session_state.collected_info = {}
            st.session_state.info_complete = False
            st.rerun()

# Main content
tab1, tab2, tab3 = st.tabs(["💬 Create Plan", "📅 Schedule", "📊 Analytics"])

with tab1:
    col1, col2 = st.columns([2, 1])
    
    with col1:
        st.markdown("### 💬 Chat with Planner")
        
        # Quick action: use resources if available
        resources = st.session_state.uploaded_resources
        has_resources = resources.get("chapters") or resources.get("exams")
        
        if has_resources and not st.session_state.collected_info.get("curriculum_topics"):
            with st.expander("🚀 Quick Start - Use Your Resources", expanded=True):
                st.info("You have resources added! Click below to use them automatically.")
                
                if st.button("📚 Apply Resources to Plan", type="primary", use_container_width=True):
                    # Copy resources to collected_info
                    if resources.get("chapters"):
                        topics = [ch["name"] for ch in resources["chapters"]]
                        st.session_state.collected_info["curriculum_topics"] = topics
                    
                    if resources.get("exams"):
                        st.session_state.collected_info["exams"] = resources["exams"]
                        if resources["exams"]:
                            st.session_state.collected_info["target_date"] = resources["exams"][0].get("date")
                    
                    # Add a system message
                    topics_str = ", ".join(st.session_state.collected_info.get("curriculum_topics", []))
                    st.session_state.study_plan_messages.append({
                        "role": "assistant",
                        "content": f"📚 Great! I've loaded your resources:\n\n**Topics:** {topics_str}\n\nNow tell me:\n- ⏰ When can you study? (e.g., 'everyday from 8 to 11 PM')\n- 📅 When is your exam? (if not already set)"
                    })
                    st.rerun()
        
        # Welcome message
        if not st.session_state.study_plan_messages:
            st.markdown("""
            <div class="chat-assistant">
                <strong>👋 Hi! I'm your Study Plan Assistant.</strong><br><br>
                Tell me about:
                <ul>
                    <li>📚 What subjects/chapters you need to study</li>
                    <li>📅 When your exams or deadlines are</li>
                    <li>⏰ Your available study times</li>
                </ul>
                <em>Pro tip: Add resources in the sidebar for quick setup!</em>
            </div>
            """, unsafe_allow_html=True)
        
        # Chat history
        for msg in st.session_state.study_plan_messages:
            css_class = "chat-user" if msg["role"] == "user" else "chat-assistant"
            st.markdown(f'<div class="{css_class}">{msg["content"]}</div>', unsafe_allow_html=True)
        
        # Generate button
        if st.session_state.info_complete and not st.session_state.current_plan:
            st.success("✅ Ready to generate your study plan!")
            if st.button("🚀 Generate Optimized Schedule", type="primary", use_container_width=True):
                with st.spinner("🔮 Creating optimized schedule with OR-Tools..."):
                    try:
                        import requests
                        
                        # Prepare request with resources
                        request_data = {
                            "user_id": "default",
                            "session_id": st.session_state.study_plan_session_id,
                            "model": model,
                            "provider_type": provider,
                            "api_key": api_key or None,
                            "include_breaks": True,
                            "include_review_sessions": True,
                            "topics": st.session_state.uploaded_resources.get("chapters", []),
                            "exams": st.session_state.uploaded_resources.get("exams", []),
                            "school_schedule": st.session_state.uploaded_resources.get("school_schedule"),
                            "doc_ids": st.session_state.uploaded_resources.get("doc_ids", [])
                        }
                        
                        response = requests.post(
                            "http://localhost:8000/api/v1/study-plan/generate",
                            json=request_data,
                            timeout=60
                        )
                        
                        if response.status_code == 200:
                            result = response.json()
                            if result.get("success"):
                                st.session_state.current_plan = result.get("plan")
                                st.session_state.current_plan_id = result.get("plan_id")
                                st.session_state.session_statuses = {}
                                st.balloons()
                                st.rerun()
                            else:
                                st.error(result.get("message", "Failed"))
                        else:
                            # Fall back to demo
                            st.session_state.current_plan = create_demo_plan()
                            st.success("Created demo plan (backend unavailable)")
                            st.rerun()
                    except Exception as e:
                        st.session_state.current_plan = create_demo_plan()
                        st.success("Created demo plan!")
                        st.rerun()
        
        # Chat input
        if prompt := st.chat_input("Tell me about your study needs..."):
            st.session_state.study_plan_messages.append({"role": "user", "content": prompt})
            
            with st.spinner("Thinking..."):
                try:
                    import requests
                    
                    # Include uploaded resources in the request
                    resources = st.session_state.uploaded_resources
                    
                    response = requests.post(
                        "http://localhost:8000/api/v1/study-plan/chat",
                        json={
                            "session_id": st.session_state.study_plan_session_id,
                            "user_id": "default",
                            "message": prompt,
                            "model": model,
                            "provider_type": provider,
                            "api_key": api_key or None,
                            "uploaded_resources": {
                                "chapters": resources.get("chapters", []),
                                "exams": resources.get("exams", []),
                                "school_schedule": resources.get("school_schedule"),
                                "doc_ids": resources.get("doc_ids", [])
                            }
                        },
                        timeout=30
                    )
                    
                    if response.status_code == 200:
                        result = response.json()
                        st.session_state.study_plan_messages.append({
                            "role": "assistant",
                            "content": result.get("response", "Processing...")
                        })
                        st.session_state.collected_info = result.get("collected_info", {})
                        st.session_state.info_complete = result.get("info_complete", False)
                    else:
                        st.session_state.study_plan_messages.append({
                            "role": "assistant",
                            "content": f"Sorry, there was an error: {response.text}"
                        })
                except Exception as e:
                    st.session_state.study_plan_messages.append({
                        "role": "assistant",
                        "content": f"⚠️ Backend not available: {str(e)}"
                    })
            
            st.rerun()
    
    with col2:
        st.markdown("### ⚡ Quick Add")
        
        if st.session_state.uploaded_resources.get("chapters"):
            if st.button("📚 Use uploaded topics", use_container_width=True):
                st.session_state.collected_info["curriculum_topics"] = [
                    ch["name"] for ch in st.session_state.uploaded_resources["chapters"]
                ]
                st.rerun()
        
        if st.session_state.uploaded_resources.get("exams"):
            if st.button("📝 Use exam dates", use_container_width=True):
                exams = st.session_state.uploaded_resources["exams"]
                st.session_state.collected_info["target_date"] = exams[0]["date"]
                st.session_state.collected_info["exams"] = exams
                st.rerun()

with tab2:
    st.markdown("### 📅 Your Study Schedule")
    
    if st.session_state.current_plan:
        sessions = st.session_state.current_plan.get("sessions", [])
        
        if sessions:
            # Group by date
            by_date = {}
            for s in sessions:
                d = s.get("date", s.get("scheduled_date", "Unknown"))
                if d not in by_date:
                    by_date[d] = []
                by_date[d].append(s)
            
            if "selected_date" not in st.session_state:
                st.session_state.selected_date = sorted(by_date.keys())[0] if by_date else None
            
            # Calendar view - day selector
            st.markdown("**📆 Select a day:**")
            date_cols = st.columns(min(7, len(by_date)))
            for idx, date_str in enumerate(sorted(by_date.keys())):
                try:
                    date_obj = datetime.datetime.strptime(date_str, "%Y-%m-%d").date()
                    day_name = date_obj.strftime("%a")
                    day_num = date_obj.strftime("%d")
                except:
                    day_name = "?"
                    day_num = date_str
                
                with date_cols[idx % 7]:
                    btn_label = f"{day_name}\\n{day_num}"
                    is_selected = date_str == st.session_state.selected_date
                    btn_type = "primary" if is_selected else "secondary"
                    
                    if st.button(btn_label, key=f"day_{date_str}", use_container_width=True, type=btn_type):
                        st.session_state.selected_date = date_str
                        st.rerun()
            
            st.divider()
            
            # Show selected day's sessions
            if st.session_state.selected_date and st.session_state.selected_date in by_date:
                day_sessions = by_date[st.session_state.selected_date]
                selected_date_obj = datetime.datetime.strptime(st.session_state.selected_date, "%Y-%m-%d").date()
                st.markdown(f"**📅 {selected_date_obj.strftime('%A, %B %d, %Y')}**")
                
                st.markdown(f"**😊 {len([s for s in day_sessions if 'break' not in s.get('type', s.get('session_type', '')).lower()])} study sessions**")
                
                for s in sorted(day_sessions, key=lambda x: x.get("start_time", "")):
                    stype = s.get("type", s.get("session_type", "study")).lower()
                    subject = s.get("subject", "Study")
                    topic = s.get("topic", s.get("topic_name", ""))
                    start = s.get("start_time", "")
                    end = s.get("end_time", "")
                    sid = s.get("session_id", s.get("id", ""))
                    objectives = s.get("objectives", [])
                    status = st.session_state.session_statuses.get(sid, s.get("status", "scheduled"))
                    is_makeup = s.get("is_makeup_session", False)
                    
                    # Display session as a container
                    if "break" in stype:
                        st.info(f"☕ **Break** · {start} - {end}")
                    else:
                        # Create session card
                        with st.container(border=True):
                            col1, col2, col3 = st.columns([2, 1, 1])
                            
                            with col1:
                                makeup_badge = " 🔄 [MAKEUP]" if is_makeup else ""
                                st.markdown(f"**{start} - {end}** {subject}{makeup_badge}")
                                if topic:
                                    st.caption(topic)
                                
                                # Show objectives
                                if objectives:
                                    with st.expander("📋 Learning objectives", expanded=False):
                                        for obj in objectives[:5]:
                                            st.write(f"• {obj}")
                            
                            with col2:
                                # Status display
                                if status == "completed":
                                    st.success("✅ Done")
                                elif status == "missed":
                                    st.error("❌ Missed")
                                else:
                                    st.write("⏳ Pending")
                            
                            with col3:
                                # Action buttons (only for scheduled study sessions)
                                if "break" not in stype and status == "scheduled":
                                    if st.button("✅", key=f"done_{sid}", help="Mark as done"):
                                        st.session_state.session_statuses[sid] = "completed"
                                        if st.session_state.current_plan_id:
                                            try:
                                                import requests
                                                requests.post(
                                                    "http://localhost:8000/api/v1/study-plan/mark-session",
                                                    json={"plan_id": st.session_state.current_plan_id, "session_id": sid, "status": "completed"},
                                                    timeout=10
                                                )
                                            except:
                                                pass
                                        st.rerun()
                                    
                                    if st.button("❌", key=f"miss_{sid}", help="Mark as missed"):
                                        st.session_state.session_statuses[sid] = "missed"
                                        if st.session_state.current_plan_id:
                                            try:
                                                import requests
                                                with st.spinner("🔄 Réorganisation de l'emploi du temps..."):
                                                    resp = requests.post(
                                                        "http://localhost:8000/api/v1/study-plan/mark-session",
                                                        json={"plan_id": st.session_state.current_plan_id, "session_id": sid, "status": "missed"},
                                                        timeout=30
                                                    )
                                                    if resp.status_code == 200:
                                                        result = resp.json()
                                                        if result.get("rescheduled"):
                                                            # Replace entire plan with rebuilt schedule
                                                            if result.get("plan") and result["plan"].get("sessions"):
                                                                st.session_state.current_plan["sessions"] = result["plan"]["sessions"]
                                                                if result["plan"].get("discipline_metrics"):
                                                                    st.session_state.current_plan["discipline_metrics"] = result["plan"]["discipline_metrics"]
                                                                # Reset session statuses for new sessions
                                                                st.session_state.session_statuses = {}
                                                                for s2 in result["plan"]["sessions"]:
                                                                    s2_status = s2.get("status", "scheduled")
                                                                    if s2_status in ("completed", "missed"):
                                                                        st.session_state.session_statuses[s2.get("session_id", "")] = s2_status
                                                            elif result.get("new_sessions"):
                                                                # Fallback: just append new sessions
                                                                current_sessions = st.session_state.current_plan.get("sessions", [])
                                                                current_sessions.extend(result["new_sessions"])
                                                                st.session_state.current_plan["sessions"] = current_sessions
                                                            
                                                            msg = result.get("message", "Emploi du temps réorganisé !")
                                                            st.toast(f"🔄 {msg}")
                                                        else:
                                                            st.toast("⚠️ Session marquée manquée, mais réorganisation échouée")
                                            except Exception as e:
                                                st.toast(f"⚠️ Erreur: {e}")
                                        st.rerun()
        else:
            st.info("No sessions yet.")
    else:
        st.info("👆 Create a plan first!")
        
        if st.button("📋 Show Demo Schedule"):
            st.session_state.current_plan = create_demo_plan()
            st.rerun()

with tab3:
    st.markdown("### 📊 Analytics & Progress")
    
    if st.session_state.current_plan:
        sessions = st.session_state.current_plan.get("sessions", [])
        
        # Stats
        col1, col2, col3, col4 = st.columns(4)
        
        study_sessions = [s for s in sessions if "break" not in s.get("type", s.get("session_type", "")).lower()]
        breaks = [s for s in sessions if "break" in s.get("type", s.get("session_type", "")).lower()]
        unique_dates = len(set(s.get("date", s.get("scheduled_date", "")) for s in sessions))
        
        # Count completed and missed
        completed_count = sum(1 for s in study_sessions if st.session_state.session_statuses.get(s.get("session_id", s.get("id", "")), s.get("status", "")) == "completed")
        missed_count = sum(1 for s in study_sessions if st.session_state.session_statuses.get(s.get("session_id", s.get("id", "")), s.get("status", "")) == "missed")
        makeup_count = sum(1 for s in study_sessions if s.get("is_makeup_session", False))
        
        # Calculate hours
        total_hours = 0
        for s in study_sessions:
            try:
                sp = s.get("start_time", "0:0").split(":")
                ep = s.get("end_time", "0:0").split(":")
                mins = (int(ep[0])*60 + int(ep[1])) - (int(sp[0])*60 + int(sp[1]))
                total_hours += mins / 60
            except:
                pass
        
        with col1:
            st.markdown(f"""
            <div class="stat-card">
                <div class="stat-number">{len(study_sessions)}</div>
                <div>Sessions</div>
            </div>
            """, unsafe_allow_html=True)
        
        with col2:
            st.markdown(f"""
            <div class="stat-card">
                <div class="stat-number">{total_hours:.1f}</div>
                <div>Hours</div>
            </div>
            """, unsafe_allow_html=True)
        
        with col3:
            st.markdown(f"""
            <div class="stat-card">
                <div class="stat-number">{len(breaks)}</div>
                <div>Breaks</div>
            </div>
            """, unsafe_allow_html=True)
        
        with col4:
            st.markdown(f"""
            <div class="stat-card">
                <div class="stat-number">{unique_dates}</div>
                <div>Days</div>
            </div>
            """, unsafe_allow_html=True)
        
        # Progress tracking
        st.divider()
        st.markdown("#### 📈 Progress Tracking")
        pcol1, pcol2, pcol3, pcol4 = st.columns(4)
        with pcol1:
            st.metric("✅ Completed", completed_count)
        with pcol2:
            st.metric("❌ Missed", missed_count)
        with pcol3:
            st.metric("🔄 Makeup", makeup_count)
        with pcol4:
            completion_rate = round(completed_count / len(study_sessions) * 100, 1) if study_sessions else 0
            st.metric("📊 Rate", f"{completion_rate}%")
        
        if study_sessions:
            st.progress(completed_count / len(study_sessions))
        
        st.divider()
        
        # Subject distribution
        subject_hours = {}
        for s in study_sessions:
            subj = s.get("subject", "Other")
            try:
                sp = s.get("start_time", "0:0").split(":")
                ep = s.get("end_time", "0:0").split(":")
                hrs = ((int(ep[0])*60 + int(ep[1])) - (int(sp[0])*60 + int(sp[1]))) / 60
                subject_hours[subj] = subject_hours.get(subj, 0) + hrs
            except:
                pass
        
        if subject_hours:
            st.markdown("#### 📊 Hours by Subject")
            df = pd.DataFrame({"Subject": list(subject_hours.keys()), "Hours": list(subject_hours.values())})
            st.bar_chart(df.set_index("Subject"))
    else:
        st.info("Generate a plan to see analytics!")
