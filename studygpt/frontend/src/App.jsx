import { useState, useRef, useEffect } from "react";
import "./App.css";

const API = (import.meta.env.VITE_API_URL || "/api").replace(/\/$/, "");

function App() {
  const [documents, setDocuments] = useState([]);
  const [selectedDoc, setSelectedDoc] = useState(null);
  const [messages, setMessages] = useState([]);
  const [input, setInput] = useState("");
  const [uploading, setUploading] = useState(false);
  const [loading, setLoading] = useState(false);
  const [uploadError, setUploadError] = useState("");
  const fileRef = useRef();
  const bottomRef = useRef();

  // Load documents on mount
  useEffect(() => {
    fetchDocuments();
  }, []);

  // Auto-scroll chat
  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages]);

  async function parseResponse(res, fallbackMsg) {
    const text = await res.text();
    let data = {};
    try {
      data = text ? JSON.parse(text) : {};
    } catch {
      data = { detail: text || fallbackMsg };
    }
    if (!res.ok) {
      throw new Error(data.detail || fallbackMsg);
    }
    return data;
  }

  async function fetchDocuments() {
    try {
      const res = await fetch(`${API}/documents`);
      const data = await parseResponse(res, "Failed to load documents");
      setDocuments(data.documents || []);
    } catch {
      /* ignore */
    }
  }

  async function handleUpload(e) {
    const file = e.target.files[0];
    if (!file) return;
    setUploading(true);
    setUploadError("");
    const formData = new FormData();
    formData.append("file", file);
    try {
      const res = await fetch(`${API}/upload`, { method: "POST", body: formData });
      const data = await parseResponse(res, "Upload failed");
      await fetchDocuments();
      setSelectedDoc(data.file_id);
      setMessages([{ role: "system", text: data.message }]);
    } catch (err) {
      setUploadError(err.message);
    } finally {
      setUploading(false);
      fileRef.current.value = "";
    }
  }

  async function handleDelete(fileId) {
    try {
      const res = await fetch(`${API}/documents/${fileId}`, { method: "DELETE" });
      await parseResponse(res, "Delete failed");
      if (selectedDoc === fileId) {
        setSelectedDoc(null);
        setMessages([]);
      }
      await fetchDocuments();
    } catch (err) {
      setUploadError(err.message);
    }
  }

  async function handleSend(e) {
    e.preventDefault();
    const q = input.trim();
    if (!q) return;
    setInput("");
    const userMsg = { role: "user", text: q };
    setMessages((prev) => [...prev, userMsg]);
    setLoading(true);
    try {
      const res = await fetch(`${API}/chat`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ question: q, file_id: selectedDoc }),
      });
      const data = await parseResponse(res, "Error from server");
      setMessages((prev) => [...prev, { role: "assistant", text: data.answer }]);
    } catch (err) {
      setMessages((prev) => [
        ...prev,
        { role: "error", text: "⚠️ " + err.message },
      ]);
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="app">
      {/* ── Sidebar ── */}
      <aside className="sidebar">
        <div className="sidebar-header">
          <span className="logo">📚 StudyGPT</span>
        </div>

        <div className="upload-section">
          <label className={`upload-btn ${uploading ? "disabled" : ""}`}>
            {uploading ? "Uploading…" : "＋ Upload PDF"}
            <input
              type="file"
              accept=".pdf"
              ref={fileRef}
              onChange={handleUpload}
              disabled={uploading}
              hidden
            />
          </label>
          {uploadError && <p className="error-text">{uploadError}</p>}
        </div>

        <div className="doc-list">
          <p className="doc-list-label">Documents</p>
          {documents.length === 0 && (
            <p className="empty-hint">No documents yet. Upload a PDF to start.</p>
          )}
          {documents.map((doc) => (
            <div
              key={doc.file_id}
              className={`doc-item ${selectedDoc === doc.file_id ? "active" : ""}`}
              onClick={() => {
                setSelectedDoc(doc.file_id);
                setMessages([]);
              }}
            >
              <span className="doc-icon">📄</span>
              <span className="doc-name" title={doc.filename}>
                {doc.filename}
              </span>
              <button
                className="doc-delete"
                onClick={(e) => {
                  e.stopPropagation();
                  handleDelete(doc.file_id);
                }}
                title="Remove"
              >
                ×
              </button>
            </div>
          ))}
        </div>

        <div className="sidebar-footer">
          {selectedDoc ? (
            <p className="active-doc-label">
              Chatting about:<br />
              <strong>
                {documents.find((d) => d.file_id === selectedDoc)?.filename || "?"}
              </strong>
            </p>
          ) : (
            <p className="active-doc-label">Select a document to chat about it, or ask across all documents.</p>
          )}
        </div>
      </aside>

      {/* ── Chat Area ── */}
      <main className="chat-area">
        <div className="chat-messages">
          {messages.length === 0 && (
            <div className="chat-empty">
              <div className="chat-empty-icon">🤖</div>
              <h2>Ask anything about your documents</h2>
              <p>Upload a PDF from the sidebar, then type your question below.</p>
            </div>
          )}
          {messages.map((msg, i) => (
            <div key={i} className={`message message-${msg.role}`}>
              {msg.role === "user" && <span className="msg-avatar">🧑‍🎓</span>}
              {msg.role === "assistant" && <span className="msg-avatar">🤖</span>}
              {msg.role === "system" && <span className="msg-avatar">✅</span>}
              {msg.role === "error" && <span className="msg-avatar">⚠️</span>}
              <div className="msg-bubble">
                <pre className="msg-text">{msg.text}</pre>
              </div>
            </div>
          ))}
          {loading && (
            <div className="message message-assistant">
              <span className="msg-avatar">🤖</span>
              <div className="msg-bubble">
                <span className="typing-indicator">
                  <span /><span /><span />
                </span>
              </div>
            </div>
          )}
          <div ref={bottomRef} />
        </div>

        <form className="chat-input-bar" onSubmit={handleSend}>
          <input
            className="chat-input"
            value={input}
            onChange={(e) => setInput(e.target.value)}
            placeholder={
              selectedDoc
                ? "Ask a question about your document…"
                : "Ask across all documents…"
            }
            disabled={loading}
          />
          <button className="send-btn" type="submit" disabled={loading || !input.trim()}>
            Send ↑
          </button>
        </form>
      </main>
    </div>
  );
}

export default App;
