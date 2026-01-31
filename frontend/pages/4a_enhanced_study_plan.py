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
from datetime import date, timedelta
from typing import Dict, List, Optional
import json
import pandas as pd

# Page config must be first
st.set_page_config(
    page_title="📅 Study Planner - EduQuill",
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
        "exams": []
    }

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
    
    # Resource uploads
    st.markdown("### 📁 Resources")
    
    # PDF Upload section
    with st.expander("📄 Upload Documents (PDF)", expanded=False):
        st.caption("Upload your course materials, syllabi, or schedule")
        
        uploaded_pdf = st.file_uploader(
            "Choose PDF files", 
            type=["pdf", "txt", "docx"],
            accept_multiple_files=True,
            key="pdf_uploader"
        )
        
        if uploaded_pdf:
            for pdf_file in uploaded_pdf:
                st.info(f"📄 {pdf_file.name} ({pdf_file.size / 1024:.1f} KB)")
                
                # Process PDF
                if st.button(f"Process {pdf_file.name}", key=f"process_{pdf_file.name}"):
                    with st.spinner(f"Processing {pdf_file.name}..."):
                        try:
                            import requests
                            
                            # Upload to backend
                            files = {"file": (pdf_file.name, pdf_file, "application/pdf")}
                            response = requests.post(
                                "http://localhost:8000/api/v1/documents/upload",
                                files=files,
                                timeout=60
                            )
                            
                            if response.status_code == 200:
                                result = response.json()
                                st.success(f"✅ Processed! Found {result.get('chunks_count', 0)} sections")
                                
                                # Extract topics from document
                                if "extracted_topics" in result:
                                    for topic in result["extracted_topics"]:
                                        st.session_state.uploaded_resources["chapters"].append({
                                            "name": topic,
                                            "subject": pdf_file.name.replace(".pdf", ""),
                                            "hours": 2.0,
                                            "difficulty": 3,
                                            "from_pdf": True
                                        })
                                    st.rerun()
                            else:
                                st.error(f"Upload failed: {response.text}")
                        except Exception as e:
                            st.warning(f"Backend not available. File saved locally.")
                            # Store file reference
                            if "pdf_files" not in st.session_state.uploaded_resources:
                                st.session_state.uploaded_resources["pdf_files"] = []
                            st.session_state.uploaded_resources["pdf_files"].append({
                                "name": pdf_file.name,
                                "size": pdf_file.size
                            })
    
    # Exams
    with st.expander("📝 Add Exams", expanded=False):
        exam_subject = st.text_input("Subject", key="new_exam_subject")
        exam_date = st.date_input("Exam Date", key="new_exam_date", value=date.today() + timedelta(days=14))
        exam_chapters = st.text_input("Chapters (comma-separated)", key="new_exam_chapters")
        
        if st.button("➕ Add Exam", use_container_width=True):
            if exam_subject:
                if "exams" not in st.session_state.uploaded_resources:
                    st.session_state.uploaded_resources["exams"] = []
                st.session_state.uploaded_resources["exams"].append({
                    "subject": exam_subject,
                    "date": exam_date.isoformat(),
                    "chapters": [c.strip() for c in exam_chapters.split(",")] if exam_chapters else []
                })
                st.success(f"✅ Added {exam_subject} exam!")
                st.rerun()
            else:
                st.warning("Please enter a subject name")
    
    # Topics
    with st.expander("📚 Add Topics", expanded=False):
        topic_name = st.text_input("Topic Name", key="new_topic_name")
        topic_subject = st.text_input("Subject", key="new_topic_subject")
        topic_hours = st.number_input("Hours needed", min_value=0.5, max_value=20.0, value=2.0, step=0.5)
        topic_difficulty = st.slider("Difficulty", 1, 5, 3)
        
        if st.button("➕ Add Topic", use_container_width=True):
            if topic_name:
                st.session_state.uploaded_resources["chapters"].append({
                    "name": topic_name,
                    "subject": topic_subject or "General",
                    "hours": topic_hours,
                    "difficulty": topic_difficulty
                })
                st.success(f"✅ Added {topic_name}!")
                st.rerun()
            else:
                st.warning("Please enter a topic name")
    
    # School schedule
    with st.expander("🏫 School Schedule", expanded=False):
        st.caption("Enter times when you have classes (NOT available)")
        
        blocked_slots = []
        for day in ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday"]:
            col1, col2 = st.columns(2)
            with col1:
                start = st.time_input(f"{day} from", key=f"block_{day}_start", value=None)
            with col2:
                end = st.time_input(f"to", key=f"block_{day}_end", value=None)
            
            if start and end:
                blocked_slots.append({
                    "day": day.lower(),
                    "start_hour": start.hour,
                    "start_minute": start.minute,
                    "end_hour": end.hour,
                    "end_minute": end.minute
                })
        
        if blocked_slots:
            st.session_state.uploaded_resources["school_schedule"] = {"blocked_slots": blocked_slots}
            st.success(f"✅ {len(blocked_slots)} time slots blocked")
    
    # Show added resources summary with details
    st.markdown("### 📋 Added Resources")
    
    # Topics list
    topics = st.session_state.uploaded_resources.get("chapters", [])
    if topics:
        st.markdown(f"**📚 Topics ({len(topics)})**")
        for i, topic in enumerate(topics):
            col1, col2 = st.columns([4, 1])
            with col1:
                st.caption(f"• {topic['name']} ({topic.get('subject', 'General')}) - {topic.get('hours', 2)}h")
            with col2:
                if st.button("🗑️", key=f"del_topic_{i}", help="Remove"):
                    st.session_state.uploaded_resources["chapters"].pop(i)
                    st.rerun()
    else:
        st.caption("No topics added yet")
    
    # Exams list
    exams = st.session_state.uploaded_resources.get("exams", [])
    if exams:
        st.markdown(f"**📝 Exams ({len(exams)})**")
        for i, exam in enumerate(exams):
            col1, col2 = st.columns([4, 1])
            with col1:
                st.caption(f"• {exam['subject']} - {exam['date']}")
            with col2:
                if st.button("🗑️", key=f"del_exam_{i}", help="Remove"):
                    st.session_state.uploaded_resources["exams"].pop(i)
                    st.rerun()
    else:
        st.caption("No exams added yet")
    
    # Clear all button
    if topics or exams:
        if st.button("🗑️ Clear All Resources", type="secondary", use_container_width=True):
            st.session_state.uploaded_resources = {
                "school_schedule": None,
                "exam_schedule": None,
                "chapters": [],
                "exams": []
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
                            "school_schedule": st.session_state.uploaded_resources.get("school_schedule")
                        }
                        
                        response = requests.post(
                            "http://localhost:8000/api/study-plan/generate",
                            json=request_data,
                            timeout=60
                        )
                        
                        if response.status_code == 200:
                            result = response.json()
                            if result.get("success"):
                                st.session_state.current_plan = result.get("plan")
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
                        "http://localhost:8000/api/study-plan/chat",
                        json={
                            "session_id": st.session_state.study_plan_session_id,
                            "user_id": "default",
                            "message": prompt,
                            "model": model,
                            "provider_type": provider,
                            "api_key": api_key or None,
                            # Include resources so agent knows about them
                            "uploaded_topics": [ch["name"] for ch in resources.get("chapters", [])],
                            "uploaded_exams": resources.get("exams", []),
                            "school_schedule": resources.get("school_schedule")
                        },
                        timeout=30
                    )
                    
                    if response.status_code == 200:
                        result = response.json()
                        st.session_state.study_plan_messages.append({
                            "role": "assistant",
                            "content": result.get("message", "Processing...")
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
        st.markdown("### 📋 Collected Info")
        
        info = st.session_state.collected_info
        
        if info.get("curriculum_topics"):
            st.markdown("**📚 Topics:**")
            for t in info["curriculum_topics"][:5]:
                st.markdown(f"• {t}")
        
        if info.get("target_date"):
            st.markdown(f"**📅 Target:** {info['target_date']}")
        
        if info.get("availability"):
            st.markdown("**⏰ Available:**")
            for day, times in info["availability"].items():
                if times:
                    time_str = ', '.join(times) if isinstance(times, list) else times
                    st.markdown(f"• {day.title()}: {time_str}")
        
        st.divider()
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
            
            # Display
            for date_str in sorted(by_date.keys()):
                try:
                    date_obj = datetime.datetime.strptime(date_str, "%Y-%m-%d").date()
                    day_display = date_obj.strftime("%A, %B %d")
                except:
                    day_display = date_str
                
                st.markdown(f'<div class="day-header">📅 {day_display}</div>', unsafe_allow_html=True)
                
                for s in sorted(by_date[date_str], key=lambda x: x.get("start_time", "")):
                    stype = s.get("type", "study").lower()
                    subject = s.get("subject", "Study")
                    topic = s.get("topic", "")
                    color = s.get("color", "#667eea")
                    start = s.get("start_time", "")
                    end = s.get("end_time", "")
                    
                    # Icon based on type
                    icon = "📖"
                    css_extra = ""
                    if "break" in stype:
                        icon = "☕"
                        css_extra = "subject-break"
                    elif "review" in stype:
                        icon = "🔄"
                        css_extra = "subject-review"
                    
                    st.markdown(f"""
                    <div class="schedule-item {css_extra}" style="border-left-color: {color};">
                        <div style="display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap;">
                            <div>
                                <span class="time-badge">{start} - {end}</span>
                                <span style="margin-left: 10px; font-weight: 600;">{icon} {subject}</span>
                            </div>
                            <div style="color: #666; font-size: 0.9em;">
                                {topic}
                            </div>
                        </div>
                    </div>
                    """, unsafe_allow_html=True)
        else:
            st.info("No sessions yet.")
    else:
        st.info("👆 Create a plan first!")
        
        if st.button("📋 Show Demo Schedule"):
            st.session_state.current_plan = create_demo_plan()
            st.rerun()

with tab3:
    st.markdown("### 📊 Analytics")
    
    if st.session_state.current_plan:
        sessions = st.session_state.current_plan.get("sessions", [])
        
        # Stats
        col1, col2, col3, col4 = st.columns(4)
        
        study_sessions = [s for s in sessions if "break" not in s.get("type", "").lower()]
        breaks = [s for s in sessions if "break" in s.get("type", "").lower()]
        unique_dates = len(set(s.get("date", "") for s in sessions))
        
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
