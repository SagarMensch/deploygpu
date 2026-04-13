'use client';

import { useState, useEffect } from 'react';
import { fetchKPIs, fetchTrends, fetchOpenItems } from '../lib/api';

export default function DashboardPage() {
  const [kpis, setKpis] = useState(null);
  const [trends, setTrends] = useState(null);
  const [openItems, setOpenItems] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  useEffect(() => {
    loadDashboard();
  }, []);

  async function loadDashboard() {
    try {
      const [kpiData, trendData, itemsData] = await Promise.all([
        fetchKPIs(),
        fetchTrends(),
        fetchOpenItems(),
      ]);
      setKpis(kpiData);
      setTrends(trendData);
      setOpenItems(itemsData.items || []);
    } catch (err) {
      setError('Failed to connect to PharmaOps API. Ensure backend services are running.');
      console.error('Dashboard load error:', err);
    } finally {
      setLoading(false);
    }
  }

  if (loading) {
    return (
      <div className="page-container">
        <div className="page-title">Audit Readiness Dashboard</div>
        <div className="page-subtitle">Connecting to PharmaOps services...</div>
        <div className="kpi-grid">
          {[1, 2, 3, 4].map((i) => (
            <div key={i} className="kpi-card">
              <div className="loading-skeleton" style={{ height: 20, width: '60%', marginBottom: 8 }}></div>
              <div className="loading-skeleton" style={{ height: 40, width: '40%' }}></div>
            </div>
          ))}
        </div>
      </div>
    );
  }

  if (error) {
    return (
      <div className="page-container">
        <div className="page-title">Audit Readiness Dashboard</div>
        <div className="card" style={{ marginTop: 20, textAlign: 'center', padding: 48 }}>
          <p style={{ color: 'var(--status-critical)', fontSize: '1rem', fontWeight: 600, marginBottom: 12 }}>
            Service Unavailable
          </p>
          <p style={{ color: 'var(--text-secondary)', fontSize: '0.9rem', marginBottom: 20 }}>{error}</p>
          <button className="btn btn-primary" onClick={() => { setError(null); setLoading(true); loadDashboard(); }}>
            Retry Connection
          </button>
        </div>
      </div>
    );
  }

  if (!kpis) return null;

  const scoreColor = kpis.audit_readiness_score >= 80 ? 'var(--status-success)' :
                      kpis.audit_readiness_score >= 60 ? 'var(--status-warning)' :
                      'var(--status-critical)';

  const circumference = 2 * Math.PI * 85;
  const dashOffset = circumference - (kpis.audit_readiness_score / 100) * circumference;

  return (
    <div className="page-container">
      <div className="page-title">Audit Readiness Dashboard</div>
      <div className="page-subtitle">Real-time GMP compliance posture for all product lines</div>

      {/* Audit Score + KPIs Row */}
      <div style={{ display: 'grid', gridTemplateColumns: '320px 1fr', gap: 20, marginBottom: 28 }}>
        <div className="card" style={{ display: 'flex', flexDirection: 'column', alignItems: 'center', padding: 32 }}>
          <div className="card-title">Audit Readiness Score</div>
          <div className="audit-gauge">
            <svg width="200" height="200" viewBox="0 0 200 200">
              <circle className="audit-gauge-bg" cx="100" cy="100" r="85" />
              <circle
                className="audit-gauge-fill"
                cx="100" cy="100" r="85"
                stroke={scoreColor}
                strokeDasharray={circumference}
                strokeDashoffset={dashOffset}
              />
            </svg>
            <div className="audit-gauge-value">
              <div className="audit-gauge-number" style={{ color: scoreColor }}>
                {kpis.audit_readiness_score}
              </div>
              <div className="audit-gauge-label">out of 100</div>
            </div>
          </div>
          <p style={{ fontSize: '0.8rem', color: 'var(--text-secondary)', textAlign: 'center', marginTop: 12, lineHeight: 1.5 }}>
            {kpis.score_rationale}
          </p>
        </div>

        <div className="kpi-grid" style={{ gridTemplateColumns: 'repeat(2, 1fr)' }}>
          <div className="kpi-card">
            <div className="kpi-label">Open Deviations</div>
            <div className={`kpi-value ${kpis.open_deviations > 5 ? 'warning' : ''}`}>{kpis.open_deviations}</div>
            <div className="kpi-change">{kpis.critical_deviations} critical</div>
          </div>
          <div className="kpi-card">
            <div className="kpi-label">Overdue CAPAs</div>
            <div className={`kpi-value ${kpis.overdue_capas > 2 ? 'critical' : ''}`}>{kpis.overdue_capas}</div>
            <div className="kpi-change">of {kpis.total_capas} total</div>
          </div>
          <div className="kpi-card">
            <div className="kpi-label">SOP Review Alerts</div>
            <div className={`kpi-value ${kpis.sop_review_alerts > 2 ? 'warning' : ''}`}>{kpis.sop_review_alerts}</div>
            <div className="kpi-change">overdue for periodic review</div>
          </div>
          <div className="kpi-card">
            <div className="kpi-label">Repeat Root Causes</div>
            <div className={`kpi-value ${kpis.repeat_root_causes > 1 ? 'critical' : ''}`}>{kpis.repeat_root_causes}</div>
            <div className="kpi-change">patterns identified</div>
          </div>
        </div>
      </div>

      {/* Charts Row */}
      {trends && (
        <div className="charts-grid">
          <div className="chart-card">
            <div className="card-title">Deviation Trend (6 Months)</div>
            {trends.deviation_trends && trends.deviation_trends.length > 0 ? (
              <div style={{ display: 'flex', alignItems: 'flex-end', gap: 12, height: 200, paddingTop: 20 }}>
                {trends.deviation_trends.map((point, i) => {
                  const maxVal = Math.max(...trends.deviation_trends.map(p => p.value), 1);
                  return (
                    <div key={i} style={{ flex: 1, display: 'flex', flexDirection: 'column', alignItems: 'center', gap: 8 }}>
                      <span style={{ fontSize: '0.75rem', fontWeight: 600, color: 'var(--text-primary)' }}>{point.value}</span>
                      <div style={{
                        width: '100%',
                        height: `${(point.value / maxVal) * 140}px`,
                        background: 'var(--accent-gradient)',
                        borderRadius: '6px 6px 0 0',
                        minHeight: 4,
                      }} />
                      <span style={{ fontSize: '0.65rem', color: 'var(--text-muted)' }}>{point.date}</span>
                    </div>
                  );
                })}
              </div>
            ) : (
              <p style={{ color: 'var(--text-muted)', fontSize: '0.85rem', padding: '40px 0', textAlign: 'center' }}>
                No deviation data yet. Upload deviation reports to see trends.
              </p>
            )}
          </div>

          <div className="chart-card">
            <div className="card-title">Root Cause Distribution</div>
            {trends.root_cause_distribution && trends.root_cause_distribution.length > 0 ? (
              <div style={{ display: 'flex', flexDirection: 'column', gap: 12, paddingTop: 12 }}>
                {trends.root_cause_distribution.map((item, i) => {
                  const colors = ['#06b6d4', '#0ea5e9', '#3b82f6', '#8b5cf6', '#64748b'];
                  return (
                    <div key={i} style={{ display: 'flex', alignItems: 'center', gap: 12 }}>
                      <span style={{ width: 100, fontSize: '0.8rem', color: 'var(--text-secondary)' }}>{item.category}</span>
                      <div style={{ flex: 1, height: 24, background: 'var(--bg-tertiary)', borderRadius: 6, overflow: 'hidden' }}>
                        <div style={{
                          width: `${item.percentage}%`,
                          height: '100%',
                          background: colors[i % colors.length],
                          borderRadius: 6,
                          display: 'flex',
                          alignItems: 'center',
                          paddingLeft: 8,
                        }}>
                          <span style={{ fontSize: '0.7rem', fontWeight: 600, color: 'white' }}>{item.count}</span>
                        </div>
                      </div>
                      <span style={{ width: 40, fontSize: '0.75rem', color: 'var(--text-muted)', textAlign: 'right' }}>{item.percentage}%</span>
                    </div>
                  );
                })}
              </div>
            ) : (
              <p style={{ color: 'var(--text-muted)', fontSize: '0.85rem', padding: '40px 0', textAlign: 'center' }}>
                No root cause data yet. Upload deviation reports to see distribution.
              </p>
            )}
          </div>
        </div>
      )}

      {/* Open Items Table */}
      <div className="card" style={{ marginBottom: 28 }}>
        <div className="card-title">Open Items Tracker</div>
        {openItems.length > 0 ? (
          <table className="data-table">
            <thead>
              <tr>
                <th>ID</th>
                <th>Type</th>
                <th>Description</th>
                <th>Severity</th>
                <th>Days Open</th>
                <th>Team</th>
                <th>Status</th>
              </tr>
            </thead>
            <tbody>
              {openItems.map((item, i) => (
                <tr key={i}>
                  <td style={{ fontWeight: 600, color: 'var(--text-primary)', fontFamily: 'monospace' }}>{item.id}</td>
                  <td><span className={`status-badge ${item.type === 'deviation' ? 'info' : 'processing'}`}>{item.type}</span></td>
                  <td>{item.description}</td>
                  <td><span className={`status-badge ${item.severity}`}>{item.severity}</span></td>
                  <td style={{ fontWeight: 600, color: item.days_open > 30 ? 'var(--status-critical)' : 'var(--text-primary)' }}>{item.days_open}d</td>
                  <td style={{ color: 'var(--text-secondary)' }}>{item.responsible_team}</td>
                  <td><span className={`status-badge ${item.overdue ? 'overdue' : 'success'}`}>{item.overdue ? 'Overdue' : 'On Track'}</span></td>
                </tr>
              ))}
            </tbody>
          </table>
        ) : (
          <p style={{ color: 'var(--text-muted)', fontSize: '0.85rem', padding: '24px 0', textAlign: 'center' }}>
            No open items. Upload deviation and CAPA documents to track them.
          </p>
        )}
      </div>
    </div>
  );
}
