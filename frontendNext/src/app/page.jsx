"use client";

import Link from "next/link";
import Animation from "@/helper/Animation";
import HeaderOne from "@/components/HeaderOne";
import FooterOne from "@/components/FooterOne";

const FEATURES = [
  {
    icon: "💬",
    title: "AI Tutor Chatbot",
    description:
      "Natural dialog for Q&A on course content. Get explanations, summaries, and context-aware answers powered by LLM + RAG.",
    href: "/chat",
    status: "live",
  },
  {
    icon: "🎤",
    title: "Voice Assistant",
    description:
      "Speak or upload audio to converse with EduQuill. Supports hands-free mode with silence detection and text-to-speech responses.",
    href: "/voice",
    status: "live",
  },
  {
    icon: "📄",
    title: "Document Manager",
    description:
      "Upload and manage PDF course materials. Documents are chunked, embedded, and indexed for the AI knowledge base.",
    href: "/documents",
    status: "live",
  },
  {
    icon: "📝",
    title: "Quiz Generator",
    description:
      "Parse syllabus content and auto-create MCQ and short-answer quizzes. Teachers can review, edit, and publish assessments.",
    href: "/quiz",
    status: "preview",
  },
  {
    icon: "✅",
    title: "Auto-Grader & Feedback",
    description:
      "Auto-grade MCQ responses. LLM-powered grading for short answers with personalized feedback and scoring rubrics.",
    href: "/assessment",
    status: "preview",
  },
  {
    icon: "📊",
    title: "Analytics Dashboard",
    description:
      "Track quiz stats, learning trends, and feedback summaries. Visual insights for both students and teachers.",
    href: "/dashboard",
    status: "preview",
  },
  {
    icon: "📚",
    title: "Study Plan Generator",
    description:
      "Create personalized study plans based on course materials, learning pace, and upcoming deadlines.",
    href: "/study-plan",
    status: "preview",
  },
  {
    icon: "🌐",
    title: "Accessibility Toolkit",
    description:
      "Text-to-speech, speech-to-text, image descriptions via OCR, and keyboard navigation for inclusive education.",
    href: "/voice",
    status: "live",
  },
  {
    icon: "🌍",
    title: "Translation Assistant",
    description:
      "Translate course materials and chat conversations into multiple languages for better accessibility.",
    href: "/translation",
    status: "live",
  },
];

const STAKEHOLDERS = [
  {
    emoji: "🎓",
    role: "Students",
    benefit:
      "Fast practice, instant feedback, accessible resources, on-demand AI help via chat or voice.",
  },
  {
    emoji: "👩‍🏫",
    role: "Teachers",
    benefit:
      "50%+ time reduction on quiz creation and grading. Class analytics and automated feedback.",
  },
  {
    emoji: "♿",
    role: "Inclusive Learners",
    benefit:
      "Works for all learning abilities and languages with TTS, STT, and multimodal accessibility.",
  },
];

const TECH_STACK = [
  { name: "LLMs + RAG", detail: "Context-aware Q&A and quiz generation" },
  { name: "FastAPI", detail: "High-performance Python backend" },
  { name: "Next.js", detail: "Modern React frontend framework" },
  { name: "ChromaDB", detail: "Vector store for document embeddings" },
  { name: "Whisper", detail: "Speech recognition (ASR)" },
  { name: "ElevenLabs / gTTS", detail: "Text-to-speech synthesis" },
  { name: "LangChain", detail: "LLM orchestration and RAG pipeline" },
  { name: "Ollama / Groq", detail: "Local and cloud LLM providers" },
];

