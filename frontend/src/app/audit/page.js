'use client';

import { useState } from 'react';
import { generateAuditBriefing } from '../../lib/api';

export default function AuditPage() {
  const [regulatoryBody, setRegulatoryBody] = useState('fda');
  const [result, setResult] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);

  async function handleGenerate() {
    setLoading(true);
    setError(null);
    setResult(null);

    try {
      const response = await generateAuditBriefing(regulatoryBody);
      setResult(response);
    } catch (err) {
      setError('Failed to generate audit briefing. Ensure all backend services (FastAPI, llama.cpp, OpenSearch, Ollama) are running.');
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="page-container">
      <div className="page-title">Audit Readiness Briefing</div>
      <div className="page-subtitle">Generate comprehensive pre-audit risk briefings based on your facility data</div>

      {/* Controls */}
      <div className="card" style={{ marginBottom: 28 }}>
        <div className="card-title">Generate Briefing</div>
        <div style={{ display: 'flex', gap: 16, alignItems: 'flex-end' }}>
          <div style={{ flex: 1 }}>
            <label style={{ display: 'block', fontSize: '0.8rem', color: 'var(--text-secondary)', marginBottom: 6 }}>Target Regulatory Body</label>
            <select
              value={regulatoryBody}
              onChange={(e) => setRegulatoryBody(e.target.value)}
              style={{
                width: '100%', padding: '10px 16px', background: 'var(--bg-tertiary)',
                border: '1px solid var(--border-primary)', borderRadius: 'var(--radius-md)',
                color: 'var(--text-primary)', fontFamily: 'Inter, sans-serif', fontSize: '0.85rem', outline: 'none',
              }}
            >
              <option value="fda">FDA (United States)</option>
              <option value="who">WHO (World Health Organization)</option>
              <option value="mhra">MHRA (United Kingdom)</option>
              <option value="cdsco">CDSCO (India)</option>
            </select>
          </div>
          <button className="btn btn-primary" onClick={handleGenerate} disabled={loading} style={{ padding: '10px 32px' }}>
            {loading ? 'Analyzing facility data...' : 'Generate Briefing'}
          </button>
        </div>
        {error && <p style={{ color: 'var(--status-critical)', fontSize: '0.8rem', marginTop: 12 }}>{error}</p>}
      </div>

      {/* Result */}
      {result && (
        <div style={{ animation: 'messageIn 0.3s ease-out' }}>
          {/* Score Header */}
          <div className="card" style={{ marginBottom: 20, display: 'flex', alignItems: 'center', gap: 24 }}>
            <div style={{ textAlign: 'center', minWidth: 120 }}>
              <div style={{
                fontSize: '3rem', fontWeight: 800, letterSpacing: '-0.03em', lineHeight: 1,
                color: result.audit_readiness_score >= 80 ? 'var(--status-success)' :
                       result.audit_readiness_score >= 60 ? 'var(--status-warning)' : 'var(--status-critical)',
              }}>
                {result.audit_readiness_score}
              </div>
              <div style={{ fontSize: '0.7rem', color: 'var(--text-muted)', textTransform: 'uppercase', letterSpacing: '0.06em', marginTop: 4 }}>Readiness Score</div>
            </div>
            <div style={{ flex: 1, borderLeft: '1px solid var(--border-primary)', paddingLeft: 24 }}>
              <div style={{ fontSize: '0.85rem', fontWeight: 600, color: 'var(--text-primary)', marginBottom: 4 }}>
                {result.regulatory_body.toUpperCase()} Audit Readiness Briefing
              </div>
              <div style={{ fontSize: '0.8rem', color: 'var(--text-secondary)' }}>
                Generated: {new Date(result.generated_at).toLocaleString()} | Model: {result.model_used} | {result.generation_time_ms}ms
              </div>
            </div>
          </div>

          {/* Score Breakdown */}
          {result.score_breakdown && (
            <div className="card" style={{ marginBottom: 20 }}>
              <div className="card-title">Score Breakdown</div>
              <div style={{ display: 'grid', gridTemplateColumns: 'repeat(5, 1fr)', gap: 12 }}>
                {[
                  { label: 'Overdue CAPAs', value: result.score_breakdown.overdue_capa_score },
                  { label: 'Repeat Root Causes', value: result.score_breakdown.repeat_root_cause_score },
                  { label: 'SOP Reviews', value: result.score_breakdown.sop_review_score },
                  { label: 'Critical Deviations', value: result.score_breakdown.open_critical_score },
                  { label: 'Open Deviations', value: result.score_breakdown.open_deviation_score },
                ].map((item, i) => (
                  <div key={i} style={{ textAlign: 'center', padding: '12px 8px', background: 'var(--bg-tertiary)', borderRadius: 'var(--radius-md)' }}>
                    <div style={{
                      fontSize: '1.5rem', fontWeight: 700,
                      color: item.value >= 80 ? 'var(--status-success)' : item.value >= 60 ? 'var(--status-warning)' : 'var(--status-critical)',
                    }}>
                      {item.value}
                    </div>
                    <div style={{ fontSize: '0.65rem', color: 'var(--text-muted)', textTransform: 'uppercase', letterSpacing: '0.04em', marginTop: 4 }}>{item.label}</div>
                  </div>
                ))}
              </div>
            </div>
          )}

          {/* Briefing Text */}
          <div className="card" style={{ marginBottom: 20 }}>
            <div className="card-title">Full Briefing</div>
            <div style={{ whiteSpace: 'pre-wrap', lineHeight: 1.8, color: 'var(--text-secondary)', fontSize: '0.875rem' }}>
              {result.briefing_text}
            </div>
          </div>

          {/* Open Items */}
          {result.open_items && result.open_items.length > 0 && (
            <div className="card" style={{ marginBottom: 20 }}>
              <div className="card-title">Open Items ({result.open_items.length})</div>
              <table className="data-table">
                <thead>
                  <tr>
                    <th>ID</th>
                    <th>Type</th>
                    <th>Description</th>
                    <th>Severity</th>
                    <th>Days Open</th>
                    <th>Status</th>
                  </tr>
                </thead>
                <tbody>
                  {result.open_items.map((item, i) => (
                    <tr key={i}>
                      <td style={{ fontWeight: 600, fontFamily: 'monospace', color: 'var(--text-primary)' }}>{item.id}</td>
                      <td><span className="status-badge info">{item.type}</span></td>
                      <td>{item.description}</td>
                      <td><span className={`status-badge ${item.severity}`}>{item.severity}</span></td>
                      <td style={{ fontWeight: 600, color: item.days_open > 30 ? 'var(--status-critical)' : 'var(--text-primary)' }}>{item.days_open}d</td>
                      <td><span className={`status-badge ${item.overdue ? 'overdue' : 'success'}`}>{item.overdue ? 'Overdue' : 'On Track'}</span></td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}

          {/* SOP Alerts */}
          {result.sop_alerts && result.sop_alerts.length > 0 && (
            <div className="card" style={{ marginBottom: 20 }}>
              <div className="card-title">SOP Review Alerts ({result.sop_alerts.length})</div>
              <table className="data-table">
                <thead>
                  <tr>
                    <th>SOP Number</th>
                    <th>Title</th>
                    <th>Version</th>
                    <th>Last Reviewed</th>
                    <th>Months Overdue</th>
                    <th>Status</th>
                  </tr>
                </thead>
                <tbody>
                  {result.sop_alerts.map((alert, i) => (
                    <tr key={i}>
                      <td style={{ fontWeight: 600, fontFamily: 'monospace', color: 'var(--text-primary)' }}>{alert.sop_number}</td>
                      <td>{alert.title}</td>
                      <td>{alert.version}</td>
                      <td style={{ color: 'var(--text-muted)' }}>{alert.last_reviewed}</td>
                      <td style={{ fontWeight: 600, color: alert.months_overdue > 6 ? 'var(--status-critical)' : 'var(--status-warning)' }}>{alert.months_overdue}</td>
                      <td><span className={`status-badge ${alert.status === 'red' ? 'critical' : 'warning'}`}>{alert.status === 'red' ? 'Urgent' : 'Due'}</span></td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </div>
      )}
    </div>
  );
}
