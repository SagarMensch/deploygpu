'use client';

import { useState } from 'react';
import { generateCAPA } from '../../lib/api';

export default function CAPAPage() {
  const [description, setDescription] = useState('');
  const [batchNumber, setBatchNumber] = useState('');
  const [productLine, setProductLine] = useState('');
  const [result, setResult] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');

  async function handleGenerate() {
    if (description.length < 20) {
      setError('Deviation description must be at least 20 characters.');
      return;
    }
    setError('');
    setLoading(true);
    setResult(null);

    try {
      const response = await generateCAPA(description, {
        batch_number: batchNumber || undefined,
        product_line: productLine || undefined,
      });
      setResult(response);
    } catch (err) {
      setError('Failed to generate CAPA. Ensure all backend services (FastAPI, llama.cpp, OpenSearch, Ollama) are running.');
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="page-container">
      <div className="page-title">CAPA Drafting</div>
      <div className="page-subtitle">Auto-generate structured Corrective and Preventive Action plans from deviation descriptions</div>

      <div className="capa-form">
        <div className="card">
          <div className="card-title">Deviation Description</div>
          <textarea
            className="capa-textarea"
            value={description}
            onChange={(e) => setDescription(e.target.value)}
            placeholder="Describe the deviation event in detail. Include batch number, equipment, product line, test results, and any observations."
          />
          <div style={{ display: 'flex', gap: 12, marginTop: 16 }}>
            <input
              type="text"
              value={batchNumber}
              onChange={(e) => setBatchNumber(e.target.value)}
              placeholder="Batch Number (optional)"
              style={{
                flex: 1, padding: '10px 16px', background: 'var(--bg-tertiary)',
                border: '1px solid var(--border-primary)', borderRadius: 'var(--radius-md)',
                color: 'var(--text-primary)', fontFamily: 'Inter, sans-serif', fontSize: '0.85rem', outline: 'none',
              }}
            />
            <select
              value={productLine}
              onChange={(e) => setProductLine(e.target.value)}
              style={{
                flex: 1, padding: '10px 16px', background: 'var(--bg-tertiary)',
                border: '1px solid var(--border-primary)', borderRadius: 'var(--radius-md)',
                color: 'var(--text-primary)', fontFamily: 'Inter, sans-serif', fontSize: '0.85rem', outline: 'none',
              }}
            >
              <option value="">Product Line (optional)</option>
              <option value="Product Line A">Product Line A</option>
              <option value="Product Line B">Product Line B</option>
              <option value="Product Line C">Product Line C</option>
            </select>
          </div>
          {error && <p style={{ color: 'var(--status-critical)', fontSize: '0.8rem', marginTop: 8 }}>{error}</p>}
          <button
            className="btn btn-primary"
            onClick={handleGenerate}
            disabled={loading || description.length < 20}
            style={{ marginTop: 16, width: '100%', padding: 14 }}
          >
            {loading ? 'Generating CAPA Draft...' : 'Generate CAPA Draft'}
          </button>
        </div>

        {result && (
          <div className="capa-result" style={{ animation: 'messageIn 0.3s ease-out' }}>
            <div style={{ padding: '16px 24px', background: 'rgba(6, 182, 212, 0.05)', borderBottom: '1px solid var(--border-primary)', display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
              <span style={{ fontSize: '0.85rem', fontWeight: 600, color: 'var(--text-primary)' }}>CAPA Draft: {result.capa_id}</span>
              <span style={{ fontSize: '0.7rem', color: 'var(--text-muted)' }}>Generated in {result.generation_time_ms}ms | Model: {result.model_used}</span>
            </div>

            <div className="capa-section">
              <div className="capa-section-title">1. Deviation Summary</div>
              <div className="capa-section-content">{result.deviation_summary}</div>
            </div>

            <div className="capa-section">
              <div className="capa-section-title">2. Immediate Containment</div>
              <div className="capa-section-content">{result.immediate_containment}</div>
            </div>

            <div className="capa-section">
              <div className="capa-section-title">3. Root Cause Analysis (5-Why)</div>
              <div className="why-chain">
                {result.root_cause_analysis && Object.entries(result.root_cause_analysis).map(([key, value], i) => (
                  <div key={key} className="why-step">
                    <div className="why-number">{i + 1}</div>
                    <div className="why-content">
                      <div className="why-label">Why {i + 1}: {['Immediate Cause', 'Contributing Factor', 'Underlying Cause', 'System Gap', 'Root Cause'][i]}</div>
                      <div className="why-text">{value}</div>
                    </div>
                  </div>
                ))}
              </div>
            </div>

            <div className="capa-section">
              <div className="capa-section-title">4. Corrective Action</div>
              <div className="capa-section-content">{result.corrective_action}</div>
            </div>

            <div className="capa-section">
              <div className="capa-section-title">5. Preventive Action</div>
              <div className="capa-section-content">{result.preventive_action}</div>
            </div>

            <div className="capa-section">
              <div className="capa-section-title">6. Effectiveness Check</div>
              <div className="capa-section-content">{result.effectiveness_check}</div>
            </div>

            <div className="capa-section">
              <div className="capa-section-title">7. Regulatory References</div>
              <div className="capa-section-content">{result.regulatory_references}</div>
            </div>

            {result.similar_deviations && result.similar_deviations.length > 0 && (
              <div className="capa-section">
                <div className="capa-section-title">Referenced Similar Deviations</div>
                <div className="capa-section-content">
                  {result.similar_deviations.map((d, i) => (
                    <div key={i} style={{ marginBottom: 4, fontSize: '0.8rem' }}>
                      - {d.filename} (Batch: {d.batch_number || 'N/A'}, Root Cause: {d.root_cause || 'N/A'})
                    </div>
                  ))}
                </div>
              </div>
            )}
          </div>
        )}
      </div>
    </div>
  );
}
