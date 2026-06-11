import { useState, useEffect } from 'react';
import axios from 'axios';
import {
  Search, AlertTriangle, ShieldCheck, Database, Activity, Mail, CheckCircle2,
  User, MapPin, Briefcase, Award, ShieldAlert, Check, X, Eye,
  FileText, Clock, FileSpreadsheet, Send, TrendingDown, ClipboardList, UserX
} from 'lucide-react';

export default function WorkforceRoster() {
  // Roster lists states
  const [workers, setWorkers] = useState([]);
  const [loadingList, setLoadingList] = useState(true);

  // Roster filter states
  const [search, setSearch] = useState('');
  const [city, setCity] = useState('All');
  const [role, setRole] = useState('All');
  const [riskCategory, setRiskCategory] = useState('All');
  const [status, setStatus] = useState('All');

  // Filter options loaded dynamically
  const [cities, setCities] = useState([]);
  const [roles, setRoles] = useState([]);

  // Selected worker details
  const [selectedId, setSelectedId] = useState(null);
  const [workerDetail, setWorkerDetail] = useState(null);
  const [loadingDetail, setLoadingDetail] = useState(false);

  // Agent Chain states
  const [isInvestigating, setIsInvestigating] = useState(false);
  const [pipelineStep, setPipelineStep] = useState(-1);
  const [investigation, setInvestigation] = useState(null);

  // HITL Submission states
  const [overrideAction, setOverrideAction] = useState('');
  const [humanNotes, setHumanNotes] = useState('');
  const [editableEmail, setEditableEmail] = useState('');
  const [hitlResponse, setHitlResponse] = useState(null);

  // Evidence Explorer Tabs
  const [activeTab, setActiveTab] = useState('attendance');

  // Custom Modals states
  const [showAppealModal, setShowAppealModal] = useState(false);
  const [appealReasonInput, setAppealReasonInput] = useState('');
  const [showUploadModal, setShowUploadModal] = useState(false);
  const [proofInput, setProofInput] = useState('');

  // Load roster on mount and when filters change
  useEffect(() => {
    fetchRoster();
  }, [search, city, role, riskCategory, status]);

  const fetchRoster = async () => {
    try {
      setLoadingList(true);
      const queryParams = new URLSearchParams();
      if (search) queryParams.append('search', search);
      if (city) queryParams.append('city', city);
      if (role) queryParams.append('role', role);
      if (riskCategory) queryParams.append('risk_category', riskCategory);
      if (status) queryParams.append('status', status);

      // Load flat list
      const res = await axios.get(`http://localhost:8000/api/workers?${queryParams.toString()}`);
      setWorkers(res.data);

      // Load unique cities and roles for filters if not loaded yet
      if (cities.length === 0 || roles.length === 0) {
        const uniqueCities = [...new Set(res.data.map(w => w.city))].sort();
        const uniqueRoles = [...new Set(res.data.map(w => w.role))].sort();
        setCities(uniqueCities);
        setRoles(uniqueRoles);
      }
      setLoadingList(false);
    } catch (error) {
      console.error("Error fetching roster:", error);
      setLoadingList(false);
    }
  };

  // Fetch detailed info when selecting a worker
  const handleSelectWorker = async (workerId) => {
    setSelectedId(workerId);
    setWorkerDetail(null);
    setInvestigation(null);
    setHitlResponse(null);
    setHumanNotes('');
    setPipelineStep(-1);
    setLoadingDetail(true);

    try {
      const res = await axios.get(`http://localhost:8000/api/workers/${workerId}`);
      setWorkerDetail(res.data);
      setLoadingDetail(false);
    } catch (error) {
      console.error("Error fetching worker detail:", error);
      setLoadingDetail(false);
    }
  };

  // Run Agentic Chain
  const triggerInvestigation = async () => {
    if (!selectedId) return;

    setIsInvestigating(true);
    setInvestigation(null);
    setHitlResponse(null);
    setHumanNotes('');

    // Simulate pipeline node animations for 6 analysis agents (indices 0 to 5)
    setPipelineStep(0); // Retriever starting
    const steps = [0, 1, 2, 3, 4, 5];

    for (let i = 0; i < steps.length; i++) {
      await new Promise(r => setTimeout(r, 450));
      setPipelineStep(steps[i]);
    }

    try {
      const res = await axios.post('http://localhost:8000/api/agent/investigate', {
        query: `Investigate worker ${selectedId}`,
        worker_id: selectedId
      });
      setInvestigation(res.data);
      setOverrideAction(res.data.proposed_action);
      setEditableEmail(res.data.email_draft);
      setPipelineStep(6); // Node chain completed, awaiting Human Review (Node 6)
    } catch (error) {
      console.error(error);
      setPipelineStep(-1);
      alert("Multi-Agent Investigation failed. Please check Groq API configuration.");
    } finally {
      setIsInvestigating(false);
    }
  };

  // Execute human approval/rejection decision
  const executeHitlAction = async (approved) => {
    if (!selectedId || !investigation) return;

    try {
      const res = await axios.post('http://localhost:8000/api/agent/hitl', {
        worker_id: selectedId,
        action: investigation.proposed_action,
        approved: approved,
        notes: humanNotes,
        email_draft: editableEmail,
        custom_action: overrideAction
      });

      setHitlResponse(res.data); // Save the entire response object (containing logs and report)

      // Reload details and roster list to reflect state updates immediately
      fetchRoster();
      const updatedDetailRes = await axios.get(`http://localhost:8000/api/workers/${selectedId}`);
      setWorkerDetail(updatedDetailRes.data);
    } catch (error) {
      console.error("Error submitting decision:", error);
      alert("Failed to record decision.");
    }
  };
  const handleRaiseAppeal = () => {
    if (!selectedId) return;
    setAppealReasonInput('');
    setShowAppealModal(true);
  };

  const handleUploadProofs = () => {
    if (!selectedId) return;
    setProofInput('');
    setShowUploadModal(true);
  };

  const submitAppeal = async () => {
    if (!selectedId || !appealReasonInput.trim()) return;

    try {
      const res = await axios.post(`http://localhost:8000/api/workers/${selectedId}/appeal`, { reason: appealReasonInput });
      alert(res.data.message);
      setShowAppealModal(false);
      // Reload detail and roster list
      fetchRoster();
      const updatedDetailRes = await axios.get(`http://localhost:8000/api/workers/${selectedId}`);
      setWorkerDetail(updatedDetailRes.data);
    } catch (error) {
      console.error("Error raising appeal:", error);
      alert("Failed to raise appeal.");
    }
  };

  const submitProofs = async () => {
    if (!selectedId || !proofInput.trim()) return;

    try {
      const res = await axios.post(`http://localhost:8000/api/workers/${selectedId}/submit-proofs`, {
        proof_description: proofInput
      });
      alert(res.data.message);
      setShowUploadModal(false);
      // Reload detail and roster list
      fetchRoster();
      const updatedDetailRes = await axios.get(`http://localhost:8000/api/workers/${selectedId}`);
      setWorkerDetail(updatedDetailRes.data);
    } catch (error) {
      console.error("Error submitting verification proofs:", error);
      alert("Failed to submit verification proofs.");
    }
  };

  // Format date helper
  const formatTime = (isoString) => {
    if (!isoString) return "";
    return new Date(isoString).toLocaleDateString() + " " + new Date(isoString).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });
  };

  return (
    <div className="roster-split-container">

      {/* Left panel: Worker Roster Roster */}
      <div className="roster-list-panel">
        <div className="roster-panel-header">
          <h2>Workforce Roster</h2>

          <div style={{ display: 'flex', flexDirection: 'column', gap: '0.75rem', marginTop: '0.5rem' }}>
            <div className="search-input-wrapper" style={{ maxWidth: '100%' }}>
              <Search size={16} color="#64748b" />
              <input
                type="text"
                placeholder="Search name or worker ID..."
                value={search}
                onChange={e => setSearch(e.target.value)}
              />
            </div>

            <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '0.5rem' }}>
              <select className="hitl-select" style={{ padding: '0.35rem', fontSize: '0.75rem' }} value={city} onChange={e => setCity(e.target.value)}>
                <option value="All">All Cities</option>
                {cities.map(c => <option key={c} value={c}>{c}</option>)}
              </select>

              <select className="hitl-select" style={{ padding: '0.35rem', fontSize: '0.75rem' }} value={role} onChange={e => setRole(e.target.value)}>
                <option value="All">All Roles</option>
                {roles.map(r => <option key={r} value={r}>{r}</option>)}
              </select>
            </div>

            <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '0.5rem' }}>
              <select className="hitl-select" style={{ padding: '0.35rem', fontSize: '0.75rem' }} value={riskCategory} onChange={e => setRiskCategory(e.target.value)}>
                <option value="All">All Risks</option>
                <option value="Reliable Worker">Reliable</option>
                <option value="Moderate Risk">Moderate</option>
                <option value="High Risk">High Risk</option>
              </select>

              <select className="hitl-select" style={{ padding: '0.35rem', fontSize: '0.75rem' }} value={status} onChange={e => setStatus(e.target.value)}>
                <option value="All">All Statuses</option>
                <option value="Active">Active</option>
                <option value="Coached">Coached</option>
                <option value="Suspended">Suspended</option>
                <option value="Under Investigation">Under Investigation</option>
              </select>
            </div>
          </div>
        </div>

        {/* Scroll list */}
        <div className="roster-scroll-list">
          {loadingList ? (
            <div style={{ textAlign: 'center', padding: '2rem 0', color: '#94a3b8' }}>
              <div className="spinner" style={{ margin: '0 auto 1rem auto' }}></div>
              <span>Updating list...</span>
            </div>
          ) : workers.length > 0 ? (
            workers.map(w => (
              <div
                key={w.worker_id}
                className={`roster-item-card ${selectedId === w.worker_id ? 'selected' : ''}`}
                onClick={() => handleSelectWorker(w.worker_id)}
              >
                <div className="roster-item-top">
                  <h3 className="roster-item-name">{w.name}</h3>
                  <span className="roster-item-id">{w.worker_id}</span>
                </div>

                <div style={{ display: 'flex', gap: '0.5rem', flexWrap: 'wrap' }}>
                  <span className={`badge ${w.risk_category.toLowerCase().replace(" ", "-")}`}>
                    {w.risk_category}
                  </span>
                  <span className={`badge ${w.status.toLowerCase().replace(" ", "-")}`}>
                    {w.status}
                  </span>
                </div>

                <div className="roster-item-meta">
                  <span>Score: <strong>{w.reliability_score}%</strong></span>
                  <span>Fraud Risk: <strong>{w.fraud_risk_score}/100</strong></span>
                </div>
              </div>
            ))
          ) : (
            <div style={{ textAlign: 'center', padding: '3rem 1rem', color: '#64748b' }}>
              <UserX size={32} style={{ marginBottom: '0.5rem' }} />
              <p>No workers match search filter guidelines.</p>
            </div>
          )}
        </div>
      </div>

      {/* Right panel: Investigation Console Workspace */}
      <div className="console-panel">
        {selectedId ? (
          <div className="console-scroll-content">
            {loadingDetail ? (
              <div className="loading-container" style={{ height: '100%' }}>
                <div className="spinner"></div>
                <h3>Extracting telemetry records...</h3>
              </div>
            ) : workerDetail ? (
              <div>

                {/* Profile Header Block */}
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', borderBottom: '1px solid var(--border-color)', paddingBottom: '1.5rem', marginBottom: '2rem' }}>
                  <div>
                    <div style={{ display: 'flex', alignItems: 'center', gap: '0.75rem' }}>
                      <h1 style={{ margin: 0, fontFamily: 'var(--font-display)', fontSize: '1.8rem', fontWeight: 800 }}>
                        {workerDetail.profile.name}
                      </h1>
                      <span className={`badge ${workerDetail.profile.status.toLowerCase().replace(" ", "-")}`} style={{ fontSize: '0.85rem' }}>
                        {workerDetail.profile.status}
                      </span>
                    </div>

                    <div style={{ display: 'flex', gap: '1.5rem', marginTop: '0.5rem', color: 'var(--text-secondary)', fontSize: '0.875rem' }}>
                      <span style={{ display: 'flex', alignItems: 'center', gap: '4px' }}>
                        <Briefcase size={14} /> {workerDetail.profile.role}
                      </span>
                      <span style={{ display: 'flex', alignItems: 'center', gap: '4px' }}>
                        <MapPin size={14} /> {workerDetail.profile.city}
                      </span>
                      <span style={{ display: 'flex', alignItems: 'center', gap: '4px' }}>
                        <Award size={14} /> {workerDetail.profile.experience_years} Yrs Exp
                      </span>
                    </div>
                  </div>

                  <div style={{ display: 'flex', gap: '0.75rem' }}>
                    {workerDetail.profile.status === 'Awaiting Proofs' && (
                      <button
                        onClick={handleUploadProofs}
                        className="btn"
                        style={{
                          background: 'rgba(59, 130, 246, 0.1)',
                          border: '1px solid rgba(59, 130, 246, 0.3)',
                          color: '#60a5fa',
                          display: 'flex',
                          alignItems: 'center',
                          gap: '6px'
                        }}
                      >
                        <ShieldCheck size={14} /> Upload Proofs
                      </button>
                    )}

                    <button
                      onClick={handleRaiseAppeal}
                      className="btn"
                      style={{
                        background: 'rgba(239, 68, 68, 0.1)',
                        border: '1px solid rgba(239, 68, 68, 0.3)',
                        color: '#f87171',
                        display: 'flex',
                        alignItems: 'center',
                        gap: '6px'
                      }}
                    >
                      <Send size={14} /> Simulate Appeal
                    </button>

                    <button
                      onClick={triggerInvestigation}
                      disabled={isInvestigating}
                      className="btn"
                      style={{
                        background: 'linear-gradient(135deg, #3b82f6 0%, #1d4ed8 100%)',
                        color: 'white',
                        boxShadow: '0 4px 12px rgba(59, 130, 246, 0.25)',
                        display: 'flex',
                        alignItems: 'center',
                        gap: '6px'
                      }}
                    >
                      {isInvestigating ? (
                        <>
                          <Activity className="pulse" size={16} /> Agents Active...
                        </>
                      ) : (
                        <>
                          <ShieldAlert size={16} /> Run Agentic Chain
                        </>
                      )}
                    </button>
                  </div>
                </div>

                {/* Pipeline Step Tracker Graph */}
                {(isInvestigating || pipelineStep >= 0) && (
                  <div className="pipeline-container">
                    <div className="pipeline-header">Multi-Agent Pipeline Activity</div>
                    <div className="pipeline-nodes">

                      {/* Connection bar */}
                      <div className="pipeline-connector-line"></div>
                      <div
                        className="pipeline-connector-progress"
                        style={{ width: `${(pipelineStep / 6) * 100}%` }}
                      ></div>

                      {/* Nodes */}
                      <div className={`pipeline-node ${pipelineStep >= 0 ? (pipelineStep === 0 && isInvestigating ? 'running' : 'completed') : ''} ${pipelineStep > 0 ? 'completed' : ''}`}>
                        <div className="node-icon-circle">
                          <Database size={16} />
                        </div>
                        <span className="node-label">Retriever</span>
                      </div>

                      <div className={`pipeline-node ${pipelineStep >= 1 ? (pipelineStep === 1 && isInvestigating ? 'running' : 'completed') : ''} ${pipelineStep > 1 ? 'completed' : ''}`}>
                        <div className="node-icon-circle">
                          <Activity size={16} />
                        </div>
                        <span className="node-label">Behavior Analyst</span>
                      </div>

                      <div className={`pipeline-node ${pipelineStep >= 2 ? (pipelineStep === 2 && isInvestigating ? 'running' : 'completed') : ''} ${pipelineStep > 2 ? 'completed' : ''}`}>
                        <div className="node-icon-circle">
                          <ShieldAlert size={16} />
                        </div>
                        <span className="node-label">Fraud Investigator</span>
                      </div>

                      <div className={`pipeline-node ${pipelineStep >= 3 ? (pipelineStep === 3 && isInvestigating ? 'running' : 'completed') : ''} ${pipelineStep > 3 ? 'completed' : ''}`}>
                        <div className="node-icon-circle">
                          <ClipboardList size={16} />
                        </div>
                        <span className="node-label">Investigation Agent</span>
                      </div>

                      <div className={`pipeline-node ${pipelineStep >= 4 ? (pipelineStep === 4 && isInvestigating ? 'running' : 'completed') : ''} ${pipelineStep > 4 ? 'completed' : ''}`}>
                        <div className="node-icon-circle">
                          <Award size={16} />
                        </div>
                        <span className="node-label">Risk Scorer</span>
                      </div>

                      <div className={`pipeline-node ${pipelineStep >= 5 ? (pipelineStep === 5 && isInvestigating ? 'running' : 'completed') : ''} ${pipelineStep > 5 ? 'completed' : ''}`}>
                        <div className="node-icon-circle">
                          <ShieldCheck size={16} />
                        </div>
                        <span className="node-label">Policy & Consensus</span>
                      </div>

                      <div className={`pipeline-node ${pipelineStep === 6 ? 'active' : ''}`}>
                        <div className="node-icon-circle">
                          <User size={16} />
                        </div>
                        <span className="node-label">Human Review</span>
                      </div>

                    </div>
                  </div>
                )}

                {/* AI Investigation Output Details */}
                {investigation && (
                  <div className="agent-logs-container">
                    <h3 style={{ margin: 0, fontFamily: 'var(--font-display)', fontSize: '1.2rem', fontWeight: 600 }}>AI Swarm Investigation Insights</h3>

                    {investigation.agent_chain.map((step, idx) => {
                      const classes = ['retriever', 'analyst', 'investigator', 'investigation-agent', 'risk-scorer', 'consensus'];
                      const icons = [
                        <Database size={16} color="#3b82f6" />,
                        <Activity size={16} color="#f59e0b" />,
                        <ShieldAlert size={16} color="#ef4444" />,
                        <ClipboardList size={16} color="#a855f7" />,
                        <Award size={16} color="#38bdf8" />,
                        <ShieldCheck size={16} color="#10b981" />
                      ];
                      return (
                        <div key={idx} className={`agent-node-card card ${classes[idx]}`}>
                          <div className="agent-node-card-header">
                            <h4>{icons[idx]} {step.agent} Output</h4>
                            <span style={{ fontSize: '0.75rem', color: '#10b981', background: 'rgba(16,185,129,0.1)', padding: '2px 6px', borderRadius: '4px', fontWeight: 'bold' }}>Active</span>
                          </div>
                          <div className="agent-node-card-body" style={{ whiteSpace: 'pre-wrap' }}>
                            {step.output}
                          </div>
                        </div>
                      );
                    })}

                    {/* Human In The Loop Workspace Form */}
                    <div className="hitl-workspace">
                      <div className="hitl-workspace-header">
                        <AlertTriangle size={20} />
                        <h3>Human Approval & Execution Override</h3>
                      </div>

                      <p style={{ margin: '0 0 1.5rem 0', color: 'var(--text-secondary)', fontSize: '0.9rem' }}>
                        The Policy & Consensus Agent suggests: <strong style={{ color: '#ef4444' }}>{investigation.proposed_action}</strong> (Confidence: {investigation.confidence_score}%). Please select the execution services to launch.
                      </p>

                      {/* Active Review Triggers Panel */}
                      {investigation.active_triggers && investigation.active_triggers.length > 0 && (
                        <div style={{ marginBottom: '1.5rem', background: 'rgba(239, 68, 68, 0.04)', border: '1px solid rgba(239, 68, 68, 0.2)', borderRadius: '8px', padding: '1rem' }}>
                          <h4 style={{ margin: '0 0 0.5rem 0', color: '#f87171', display: 'flex', alignItems: 'center', gap: '0.5rem', fontSize: '0.8rem', fontWeight: 'bold', textTransform: 'uppercase', letterSpacing: '0.5px' }}>
                            <ShieldAlert size={14} /> Active Human Review Triggers
                          </h4>
                          <div style={{ display: 'flex', gap: '0.5rem', flexWrap: 'wrap' }}>
                            {investigation.active_triggers.map((trigger, tIdx) => (
                              <span key={tIdx} style={{ fontSize: '0.7rem', fontWeight: 'bold', background: 'rgba(239,68,68,0.15)', color: '#fca5a5', padding: '3px 8px', borderRadius: '4px', border: '1px solid rgba(239,68,68,0.2)' }}>
                                {trigger}
                              </span>
                            ))}
                          </div>
                        </div>
                      )}

                      {!hitlResponse ? (
                        <div className="hitl-controls">

                          <div className="hitl-field-group">
                            <label>Review Verdict / Action Taken</label>
                            <select
                              className="hitl-select"
                              value={overrideAction}
                              onChange={e => setOverrideAction(e.target.value)}
                            >
                              <option value="Suspend Worker">Suspend Worker (Suspension Service)</option>
                              <option value="Send Coaching Email">Send Coaching Email (Coaching/Training Service)</option>
                              <option value="Under Investigation">Flag for Under Investigation (Investigation Service)</option>
                              <option value="Verify Worker">Verify Worker (Verification Service)</option>
                              <option value="Request Proofs from Worker">Request Proofs from Worker (Verification Service)</option>
                              <option value="Restore Worker">Restore Worker / Close Case (Status Update Service)</option>
                            </select>
                          </div>

                          <div className="hitl-field-group">
                            <label>Compliance / Audit Review Notes</label>
                            <input
                              type="text"
                              className="hitl-input"
                              placeholder="Describe your reasoning for compliance logging (e.g., GPS drift verified, cancellations justified)"
                              value={humanNotes}
                              onChange={e => setHumanNotes(e.target.value)}
                            />
                          </div>

                          {overrideAction !== 'Restore Worker' && overrideAction !== 'No Action' && (
                            <div className="hitl-field-group">
                              <label>Communication dispatch template (Sent to Worker)</label>
                              <textarea
                                className="hitl-textarea"
                                value={editableEmail}
                                onChange={e => setEditableEmail(e.target.value)}
                                placeholder="Write warning message template..."
                              />
                            </div>
                          )}

                          <div className="hitl-action-buttons">
                            <button onClick={() => executeHitlAction(false)} className="btn btn-reject">
                              <X size={16} /> Reject & Abort
                            </button>
                            <button onClick={() => executeHitlAction(true)} className="btn btn-approve">
                              <Check size={16} /> Approve & Dispatch Action
                            </button>
                          </div>

                        </div>
                      ) : (
                        <div style={{ background: 'rgba(16, 185, 129, 0.04)', border: '1px solid rgba(16, 185, 129, 0.2)', borderRadius: '12px', padding: '1.5rem', marginTop: '1rem' }}>
                          <div style={{ display: 'flex', alignItems: 'center', gap: '0.75rem', color: '#34d399', marginBottom: '1rem' }}>
                            <CheckCircle2 size={22} />
                            <h3 style={{ margin: 0, fontSize: '1.1rem', fontWeight: 'bold' }}>Decision Dispatched Successfully</h3>
                          </div>
                          
                          <p style={{ margin: '0 0 1.5rem 0', fontSize: '0.85rem', color: 'var(--text-secondary)' }}>
                            {hitlResponse.message}
                          </p>

                          <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '1rem', marginBottom: '1.5rem' }}>
                            {/* Action Execution Logs */}
                            <div style={{ background: 'rgba(255,255,255,0.01)', border: '1px solid var(--border-color)', borderRadius: '8px', padding: '0.85rem' }}>
                              <h4 style={{ margin: '0 0 0.5rem 0', fontSize: '0.75rem', color: '#60a5fa', textTransform: 'uppercase', letterSpacing: '0.5px', fontWeight: 'bold' }}>
                                Action Execution Services
                              </h4>
                              <ul style={{ margin: 0, paddingLeft: '1rem', fontSize: '0.75rem', color: 'var(--text-secondary)', display: 'flex', flexDirection: 'column', gap: '4px', listStyleType: 'square' }}>
                                {hitlResponse.audit?.execution_logs?.map((log, lIdx) => (
                                  <li key={lIdx}>{log}</li>
                                ))}
                              </ul>
                            </div>

                            {/* Audit Logs */}
                            <div style={{ background: 'rgba(255,255,255,0.01)', border: '1px solid var(--border-color)', borderRadius: '8px', padding: '0.85rem' }}>
                              <h4 style={{ margin: '0 0 0.5rem 0', fontSize: '0.75rem', color: '#34d399', textTransform: 'uppercase', letterSpacing: '0.5px', fontWeight: 'bold' }}>
                                Audit & Dispatch Services
                              </h4>
                              <ul style={{ margin: 0, paddingLeft: '1rem', fontSize: '0.75rem', color: 'var(--text-secondary)', display: 'flex', flexDirection: 'column', gap: '4px', listStyleType: 'square' }}>
                                {hitlResponse.audit?.notification_logs?.map((log, lIdx) => (
                                  <li key={lIdx}>{log}</li>
                                ))}
                              </ul>
                            </div>
                          </div>

                          <div style={{ display: 'flex', gap: '1rem' }}>
                            <button
                              onClick={() => {
                                window.open(`http://localhost:8000/api/workers/${selectedId}/report`, '_blank');
                              }}
                              className="btn"
                              style={{ 
                                background: 'linear-gradient(135deg, #10b981 0%, #059669 100%)', 
                                color: 'white', 
                                border: 'none',
                                display: 'flex',
                                alignItems: 'center',
                                gap: '6px',
                                padding: '0.6rem 1.2rem',
                                fontSize: '0.85rem',
                                borderRadius: '8px',
                                cursor: 'pointer',
                                fontWeight: 'bold'
                              }}
                            >
                              <FileText size={16} /> Export Compliance Dossier
                            </button>
                          </div>
                        </div>
                      )}
                    </div>
                  </div>
                )}

                {/* Evidence Tabs */}
                <div style={{ marginTop: '2.5rem' }}>
                  <div className="tabs-nav">
                    <button
                      className={`tab-btn ${activeTab === 'attendance' ? 'active' : ''}`}
                      onClick={() => setActiveTab('attendance')}
                    >
                      <Clock size={16} /> Attendance Logs
                    </button>
                    <button
                      className={`tab-btn ${activeTab === 'shifts' ? 'active' : ''}`}
                      onClick={() => setActiveTab('shifts')}
                    >
                      <FileSpreadsheet size={16} /> Shift History
                    </button>
                    <button
                      className={`tab-btn ${activeTab === 'fraud' ? 'active' : ''}`}
                      onClick={() => setActiveTab('fraud')}
                    >
                      <ShieldAlert size={16} /> Device Security & Fraud
                    </button>
                  </div>

                  <div style={{ padding: '0.5rem 0' }}>

                    {/* Tab 1: Attendance */}
                    {activeTab === 'attendance' && (
                      <div>
                        <div className="evidence-metrics-grid">
                          <div className="evidence-metric-box">
                            <h5>Attendance Rate</h5>
                            <p style={{ color: workerDetail.profile.attendance_percentage < 60 ? '#ef4444' : '#10b981' }}>
                              {workerDetail.profile.attendance_percentage.toFixed(1)}%
                            </p>
                          </div>
                          <div className="evidence-metric-box">
                            <h5>Risk Classification</h5>
                            <p>{workerDetail.profile.risk_category}</p>
                          </div>
                        </div>

                        <h4>Recent Attendance (Last 30 days)</h4>
                        <div className="table-wrapper">
                          <table className="roster-table">
                            <thead>
                              <tr>
                                <th>Date</th>
                                <th>Check-in Status</th>
                              </tr>
                            </thead>
                            <tbody>
                              {workerDetail.attendance.length > 0 ? (
                                workerDetail.attendance.map((att, idx) => (
                                  <tr key={idx}>
                                    <td>{att.date}</td>
                                    <td>
                                      <span className={`badge ${att.status === 'Present' ? 'active' : 'high-risk'}`}>
                                        {att.status}
                                      </span>
                                    </td>
                                  </tr>
                                ))
                              ) : (
                                <tr>
                                  <td colSpan="2" style={{ textAlign: 'center', color: '#64748b' }}>No check-in logs found.</td>
                                </tr>
                              )}
                            </tbody>
                          </table>
                        </div>
                      </div>
                    )}

                    {/* Tab 2: Shifts & Ratings */}
                    {activeTab === 'shifts' && (
                      <div>
                        <div className="evidence-metrics-grid">
                          <div className="evidence-metric-box">
                            <h5>Shift Completion</h5>
                            <p>{workerDetail.profile.avg_completion_rate.toFixed(1)}%</p>
                          </div>
                          <div className="evidence-metric-box">
                            <h5>Customer Rating</h5>
                            <p style={{ color: workerDetail.profile.avg_customer_rating < 3.0 ? '#ef4444' : '#fbbf24' }}>
                              {workerDetail.profile.avg_customer_rating.toFixed(2)} / 5.0
                            </p>
                          </div>
                          <div className="evidence-metric-box">
                            <h5>Total Cancellations</h5>
                            <p style={{ color: workerDetail.profile.total_cancellations > 10 ? '#ef4444' : '#fff' }}>
                              {workerDetail.profile.total_cancellations}
                            </p>
                          </div>
                        </div>

                        <h4>Recent Shift Records</h4>
                        <div className="table-wrapper">
                          <table className="roster-table">
                            <thead>
                              <tr>
                                <th>Date</th>
                                <th>Completion Rate</th>
                                <th>Hours Logged</th>
                              </tr>
                            </thead>
                            <tbody>
                              {workerDetail.shifts.length > 0 ? (
                                workerDetail.shifts.map((s, idx) => (
                                  <tr key={idx}>
                                    <td>{s.date}</td>
                                    <td>
                                      <span className={`badge ${s.completion_rate >= 80 ? 'active' : (s.completion_rate >= 50 ? 'coached' : 'high-risk')}`}>
                                        {s.completion_rate}%
                                      </span>
                                    </td>
                                    <td>{s.hours_logged} hrs</td>
                                  </tr>
                                ))
                              ) : (
                                <tr>
                                  <td colSpan="3" style={{ textAlign: 'center', color: '#64748b' }}>No shift logs found.</td>
                                </tr>
                              )}
                            </tbody>
                          </table>
                        </div>

                        <h4 style={{ marginTop: '2rem' }}>Performance Feedback</h4>
                        <div className="table-wrapper">
                          <table className="roster-table">
                            <thead>
                              <tr>
                                <th>Customer Rating</th>
                                <th>Supervisor Rating</th>
                              </tr>
                            </thead>
                            <tbody>
                              {workerDetail.feedback.length > 0 ? (
                                workerDetail.feedback.map((f, idx) => (
                                  <tr key={idx}>
                                    <td><strong style={{ color: '#fbbf24' }}>{f.customer_rating} ★</strong></td>
                                    <td><strong style={{ color: '#3b82f6' }}>{f.supervisor_rating} ★</strong></td>
                                  </tr>
                                ))
                              ) : (
                                <tr>
                                  <td colSpan="2" style={{ textAlign: 'center', color: '#64748b' }}>No feedback reviews recorded.</td>
                                </tr>
                              )}
                            </tbody>
                          </table>
                        </div>
                      </div>
                    )}

                    {/* Tab 3: Device Security */}
                    {activeTab === 'fraud' && (
                      <div>
                        <div className="evidence-metrics-grid">
                          <div className="evidence-metric-box">
                            <h5>Security Score</h5>
                            <p style={{ color: workerDetail.profile.fraud_risk_score > 80 ? '#ef4444' : '#10b981' }}>
                              {workerDetail.profile.fraud_risk_score} / 100
                            </p>
                          </div>
                          <div className="evidence-metric-box">
                            <h5>GPS Mismatch</h5>
                            <p style={{ color: workerDetail.profile.gps_mismatch === 'Yes' ? '#ef4444' : '#10b981' }}>
                              {workerDetail.profile.gps_mismatch}
                            </p>
                          </div>
                          <div className="evidence-metric-box">
                            <h5>Device Change</h5>
                            <p style={{ color: workerDetail.profile.device_change === 'Yes' ? '#ef4444' : '#10b981' }}>
                              {workerDetail.profile.device_change}
                            </p>
                          </div>
                          <div className="evidence-metric-box">
                            <h5>Activity level</h5>
                            <p>{workerDetail.profile.suspicious_activity_level}</p>
                          </div>
                        </div>

                        <div className="card" style={{ background: 'rgba(239, 68, 68, 0.03)', borderColor: 'rgba(239, 68, 68, 0.15)', marginTop: '1.5rem' }}>
                          <h4 style={{ margin: '0 0 0.5rem 0', display: 'flex', alignItems: 'center', gap: '0.5rem', color: '#f87171' }}>
                            <ShieldAlert size={18} /> Fraud Status Analysis
                          </h4>
                          <p style={{ margin: 0, fontSize: '0.9rem', color: 'var(--text-secondary)', lineHeight: '1.5' }}>
                            {workerDetail.profile.fraud_alert ? (
                              <>
                                🚨 <strong>Risk Detected:</strong> This account has triggered active fraud warnings because: <strong>{workerDetail.profile.fraud_explanation}</strong>. High frequency GPS location hops or device sharing indicates potential credential spoofing.
                              </>
                            ) : (
                              <>
                                ✅ <strong>Device Clean:</strong> No critical fraud anomalies detected. Device patterns represent standard individual worker profile operations.
                              </>
                            )}
                          </p>
                        </div>
                      </div>
                    )}

                  </div>
                </div>

                {/* Worker Audit History */}
                <div style={{ marginTop: '3rem', borderTop: '1px solid var(--border-color)', paddingTop: '2rem' }}>
                  <h3 style={{ margin: '0 0 1.5rem 0', display: 'flex', alignItems: 'center', gap: '0.5rem', fontFamily: 'var(--font-display)', fontSize: '1.2rem', fontWeight: 600 }}>
                    <Clock size={18} /> Action History Timeline
                  </h3>

                  <div className="timeline">
                    {workerDetail.audit_logs && workerDetail.audit_logs.length > 0 ? (
                      workerDetail.audit_logs.map((log, idx) => (
                        <div key={idx} className="timeline-item">
                          <div className={`timeline-dot ${log.approved ? 'approved' : 'rejected'}`}></div>
                          <div className="timeline-content" style={{ background: 'rgba(255,255,255,0.005)' }}>
                            <div className="timeline-meta">
                              <span>Action Execution Status</span>
                              <span>{formatTime(log.timestamp)}</span>
                            </div>
                            <div className="timeline-title">
                              Verdict: <span style={{ color: log.approved ? '#34d399' : '#f87171', fontWeight: 'bold' }}>{log.approved ? 'Approved' : 'Rejected'}</span> &bull; Executed Action: {log.executed_action}
                            </div>
                            {log.notes && <p className="timeline-notes"><strong>Compliance notes:</strong> {log.notes}</p>}
                            {log.compliance_report && (
                              <button
                                onClick={() => {
                                  window.open(`http://localhost:8000/api/workers/${selectedId}/report`, '_blank');
                                }}
                                className="btn"
                                style={{ 
                                  background: 'rgba(255,255,255,0.03)', 
                                  border: '1px solid var(--border-color)', 
                                  color: 'var(--text-primary)',
                                  fontSize: '0.7rem',
                                  padding: '4px 10px',
                                  borderRadius: '6px',
                                  marginTop: '0.5rem',
                                  display: 'inline-flex',
                                  alignItems: 'center',
                                  gap: '4px',
                                  cursor: 'pointer',
                                  fontWeight: '500'
                                }}
                              >
                                <FileText size={12} /> Export Dossier
                              </button>
                            )}
                          </div>
                        </div>
                      ))
                    ) : (
                      <div style={{ color: '#64748b', fontSize: '0.85rem' }}>
                        No history records logged. This profile has no previous human review actions registered.
                      </div>
                    )}
                  </div>
                </div>

              </div>
            ) : null}
          </div>
        ) : (
          <div className="console-empty-state">
            <ClipboardList size={48} color="#64748b" />
            <h3>Interactive Investigation Console</h3>
            <p>Select a gig worker from the left roster to check raw telemetry data, run the multi-agent AI chain, and execute compliance interventions.</p>
          </div>
        )}
      </div>

      {showAppealModal && (
        <div className="modal-overlay">
          <div className="modal-content card">
            <div className="modal-header">
              <h3>Simulate Worker Appeal</h3>
              <button className="modal-close" onClick={() => setShowAppealModal(false)}><X size={18} /></button>
            </div>
            <div className="modal-body">
              <p style={{ color: 'var(--text-secondary)', fontSize: '0.875rem', marginBottom: '1rem', lineHeight: '1.5' }}>
                Simulate the gig worker contesting their warnings or flags. Explain the circumstances or technical glitches (e.g. GPS mismatch caused by local tower repairs).
              </p>
              <div className="hitl-field-group">
                <label>Appeal Reason</label>
                <textarea
                  className="hitl-textarea"
                  rows="4"
                  placeholder="Describe the reason for appeal..."
                  value={appealReasonInput}
                  onChange={e => setAppealReasonInput(e.target.value)}
                />
              </div>
            </div>
            <div className="modal-footer">
              <button 
                className="btn" 
                style={{ background: 'rgba(255, 255, 255, 0.05)', border: '1px solid var(--border-color)', color: 'var(--text-primary)' }} 
                onClick={() => setShowAppealModal(false)}
              >
                Cancel
              </button>
              <button 
                className="btn" 
                style={{ background: 'linear-gradient(135deg, #ef4444 0%, #b91c1c 100%)', color: 'white', fontWeight: 'bold' }} 
                onClick={submitAppeal}
              >
                Submit Appeal
              </button>
            </div>
          </div>
        </div>
      )}

      {showUploadModal && (
        <div className="modal-overlay">
          <div className="modal-content card">
            <div className="modal-header">
              <h3>Upload Verification Proof</h3>
              <button className="modal-close" onClick={() => setShowUploadModal(false)}><X size={18} /></button>
            </div>
            <div className="modal-body">
              <p style={{ color: 'var(--text-secondary)', fontSize: '0.875rem', marginBottom: '1rem', lineHeight: '1.5' }}>
                Submit concrete validation proofs (e.g. carrier tower GPS network logs, Apple Store device repair receipt) to resolve the anomalies.
              </p>
              <div className="hitl-field-group">
                <label>Proof Description / Logs</label>
                <textarea
                  className="hitl-textarea"
                  rows="4"
                  placeholder="Describe the uploaded evidence..."
                  value={proofInput}
                  onChange={e => setProofInput(e.target.value)}
                />
              </div>
            </div>
            <div className="modal-footer">
              <button 
                className="btn" 
                style={{ background: 'rgba(255, 255, 255, 0.05)', border: '1px solid var(--border-color)', color: 'var(--text-primary)' }} 
                onClick={() => setShowUploadModal(false)}
              >
                Cancel
              </button>
              <button 
                className="btn" 
                style={{ background: 'linear-gradient(135deg, #10b981 0%, #059669 100%)', color: 'white', fontWeight: 'bold' }} 
                onClick={submitProofs}
              >
                Upload Proof Documents
              </button>
            </div>
          </div>
        </div>
      )}

    </div>
  );
}