const HomePage = () => {
  return (
    <>
      <Animation />
      <HeaderOne />

      {/* ── Hero / Banner ── */}
      <section className="banner py-80 position-relative overflow-hidden">
        <img
          src="assets/images/shapes/shape1.png"
          alt=""
          className="shape one animation-rotation"
        />
        <img
          src="assets/images/shapes/shape2.png"
          alt=""
          className="shape two animation-scalation"
        />
        <img
          src="assets/images/shapes/shape3.png"
          alt=""
          className="shape three animation-walking"
        />
        <div className="container">
          <div className="row gy-5 align-items-center">
            <div className="col-xl-6">
              <div className="banner-content pe-md-4">
                <div className="flex-align gap-8 mb-16" data-aos="fade-down">
                  <span className="w-8 h-8 bg-main-600 rounded-circle" />
                  <h5 className="text-main-600 mb-0">
                    🚀 Agentic AI for Education
                  </h5>
                </div>
                <h1 className="display2 mb-24 wow bounceInLeft">
                  EduQuill{" "}
                  <span
                    className="text-main-two-600 wow bounceInRight"
                    data-wow-duration="2s"
                    data-wow-delay=".5s"
                  >
                    Lite
                  </span>
                </h1>
                <p className="text-neutral-500 text-line-2 wow bounceInUp">
                  AI-Powered Tutoring &amp; Assessment Assistant for Inclusive,
                  Smart Classrooms. Empowering students with on-demand AI help,
                  automating quiz creation and grading for teachers, and ensuring
                  accessible education for all learners.
                </p>
                <div className="buttons-wrapper flex-align flex-wrap gap-24 mt-40">
                  <Link
                    href="/chat"
                    className="btn btn-main rounded-pill flex-align gap-8"
                    data-aos="fade-right"
                  >
                    💬 Start Learning
                    <i className="ph-bold ph-arrow-up-right d-flex text-lg" />
                  </Link>
                  <Link
                    href="/documents"
                    className="btn btn-outline-main rounded-pill flex-align gap-8"
                    data-aos="fade-left"
                  >
                    📄 Upload Materials
                    <i className="ph-bold ph-arrow-up-right d-flex text-lg" />
                  </Link>
                </div>
              </div>
            </div>
            <div className="col-xl-6">
              <div className="banner-thumb position-relative">
                <div className="eduquill-hero-stats" style={{ justifyContent: "center" }}>
                  <div className="eduquill-stat-card">
                    <div className="eduquill-stat-value">&lt;2s</div>
                    <div className="eduquill-stat-label">Response Time</div>
                  </div>
                  <div className="eduquill-stat-card">
                    <div className="eduquill-stat-value">&lt;10min</div>
                    <div className="eduquill-stat-label">Quiz Creation</div>
                  </div>
                  <div className="eduquill-stat-card">
                    <div className="eduquill-stat-value">90%+</div>
                    <div className="eduquill-stat-label">Grading Accuracy</div>
                  </div>
                </div>
              </div>
            </div>
          </div>
        </div>
      </section>

      {/* ── Features / Modules ── */}
      <section className="features py-120 position-relative overflow-hidden">
        <img
          src="assets/images/shapes/shape2.png"
          alt=""
          className="shape two animation-scalation"
        />
        <div className="container">
          <div className="section-heading text-center">
            <h2 className="mb-24 wow bounceIn">
              📦 Modules &amp; Features
            </h2>
            <p className="wow bounceInUp">
              A comprehensive suite of AI-powered tools designed for modern
              classrooms.
            </p>
          </div>
          <div className="eduquill-feature-grid">
            {FEATURES.map((feature) => (
              <Link
                key={feature.href + feature.title}
                href={feature.href}
                className="eduquill-feature-card"
              >
                <div className="eduquill-feature-icon">{feature.icon}</div>
                <div className="eduquill-feature-header">
                  <h3>{feature.title}</h3>
                  <span className={`eduquill-status-badge ${feature.status}`}>
                    {feature.status === "live" ? "● Live" : "◐ Preview"}
                  </span>
                </div>
                <p>{feature.description}</p>
              </Link>
            ))}
          </div>
        </div>
      </section>

      {/* ── Impact & Benefits ── */}
      <section className="py-120 bg-main-25">
        <div className="container">
          <div className="section-heading text-center">
            <h2 className="mb-24 wow bounceIn">🎯 Impact &amp; Benefits</h2>
          </div>
          <div className="row gy-4">
            {STAKEHOLDERS.map((s) => (
              <div key={s.role} className="col-lg-4">
                <div
                  className="eduquill-card eduquill-impact-card text-center h-100"
                  data-aos="zoom-in"
                >
                  <div style={{ fontSize: "2.5rem", marginBottom: "16px" }}>
                    {s.emoji}
                  </div>
                  <h4 className="mb-12">{s.role}</h4>
                  <p className="text-neutral-500">{s.benefit}</p>
                </div>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* ── The EduQuill Story ── */}
      <section className="py-120">
        <div className="container">
          <div className="eduquill-card eduquill-story-card">
            <h2 className="mb-24 text-center wow bounceIn">
              📖 The EduQuill Story
            </h2>
            <div className="row gy-4">
              <div className="col-lg-6">
                <p>
                  <strong>Sarah teaches 120 students</strong> with diverse
                  needs:
                </p>
                <ul className="eduquill-story-list">
                  <li>
                    <strong>Ahmed</strong> (visually impaired) requires
                    accessible materials
                  </li>
                  <li>
                    <strong>Maria</strong> (ESL learner) needs extra language
                    support
                  </li>
                  <li>
                    <strong>David</strong> (working part-time) has limited
                    availability for help
                  </li>
                </ul>
                <p>
                  Sarah&apos;s time is limited, but{" "}
                  <strong>EduQuill Lite transforms the classroom</strong>:
                </p>
              </div>
              <div className="col-lg-6">
                <div className="eduquill-story-benefit">
                  <span>🎓</span> Students get AI-powered, on-demand help via
                  chat, voice, or accessible materials
                </div>
                <div className="eduquill-story-benefit">
                  <span>👩‍🏫</span> Teachers auto-generate quizzes and grade
                  student work in minutes, not hours
                </div>
                <div className="eduquill-story-benefit">
                  <span>🌟</span> Entire class benefits from instant feedback,
                  analytics, and equal access
                </div>
              </div>
            </div>
          </div>
        </div>
      </section>

      {/* ── Technology Stack ── */}
      <section className="py-120 bg-main-25">
        <div className="container">
          <div className="section-heading text-center">
            <h2 className="mb-24 wow bounceIn">⚙️ Technology Stack</h2>
          </div>
          <div className="eduquill-tech-grid">
            {TECH_STACK.map((tech) => (
              <div key={tech.name} className="eduquill-tech-item" data-aos="fade-up">
                <div className="eduquill-tech-name">{tech.name}</div>
                <div className="eduquill-tech-detail">{tech.detail}</div>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* ── Ethics & Privacy ── */}
      <section className="py-120">
        <div className="container">
          <div className="eduquill-card">
            <h2 className="mb-24 text-center wow bounceIn">
              🔒 Ethics &amp; Privacy
            </h2>
            <div className="row gy-4">
              <div className="col-lg-4" data-aos="fade-up">
                <h5>Consent &amp; Transparency</h5>
                <p className="text-neutral-500">
                  Explicit consent for data collection. Clear communication
                  about AI capabilities and limitations.
                </p>
              </div>
              <div className="col-lg-4" data-aos="fade-up" data-aos-delay="100">
                <h5>Data Privacy</h5>
                <p className="text-neutral-500">
                  Minimal data storage, secure handling, and GDPR compliance by
                  design.
                </p>
              </div>
              <div className="col-lg-4" data-aos="fade-up" data-aos-delay="200">
                <h5>Bias Mitigation</h5>
                <p className="text-neutral-500">
                  Regular audits to ensure fair treatment across all demographics
                  and learning abilities.
                </p>
              </div>
            </div>
          </div>
        </div>
      </section>

      <FooterOne />
    </>
  );
};

export default HomePage;
