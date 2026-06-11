import { useState, useEffect } from 'react';
import axios from 'axios';
import { 
  BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, Legend, ResponsiveContainer, 
  PieChart, Pie, Cell 
} from 'recharts';
import { 
  Users, Percent, UserCheck, AlertTriangle, ShieldAlert, FileText, 
  CheckCircle2, XCircle, Ban, Mail, ShieldAlert as GuardIcon
} from 'lucide-react';

export default function DashboardOverview() {
  const [kpis, setKpis] = useState(null);
  const [workers, setWorkers] = useState([]);
  const [auditLogs, setAuditLogs] = useState([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    fetchData();
  }, []);

  const fetchData = async () => {
    try {
      const [kpiRes, workersRes, auditRes] = await Promise.all([
        axios.get('http://localhost:8000/api/kpis'),
        axios.get('http://localhost:8000/api/workers?limit=300'),
        axios.get('http://localhost:8000/api/audit-logs')
      ]);
      setKpis(kpiRes.data);
      setWorkers(workersRes.data);
      setAuditLogs(auditRes.data);
      setLoading(false);
    } catch (error) {
      console.error("Error fetching data:", error);
      setLoading(false);
    }
  };

  if (loading) {
    return (
      <div className="loading-container">
        <div className="spinner"></div>
        <h3>Loading Dashboard Overview...</h3>
      </div>
    );
  }

  const riskCounts = workers.reduce((acc, w) => {
    acc[w.risk_category] = (acc[w.risk_category] || 0) + 1;
    return acc;
  }, {});

  // Extract alerts dynamically
  const alerts = [];
  workers.forEach(w => {
    if (w.status === 'Suspended') return; // Hide alerts for already suspended workers
    if (w.fraud_alert) {
      alerts.push({
        id: w.worker_id,
        name: w.name,
        type: 'fraud',
        msg: `Active Fraud Flag: ${w.fraud_explanation}`
      });
    } else if (w.attendance_percentage < 60 && w.attendance_percentage > 0) {
      alerts.push({
        id: w.worker_id,
        name: w.name,
        type: 'attendance',
        msg: `Low Attendance: ${w.attendance_percentage.toFixed(1)}%`
      });
    } else if (w.total_cancellations > 10) {
      alerts.push({
        id: w.worker_id,
        name: w.name,
        type: 'cancellation',
        msg: `High Cancellations: ${w.total_cancellations} shifts`
      });
    }
  });

  const pieData = [
    { name: "Reliable Worker", value: riskCounts["Reliable Worker"] || 0, color: "#10b981" },
    { name: "Moderate Risk", value: riskCounts["Moderate Risk"] || 0, color: "#f59e0b" },
    { name: "High Risk", value: riskCounts["High Risk"] || 0, color: "#ef4444" }
  ];

  // Helper for formatting ISO dates to readable strings
  const formatDate = (isoString) => {
    if (!isoString) return "";
    const date = new Date(isoString);
    return date.toLocaleDateString() + " " + date.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });
  };

  return (
    <div style={{ maxWidth: '1400px', margin: '0 auto' }}>
      <div className="page-header">
        <h1>Dashboard Overview</h1>
        <p>Real-time workforce KPIs, fraud alerts, and human audit logs</p>
      </div>

      {kpis && (
        <div className="kpi-grid">
          <div className="kpi-card">
            <h3>Total Workers</h3>
            <p>{kpis["Total Workers"]}</p>
          </div>
          <div className="kpi-card">
            <h3>Avg Reliability</h3>
            <p>{kpis["Average Reliability"]?.toFixed(1)}%</p>
          </div>
          <div className="kpi-card reliable">
            <h3>Reliable</h3>
            <p>{kpis["Reliable Workers"]}</p>
          </div>
          <div className="kpi-card moderate">
            <h3>Moderate Risk</h3>
            <p>{kpis["Moderate Risk Workers"]}</p>
          </div>
          <div className="kpi-card high">
            <h3>High Risk</h3>
            <p>{kpis["High Risk Workers"]}</p>
          </div>
          <div className="kpi-card fraud">
            <h3>Fraud Alerts</h3>
            <p>{kpis["Fraud Alerts"]}</p>
          </div>
          <div className="kpi-card suspended">
            <h3>Suspended</h3>
            <p>{kpis["Suspended Workers"] || 0}</p>
          </div>
        </div>
      )}

      {/* Main Charts & Analytics Grid */}
      <div className="charts-grid">
        <div className="card chart-card">
          <h3>Reliability Score Distributions (Sample)</h3>
          <ResponsiveContainer width="100%" height={300}>
            <BarChart data={workers.slice(0, 15)} margin={{ top: 10 }}>
              <CartesianGrid strokeDasharray="3 3" vertical={false} stroke="rgba(255,255,255,0.05)" />
              <XAxis dataKey="worker_id" stroke="#64748b" tickLine={false} />
              <YAxis domain={[0, 100]} stroke="#64748b" tickLine={false} />
              <Tooltip 
                contentStyle={{ background: '#111827', border: '1px solid rgba(255,255,255,0.1)', borderRadius: '8px' }}
                labelStyle={{ color: '#94a3b8' }}
              />
              <Bar dataKey="reliability_score" fill="#3b82f6" radius={[4, 4, 0, 0]} name="Reliability" />
            </BarChart>
          </ResponsiveContainer>
        </div>

        <div className="card chart-card">
          <h3>Workforce Risk Distribution</h3>
          <ResponsiveContainer width="100%" height={300}>
            <PieChart>
              <Pie
                data={pieData}
                cx="50%"
                cy="50%"
                innerRadius={60}
                outerRadius={100}
                paddingAngle={4}
                dataKey="value"
              >
                {pieData.map((entry, index) => (
                  <Cell key={`cell-${index}`} fill={entry.color} />
                ))}
              </Pie>
              <Tooltip 
                contentStyle={{ background: '#111827', border: '1px solid rgba(255,255,255,0.1)', borderRadius: '8px' }}
              />
              <Legend verticalAlign="bottom" height={36} />
            </PieChart>
          </ResponsiveContainer>
        </div>
      </div>

      <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '2rem', marginTop: '2rem' }}>
        
        {/* Active Alerts Panel */}
        <div className="card">
          <h3 style={{ margin: '0 0 1.5rem 0', display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
            <AlertTriangle color="#ef4444" size={20} /> Active Alerts
          </h3>
          
          <div style={{ display: 'flex', flexDirection: 'column', gap: '1rem', maxHeight: '400px', overflowY: 'auto' }}>
            {alerts.length > 0 ? (
              alerts.slice(0, 12).map((alert, idx) => (
                <div 
                  key={idx} 
                  style={{ 
                    display: 'flex', 
                    alignItems: 'center', 
                    justifyContent: 'space-between',
                    padding: '0.85rem 1rem', 
                    borderRadius: '10px',
                    background: alert.type === 'fraud' ? 'rgba(239, 68, 68, 0.05)' : 'rgba(245, 158, 11, 0.05)',
                    border: `1px solid ${alert.type === 'fraud' ? 'rgba(239, 68, 68, 0.15)' : 'rgba(245, 158, 11, 0.15)'}`
                  }}
                >
                  <div>
                    <span style={{ fontWeight: '600', color: '#f8fafc', marginRight: '0.5rem' }}>{alert.name}</span>
                    <span style={{ fontSize: '0.75rem', fontFamily: 'monospace', color: '#64748b', background: '#111827', padding: '2px 6px', borderRadius: '4px' }}>{alert.id}</span>
                    <p style={{ margin: '0.25rem 0 0 0', fontSize: '0.85rem', color: '#94a3b8' }}>{alert.msg}</p>
                  </div>
                  <span className={`badge ${alert.type === 'fraud' ? 'high-risk' : 'moderate-risk'}`}>
                    {alert.type === 'fraud' ? 'Fraud Warning' : 'Behavior Alert'}
                  </span>
                </div>
              ))
            ) : (
              <div style={{ textAlign: 'center', padding: '2rem 0', color: '#94a3b8' }}>
                <CheckCircle2 color="#10b981" size={32} style={{ marginBottom: '0.5rem' }} />
                <p>No active anomalies detected across the workforce roster.</p>
              </div>
            )}
          </div>
        </div>

        {/* Audit Log / Action Timeline */}
        <div className="card">
          <h3 style={{ margin: '0 0 1.5rem 0', display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
            <FileText color="#3b82f6" size={20} /> Human Interventions Audit Trail
          </h3>
          
          <div className="timeline" style={{ maxHeight: '400px', overflowY: 'auto', paddingRight: '0.5rem' }}>
            {auditLogs.length > 0 ? (
              auditLogs.map((log, idx) => (
                <div key={idx} className="timeline-item">
                  <div className={`timeline-dot ${log.approved ? 'approved' : 'rejected'}`}></div>
                  <div className="timeline-content">
                    <div className="timeline-meta">
                      <span>{log.worker_name} ({log.worker_id})</span>
                      <span>{formatDate(log.timestamp)}</span>
                    </div>
                    <div className="timeline-title" style={{ display: 'flex', alignItems: 'center', gap: '0.5rem', flexWrap: 'wrap' }}>
                      <span style={{ color: log.approved ? '#34d399' : '#f87171', fontWeight: 'bold' }}>
                        {log.approved ? "Approved" : "Rejected"}
                      </span>
                      <span>&bull;</span>
                      <span style={{ color: '#cbd5e1' }}>Proposed Action: {log.proposed_action}</span>
                      {log.approved && log.executed_action !== log.proposed_action && (
                        <>
                          <span>&bull;</span>
                          <span style={{ color: '#fbbf24', fontSize: '0.8rem' }}>Override: {log.executed_action}</span>
                        </>
                      )}
                    </div>
                    {log.notes && <p className="timeline-notes"><strong>Notes:</strong> {log.notes}</p>}
                    {log.email_draft && (
                      <div style={{ marginTop: '0.5rem', background: '#0b0f19', padding: '0.5rem', borderRadius: '6px', fontSize: '0.75rem', color: '#94a3b8', border: '1px solid rgba(255,255,255,0.03)' }}>
                        <div style={{ display: 'flex', alignItems: 'center', gap: '4px', marginBottom: '4px', color: '#3b82f6', fontWeight: 'bold' }}>
                          <Mail size={12} /> Communication Dispatch Logged
                        </div>
                        <span style={{ whiteSpace: 'pre-wrap' }}>{log.email_draft.substring(0, 100)}...</span>
                      </div>
                    )}
                  </div>
                </div>
              ))
            ) : (
              <div style={{ textAlign: 'center', padding: '2rem 0', color: '#94a3b8' }}>
                <p>No audit trail logs recorded yet. Human review logs will appear here upon agent execution approval.</p>
              </div>
            )}
          </div>
        </div>

      </div>
    </div>
  );
}
