/**
 * PharmaOps Intelligence -- API Client
 * Handles all backend API communication.
 */

const API_URL = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000';
const API_KEY = 'pharmaops-dev-key-2026';

const headers = {
  'X-API-Key': API_KEY,
  'Content-Type': 'application/json',
};

export async function fetchKPIs() {
  const res = await fetch(`${API_URL}/api/dashboard/kpis`, { headers });
  if (!res.ok) throw new Error('Failed to fetch KPIs');
  return res.json();
}

export async function fetchTrends() {
  const res = await fetch(`${API_URL}/api/dashboard/trends`, { headers });
  if (!res.ok) throw new Error('Failed to fetch trends');
  return res.json();
}

export async function fetchOpenItems() {
  const res = await fetch(`${API_URL}/api/dashboard/open-items`, { headers });
  if (!res.ok) throw new Error('Failed to fetch open items');
  return res.json();
}

export async function fetchSOPAlerts() {
  const res = await fetch(`${API_URL}/api/dashboard/sop-alerts`, { headers });
  if (!res.ok) throw new Error('Failed to fetch SOP alerts');
  return res.json();
}

export async function fetchDocuments(page = 1, pageSize = 20) {
  const res = await fetch(
    `${API_URL}/api/documents?page=${page}&page_size=${pageSize}`,
    { headers }
  );
  if (!res.ok) throw new Error('Failed to fetch documents');
  return res.json();
}

export async function deleteDocument(docId) {
  const res = await fetch(`${API_URL}/api/documents/${docId}`, {
    method: 'DELETE',
    headers,
  });
  if (!res.ok) throw new Error('Failed to delete document');
  return res.json();
}

export async function uploadDocuments(files) {
  const formData = new FormData();
  files.forEach((file) => formData.append('files', file));

  const res = await fetch(`${API_URL}/api/ingest`, {
    method: 'POST',
    headers: { 'X-API-Key': API_KEY },
    body: formData,
  });
  if (!res.ok) throw new Error('Failed to upload documents');
  return res.json();
}

export async function checkIngestStatus(jobId) {
  const res = await fetch(`${API_URL}/api/ingest/${jobId}`, { headers });
  if (!res.ok) throw new Error('Failed to check ingest status');
  return res.json();
}

export async function streamQuery(query, filters = {}, onToken, onCitations, onComplete) {
  const body = { query, top_k: 5, ...filters };

  const res = await fetch(`${API_URL}/api/query`, {
    method: 'POST',
    headers,
    body: JSON.stringify(body),
  });

  if (!res.ok) throw new Error('Query failed');

  const reader = res.body.getReader();
  const decoder = new TextDecoder();
  let buffer = '';

  while (true) {
    const { done, value } = await reader.read();
    if (done) break;

    buffer += decoder.decode(value, { stream: true });
    const lines = buffer.split('\n');
    buffer = lines.pop() || '';

    for (const line of lines) {
      if (line.startsWith('data: ')) {
        try {
          const data = JSON.parse(line.slice(6));
          if (data.type === 'token' && onToken) onToken(data.data);
          if (data.type === 'citations' && onCitations) onCitations(data.data);
          if (data.type === 'complete' && onComplete) onComplete(data.data);
        } catch {
          // skip malformed SSE
        }
      }
    }
  }
}

export async function generateCAPA(deviationDescription, options = {}) {
  const res = await fetch(`${API_URL}/api/capa/draft`, {
    method: 'POST',
    headers,
    body: JSON.stringify({
      deviation_description: deviationDescription,
      ...options,
    }),
  });
  if (!res.ok) throw new Error('CAPA generation failed');
  return res.json();
}

export async function generateAuditBriefing(regulatoryBody = 'fda') {
  const res = await fetch(`${API_URL}/api/audit/briefing`, {
    method: 'POST',
    headers,
    body: JSON.stringify({ regulatory_body: regulatoryBody }),
  });
  if (!res.ok) throw new Error('Audit briefing generation failed');
  return res.json();
}

export async function fetchHealth() {
  const res = await fetch(`${API_URL}/health`);
  if (!res.ok) throw new Error('Health check failed');
  return res.json();
}
