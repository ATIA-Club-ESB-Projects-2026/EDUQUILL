"use client";

import { useState } from "react";
import useSWR from "swr";
import LoadingState from "@/components/eduquill/LoadingState";
import TemplateShell from "@/components/eduquill/TemplateShell";
import {
  deleteDocument,
  healthCheck,
  listDocuments,
  uploadDocument,
} from "@/lib/apiClient";
import { formatBytes } from "@/lib/utils";

export default function DocumentsPage() {
  const { data, error, isLoading, mutate } = useSWR("documents", listDocuments);
  const { data: backendHealthy } = useSWR("health-docs", healthCheck, {
    refreshInterval: 10000,
  });

  const isBackendHealthy = backendHealthy?.status === "healthy";

  const [selectedFile, setSelectedFile] = useState<File | null>(null);
  const [uploading, setUploading] = useState(false);
  const [actionError, setActionError] = useState<string | null>(null);

  const handleUpload = async () => {
    if (!selectedFile) return;
    setUploading(true);
    setActionError(null);
    try {
      await uploadDocument(selectedFile);
      setSelectedFile(null);
      await mutate();
    } catch (err) {
      const message =
        typeof err === "object" && err && "details" in err
          ? (err as { details?: string }).details
          : "Upload failed.";
      setActionError(message || "Upload failed.");
    } finally {
      setUploading(false);
    }
  };

  const handleDelete = async (docId: string) => {
    setActionError(null);
    try {
      await deleteDocument(docId);
      await mutate();
    } catch (err) {
      const message =
        typeof err === "object" && err && "details" in err
          ? (err as { details?: string }).details
          : "Delete failed.";
      setActionError(message || "Delete failed.");
    }
  };

  return (
    <TemplateShell title="Documents">
      <div className="eduquill-page-header">
        <div className="eduquill-page-header-info">
          <h1 className="eduquill-page-title">📄 Document Manager</h1>
          <p className="eduquill-muted">
            Upload and manage PDF course materials. Documents are chunked, embedded, and
            indexed into the AI knowledge base for RAG-powered Q&A.
          </p>
        </div>
        <div className="eduquill-action-row">
          <div
            className={`eduquill-pill ${isBackendHealthy ? "success" : isBackendHealthy === false ? "error" : ""}`}
          >
            {isBackendHealthy ? "● Connected" : isBackendHealthy === false ? "● Offline" : "Checking..."}
          </div>
        </div>
      </div>

      <div className="eduquill-grid two">
        <div>
          <div className="eduquill-card">
            <div className="eduquill-section-title">Upload Documents</div>
            <input
              className="eduquill-form-control"
              type="file"
              accept="application/pdf"
              onChange={(event) =>
                setSelectedFile(event.target.files?.[0] || null)
              }
            />
            {selectedFile ? (
              <div className="eduquill-muted" style={{ marginTop: "10px" }}>
                Selected: {selectedFile.name} ({formatBytes(selectedFile.size)})
              </div>
            ) : null}
            <div className="eduquill-action-row" style={{ marginTop: "12px" }}>
              <button
                className="btn btn-primary"
                onClick={handleUpload}
                disabled={!selectedFile || uploading}
              >
                {uploading ? "Uploading..." : "Upload and index"}
              </button>
              {actionError ? <span className="text-danger">{actionError}</span> : null}
            </div>
          </div>

          <div className="eduquill-card" style={{ marginTop: "18px" }}>
            <div className="eduquill-section-title">Connection Status</div>
            {backendHealthy === undefined ? (
              <LoadingState label="Checking backend health" />
            ) : backendHealthy ? (
              <div className="eduquill-pill success">Backend connected</div>
            ) : (
              <div className="eduquill-pill error">Backend offline</div>
            )}
            <div className="eduquill-muted" style={{ marginTop: "8px" }}>
              Start the API with: uvicorn backend.main:app --reload
            </div>
          </div>
        </div>

        <div className="eduquill-card">
          <div className="eduquill-section-title">Document Library</div>
          {isLoading ? (
            <LoadingState label="Loading documents" />
          ) : error ? (
            <div className="eduquill-empty">Failed to load documents.</div>
          ) : data && data.documents.length === 0 ? (
            <div className="eduquill-empty">No documents uploaded yet.</div>
          ) : (
            <div>
              <div className="eduquill-action-row" style={{ marginBottom: "10px" }}>
                <div className="eduquill-pill">
                  Total documents: {data?.total ?? 0}
                </div>
                <button className="btn btn-outline-secondary" onClick={() => mutate()}>
                  Refresh
                </button>
              </div>
              {data?.documents.map((doc) => (
                <div key={doc.doc_id} className="eduquill-card">
                  <div className="eduquill-section-title" style={{ marginBottom: "4px" }}>
                    {doc.filename}
                  </div>
                  <div className="eduquill-muted">ID: {doc.doc_id}</div>
                  <div className="eduquill-action-row" style={{ marginTop: "10px" }}>
                    <div className="eduquill-pill success">Indexed</div>
                    <button
                      className="btn btn-outline-danger"
                      onClick={() => handleDelete(doc.doc_id)}
                    >
                      Delete
                    </button>
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>
      </div>

      <div className="eduquill-card" style={{ marginTop: "18px" }}>
        <div className="eduquill-section-title">How to Use</div>
        <ul className="eduquill-muted" style={{ paddingLeft: "18px" }}>
          <li>Upload PDFs to build the knowledge base.</li>
          <li>Wait for indexing, then switch to Chat.</li>
          <li>For best results, upload text-based PDFs.</li>
        </ul>
      </div>
    </TemplateShell>
  );
}
