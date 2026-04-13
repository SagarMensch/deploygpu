'use client';

import { useState, useEffect, useCallback } from 'react';
import { fetchDocuments, deleteDocument, uploadDocuments, checkIngestStatus } from '../../lib/api';

export default function DocumentsPage() {
  const [documents, setDocuments] = useState([]);
  const [total, setTotal] = useState(0);
  const [page, setPage] = useState(1);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [uploading, setUploading] = useState(false);
  const [uploadProgress, setUploadProgress] = useState(null);
  const [dragActive, setDragActive] = useState(false);

  useEffect(() => {
    loadDocuments();
  }, [page]);

  async function loadDocuments() {
    try {
      const data = await fetchDocuments(page, 20);
      setDocuments(data.documents || []);
      setTotal(data.total || 0);
      setError(null);
    } catch (err) {
      setError('Failed to connect to PharmaOps API. Ensure backend services are running.');
    } finally {
      setLoading(false);
    }
  }

  async function handleDelete(docId, filename) {
    if (!confirm(`Delete "${filename}" and all its indexed chunks?`)) return;
    try {
      await deleteDocument(docId);
      loadDocuments();
    } catch (err) {
      alert('Failed to delete document.');
    }
  }

  async function handleUpload(files) {
    if (!files || files.length === 0) return;
    setUploading(true);
    setUploadProgress(null);

    try {
      const result = await uploadDocuments(Array.from(files));
      setUploadProgress({ jobId: result.job_id, status: 'processing', message: result.message });

      // Poll for completion
      const pollInterval = setInterval(async () => {
        try {
          const status = await checkIngestStatus(result.job_id);
          setUploadProgress({
            jobId: result.job_id,
            status: status.status,
            message: `${status.processed_files}/${status.total_files} files processed`,
            progress: status.progress_percent,
          });
          if (status.status === 'complete' || status.status === 'failed') {
            clearInterval(pollInterval);
            setUploading(false);
            loadDocuments();
          }
        } catch {
          clearInterval(pollInterval);
          setUploading(false);
        }
      }, 2000);
    } catch (err) {
      setError('Failed to upload documents. Ensure backend services are running.');
      setUploading(false);
    }
  }

  function handleDrop(e) {
    e.preventDefault();
    setDragActive(false);
    handleUpload(e.dataTransfer.files);
  }

  function handleDragOver(e) {
    e.preventDefault();
    setDragActive(true);
  }

  function handleDragLeave() {
    setDragActive(false);
  }

  if (error && documents.length === 0) {
    return (
      <div className="page-container">
        <div className="page-title">Document Management</div>
        <div className="card" style={{ marginTop: 20, textAlign: 'center', padding: 48 }}>
          <p style={{ color: 'var(--status-critical)', fontSize: '1rem', fontWeight: 600, marginBottom: 12 }}>Service Unavailable</p>
          <p style={{ color: 'var(--text-secondary)', fontSize: '0.9rem', marginBottom: 20 }}>{error}</p>
          <button className="btn btn-primary" onClick={() => { setError(null); setLoading(true); loadDocuments(); }}>Retry Connection</button>
        </div>
      </div>
    );
  }

  return (
    <div className="page-container">
      <div className="page-title">Document Management</div>
      <div className="page-subtitle">Upload, manage, and index GMP documents for the knowledge base</div>

      {/* Upload Zone */}
      <div
        className={`upload-zone ${dragActive ? 'active' : ''}`}
        onDrop={handleDrop}
        onDragOver={handleDragOver}
        onDragLeave={handleDragLeave}
        onClick={() => document.getElementById('file-input').click()}
        style={{ marginBottom: 28 }}
      >
        <input
          id="file-input"
          type="file"
          multiple
          accept=".pdf,.docx,.doc,.txt,.xlsx"
          style={{ display: 'none' }}
          onChange={(e) => handleUpload(e.target.files)}
        />
        <h3>{uploading ? 'Processing...' : 'Drop files here or click to upload'}</h3>
        <p>Supported formats: PDF, DOCX, TXT, XLSX. Files will be parsed by Docling OCR, chunked, embedded, and indexed in OpenSearch.</p>
      </div>

      {/* Upload Progress */}
      {uploadProgress && (
        <div className="card" style={{ marginBottom: 20, display: 'flex', alignItems: 'center', gap: 16 }}>
          <span className={`status-badge ${uploadProgress.status === 'complete' ? 'success' : uploadProgress.status === 'failed' ? 'critical' : 'processing'}`}>
            {uploadProgress.status}
          </span>
          <span style={{ flex: 1, color: 'var(--text-secondary)', fontSize: '0.85rem' }}>{uploadProgress.message}</span>
          {uploadProgress.progress !== undefined && (
            <div style={{ width: 200, height: 6, background: 'var(--bg-tertiary)', borderRadius: 3, overflow: 'hidden' }}>
              <div style={{ width: `${uploadProgress.progress}%`, height: '100%', background: 'var(--accent-gradient)', borderRadius: 3, transition: 'width 0.3s ease' }} />
            </div>
          )}
        </div>
      )}

      {/* Documents Table */}
      <div className="card">
        <div className="card-title">Indexed Documents ({total} total)</div>
        {loading ? (
          <div style={{ padding: 40, textAlign: 'center' }}>
            <div className="loading-skeleton" style={{ height: 20, width: '60%', margin: '0 auto 12px' }}></div>
            <div className="loading-skeleton" style={{ height: 20, width: '80%', margin: '0 auto 12px' }}></div>
            <div className="loading-skeleton" style={{ height: 20, width: '70%', margin: '0 auto' }}></div>
          </div>
        ) : documents.length > 0 ? (
          <>
            <table className="data-table">
              <thead>
                <tr>
                  <th>Filename</th>
                  <th>Type</th>
                  <th>Status</th>
                  <th>Chunks</th>
                  <th>Batch</th>
                  <th>Severity</th>
                  <th>Uploaded</th>
                  <th>Actions</th>
                </tr>
              </thead>
              <tbody>
                {documents.map((doc) => (
                  <tr key={doc.id}>
                    <td style={{ fontWeight: 500, color: 'var(--text-primary)', maxWidth: 300, overflow: 'hidden', textOverflow: 'ellipsis' }}>{doc.filename}</td>
                    <td><span className="status-badge info">{doc.doc_type || 'pending'}</span></td>
                    <td><span className={`status-badge ${doc.status}`}>{doc.status}</span></td>
                    <td style={{ fontFamily: 'monospace' }}>{doc.chunk_count}</td>
                    <td style={{ fontFamily: 'monospace', color: 'var(--text-secondary)' }}>{doc.batch_number || '-'}</td>
                    <td>{doc.severity ? <span className={`status-badge ${doc.severity}`}>{doc.severity}</span> : '-'}</td>
                    <td style={{ color: 'var(--text-muted)', fontSize: '0.8rem' }}>
                      {doc.created_at ? new Date(doc.created_at).toLocaleDateString() : '-'}
                    </td>
                    <td>
                      <button className="btn btn-danger" style={{ padding: '4px 10px', fontSize: '0.7rem' }} onClick={() => handleDelete(doc.id, doc.filename)}>
                        Delete
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>

            {/* Pagination */}
            {total > 20 && (
              <div style={{ display: 'flex', justifyContent: 'center', gap: 8, padding: '16px 0' }}>
                <button className="btn btn-secondary" disabled={page <= 1} onClick={() => setPage(page - 1)}>Previous</button>
                <span style={{ padding: '10px 16px', color: 'var(--text-secondary)', fontSize: '0.85rem' }}>Page {page} of {Math.ceil(total / 20)}</span>
                <button className="btn btn-secondary" disabled={page >= Math.ceil(total / 20)} onClick={() => setPage(page + 1)}>Next</button>
              </div>
            )}
          </>
        ) : (
          <p style={{ color: 'var(--text-muted)', fontSize: '0.85rem', padding: '40px 0', textAlign: 'center' }}>
            No documents indexed yet. Upload GMP documents (deviation reports, SOPs, CAPAs, batch records) to get started.
          </p>
        )}
      </div>
    </div>
  );
}
