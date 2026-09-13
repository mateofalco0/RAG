import { useEffect, useRef, useState } from "react";
import { deleteDocument, listDocuments, uploadDocument, type DocumentInfo } from "../api";

export function DocumentManager() {
  const [documents, setDocuments] = useState<DocumentInfo[]>([]);
  const [isUploading, setIsUploading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const fileInputRef = useRef<HTMLInputElement>(null);

  async function refresh() {
    try {
      const docs = await listDocuments();
      setDocuments(docs);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load documents.");
    }
  }

  useEffect(() => {
    refresh();
  }, []);

  async function handleFileSelected(event: React.ChangeEvent<HTMLInputElement>) {
    const file = event.target.files?.[0];
    if (!file) return;

    setIsUploading(true);
    setError(null);

    try {
      await uploadDocument(file);
      await refresh();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Upload failed.");
    } finally {
      setIsUploading(false);
      if (fileInputRef.current) fileInputRef.current.value = "";
    }
  }

  async function handleDelete(source: string) {
    setError(null);
    try {
      await deleteDocument(source);
      await refresh();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Delete failed.");
    }
  }

  return (
    <div className="document-manager">
      <h2>Documents</h2>

      <label className="upload-button">
        {isUploading ? "Uploading..." : "Upload PDF or Markdown"}
        <input
          ref={fileInputRef}
          type="file"
          accept=".pdf,.md,.markdown"
          onChange={handleFileSelected}
          disabled={isUploading}
          hidden
        />
      </label>

      {error && <p className="chat-error">{error}</p>}

      {documents.length === 0 ? (
        <p className="chat-empty">No documents ingested yet.</p>
      ) : (
        <ul className="document-list">
          {documents.map((doc) => (
            <li key={doc.source}>
              <div>
                <strong>{doc.source}</strong>
                <span className="document-meta">{doc.chunk_count} chunks</span>
              </div>
              <button onClick={() => handleDelete(doc.source)} className="delete-button">
                Delete
              </button>
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}
