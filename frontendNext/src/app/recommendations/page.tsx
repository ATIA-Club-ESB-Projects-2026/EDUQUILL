"use client";

import TemplateShell from "@/components/eduquill/TemplateShell";

const RECOMMENDATIONS = [
  {
    category: "📖 Course Materials",
    items: [
      {
        title: "Deep Learning Specialization",
        source: "Coursera / Andrew Ng",
        match: "95%",
        type: "Course",
      },
      {
        title: "Natural Language Processing with Transformers",
        source: "O'Reilly Media",
        match: "88%",
        type: "Book",
      },
      {
        title: "Attention Is All You Need (2017)",
        source: "arXiv",
        match: "82%",
        type: "Paper",
      },
    ],
  },
  {
    category: "🎥 Video Resources",
    items: [
      {
        title: "3Blue1Brown: Neural Networks",
        source: "YouTube",
        match: "90%",
        type: "Video",
      },
      {
        title: "Stanford CS224N: NLP with Deep Learning",
        source: "Stanford Online",
        match: "85%",
        type: "Lecture",
      },
    ],
  },
  {
    category: "🛠️ Practice & Projects",
    items: [
      {
        title: "Build a RAG Chatbot from Scratch",
        source: "LangChain Docs",
        match: "92%",
        type: "Tutorial",
      },
      {
        title: "Kaggle: NLP Getting Started",
        source: "Kaggle",
        match: "78%",
        type: "Competition",
      },
    ],
  },
];

export default function RecommendationsPage() {
  return (
    <TemplateShell title="Recommendations">
      <div className="eduquill-page-header">
        <div className="eduquill-page-header-info">
          <h1 className="eduquill-page-title">🌐 Recommendations</h1>
          <p className="eduquill-muted">
            Personalized learning resource recommendations based on your course
            materials, quiz performance, and learning patterns.
          </p>
        </div>
      </div>

      {RECOMMENDATIONS.map((section) => (
        <div key={section.category} className="eduquill-card" style={{ marginTop: "18px" }}>
          <div className="eduquill-section-title">{section.category}</div>
          <div className="eduquill-recommendations-list">
            {section.items.map((item) => (
              <div key={item.title} className="eduquill-recommendation-item">
                <div className="eduquill-recommendation-info">
                  <strong>{item.title}</strong>
                  <div className="eduquill-muted">{item.source}</div>
                </div>
                <div className="eduquill-action-row">
                  <div className="eduquill-pill">{item.type}</div>
                  <div className="eduquill-pill success">
                    {item.match} match
                  </div>
                </div>
              </div>
            ))}
          </div>
        </div>
      ))}

      <div className="eduquill-card" style={{ marginTop: "18px" }}>
        <div className="eduquill-section-title">💡 How Recommendations Work</div>
        <div className="eduquill-grid three">
          <div>
            <strong>Content Analysis</strong>
            <p className="eduquill-muted">
              AI analyzes your uploaded materials and chat topics to understand
              your learning focus areas.
            </p>
          </div>
          <div>
            <strong>Performance Matching</strong>
            <p className="eduquill-muted">
              Quiz results and weak areas inform which topics need reinforcement
              through additional resources.
            </p>
          </div>
          <div>
            <strong>Diversity</strong>
            <p className="eduquill-muted">
              Recommendations span courses, books, papers, videos, and hands-on
              projects for well-rounded learning.
            </p>
          </div>
        </div>
      </div>
    </TemplateShell>
  );
}
