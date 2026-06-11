from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import List, Optional
import pandas as pd
from groq import Groq
import os
import json
from datetime import datetime
from dotenv import load_dotenv

from modules.data_loader import load_data
from modules.preprocessing import preprocess_and_merge
from modules.scoring import calculate_reliability
from modules.fraud_detection import detect_fraud
from modules.analytics import generate_professional_summary

load_dotenv()
API_KEY = os.getenv("GROQ_API_KEY")

app = FastAPI(title="Gig Guard Agentic API", version="2.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

DATA_PATHS = {
    "workers_path": "data/workers.csv",
    "attendance_path": "data/attendance.csv",
    "shift_logs_path": "data/shift_logs.csv",
    "feedback_path": "data/feedback.csv",
    "cancellations_path": "data/cancellations.csv",
    "fraud_signals_path": "data/fraud_signals.csv"
}

STATE_DB_PATH = "data/state_db.json"

def read_state_db():
    if not os.path.exists(STATE_DB_PATH):
        return {"worker_states": {}, "audit_logs": []}
    try:
        with open(STATE_DB_PATH, "r") as f:
            return json.load(f)
    except Exception:
        return {"worker_states": {}, "audit_logs": []}

def write_state_db(data):
    try:
        # Create directories if they do not exist
        os.makedirs(os.path.dirname(STATE_DB_PATH), exist_ok=True)
        with open(STATE_DB_PATH, "w") as f:
            json.dump(data, f, indent=2)
    except Exception as e:
        print(f"Error writing to state DB: {e}")

def get_processed_data():
    w, a, s, f, c, fs = load_data(**DATA_PATHS)
    df = preprocess_and_merge(w, a, s, f, c, fs)
    df = calculate_reliability(df)
    df = detect_fraud(df)
    
    # Read status overrides
    state_db = read_state_db()
    worker_states = state_db.get("worker_states", {})
    
    # Add status and audit info to the dataframe
    df['status'] = 'Active'
    df['override_notes'] = ''
    df['status_updated_at'] = ''
    df['submitted_proofs'] = ''
    df['appeal_active'] = False
    df['appeal_reason'] = ''
    df['appeal_date'] = ''
    
    for wid, state in worker_states.items():
        mask = df['worker_id'] == wid
        if mask.any():
            df.loc[mask, 'status'] = state.get('status', 'Active')
            df.loc[mask, 'override_notes'] = state.get('notes', '')
            df.loc[mask, 'status_updated_at'] = state.get('updated_at', '')
            df.loc[mask, 'submitted_proofs'] = state.get('submitted_proofs', '')
            df.loc[mask, 'appeal_active'] = state.get('appeal_active', False)
            df.loc[mask, 'appeal_reason'] = state.get('appeal_reason', '')
            df.loc[mask, 'appeal_date'] = state.get('appeal_date', '')
            
    return df

@app.get("/api/kpis")
def get_kpis():
    df = get_processed_data()
    return {
        "Total Workers": len(df),
        "Average Reliability": df['reliability_score'].mean(),
        "Reliable Workers": len(df[df['risk_category'] == 'Reliable Worker']),
        "Moderate Risk Workers": len(df[df['risk_category'] == 'Moderate Risk']),
        "High Risk Workers": len(df[df['risk_category'] == 'High Risk']),
        "Fraud Alerts": len(df[df['fraud_alert'] == True]),
        "Suspended Workers": len(df[df['status'] == 'Suspended']),
        "Coached Workers": len(df[df['status'] == 'Coached'])
    }

@app.get("/api/workers")
def get_workers(
    search: Optional[str] = None,
    city: Optional[str] = None,
    role: Optional[str] = None,
    risk_category: Optional[str] = None,
    status: Optional[str] = None,
    sort_by: Optional[str] = None,
    sort_order: Optional[str] = "desc",
    limit: Optional[int] = None,
    offset: int = 0
):
    df = get_processed_data()
    
    # 1. Search filter (by name or ID)
    if search:
        df = df[df['worker_id'].str.contains(search, case=False, na=False) | df['name'].str.contains(search, case=False, na=False)]
        
    # 2. Category filters
    if city and city != "All":
        df = df[df['city'] == city]
    if role and role != "All":
        df = df[df['role'] == role]
    if risk_category and risk_category != "All":
        df = df[df['risk_category'] == risk_category]
    if status and status != "All":
        df = df[df['status'] == status]
        
    # 3. Sorting
    if sort_by and sort_by in df.columns:
        ascending = (sort_order == "asc")
        df = df.sort_values(by=sort_by, ascending=ascending)
        
    # 4. Pagination
    if limit is not None:
        df = df.iloc[offset:offset+limit]
    else:
        df = df.iloc[offset:]
        
    return df.fillna("").to_dict('records')

@app.get("/api/workers/{worker_id}")
def get_worker_detail(worker_id: str):
    df = get_processed_data()
    worker_row = df[df['worker_id'] == worker_id]
    if worker_row.empty:
        raise HTTPException(status_code=404, detail="Worker not found")
        
    w_data = worker_row.fillna("").iloc[0].to_dict()
    
    # Fetch raw details
    w, a, s, f, c, fs = load_data(**DATA_PATHS)
    
    # Filter attendance records (last 30 days)
    att_records = a[a['worker_id'] == worker_id].sort_values('date', ascending=False).head(30).fillna("").to_dict('records')
    
    # Filter shift logs
    shift_records = s[s['worker_id'] == worker_id].sort_values('date', ascending=False).head(30).fillna("").to_dict('records')
    
    # Filter customer feedback
    feedback_records = f[f['worker_id'] == worker_id].head(30).fillna("").to_dict('records')
    
    # Filter cancellations
    c_filtered = c[c['worker_id'] == worker_id]
    cancellations_records = c_filtered.fillna("").to_dict('records') if not c_filtered.empty else []
    
    # Filter fraud signals
    fs_filtered = fs[fs['worker_id'] == worker_id]
    fraud_records = fs_filtered.fillna("").to_dict('records') if not fs_filtered.empty else []
    
    # Fetch specific worker audit logs
    state_db = read_state_db()
    worker_audit = [log for log in state_db.get("audit_logs", []) if log.get("worker_id") == worker_id]
    
    return {
        "profile": w_data,
        "attendance": att_records,
        "shifts": shift_records,
        "feedback": feedback_records,
        "cancellations": cancellations_records,
        "fraud_signals": fraud_records,
        "audit_logs": worker_audit
    }

class AgentRequest(BaseModel):
    query: str
    worker_id: Optional[str] = None

class HITLApproval(BaseModel):
    worker_id: str
    action: str
    approved: bool
    notes: Optional[str] = ""
    email_draft: Optional[str] = ""
    custom_action: Optional[str] = None

@app.post("/api/agent/investigate")
def agentic_chain(req: AgentRequest):
    """
    Multi-Agent Chain:
    1. Data Retriever Agent (Agent 1): Isolated profile and history metrics.
    2. Behavior Analyst Agent (Agent 2): Evaluates behavioral indicators and behavior score.
    3. Fraud Investigator Agent (Agent 3): Evaluates device patterns, GPS mismatch logs, and fraud score.
    4. Investigation Agent (Agent 4): Aggregates evidence and evaluates similarity to historical fraud patterns.
    5. Risk Scoring Agent (Agent 5): Synthesizes behavioral score and fraud score into a final reliability score.
    6. Policy & Consensus Agent (Agent 6): Confirms compliance guidelines, checks human triggers, and recommends final action.
    """
    if not API_KEY:
        raise HTTPException(status_code=500, detail="Groq API key not found")
        
    client = Groq(api_key=API_KEY)
    df = get_processed_data()
    
    # AGENT 1: Data Retriever
    target_id = None
    target_name = None
    
    # 1. Use worker_id from request if provided
    if req.worker_id:
        target_id = req.worker_id.strip()
    else:
        # 2. Try regex match for W followed by numbers
        import re
        match = re.search(r'\b(W\d+)\b', req.query, re.IGNORECASE)
        if match:
            target_id = match.group(1).upper()
        else:
            # 3. Fallback to LLM extraction
            retriever_prompt = f"Extract a worker ID or name from this query: '{req.query}'. Return just the exact worker ID or name, nothing else."
            try:
                res1 = client.chat.completions.create(
                    messages=[{"role": "user", "content": retriever_prompt}], model="llama-3.1-8b-instant"
                )
                extracted = res1.choices[0].message.content.strip().replace("'", "").replace("\"", "")
                extracted = re.sub(r'[.\s]+$', '', extracted)  # strip trailing dots/spaces
                if re.match(r'^W\d+$', extracted, re.IGNORECASE):
                    target_id = extracted.upper()
                else:
                    target_name = extracted
            except Exception as e:
                raise HTTPException(status_code=500, detail=f"LLM extraction failed: {str(e)}")

    # Lookup in dataframe
    worker_df = pd.DataFrame()
    if target_id:
        worker_df = df[df['worker_id'].str.upper() == target_id.upper()]
    
    if worker_df.empty and (target_name or target_id):
        lookup_term = target_name if target_name else target_id
        worker_df = df[df['name'].str.contains(lookup_term, case=False, na=False) | df['worker_id'].str.contains(lookup_term, case=False, na=False)]
        
    if worker_df.empty:
        raise HTTPException(status_code=404, detail=f"Worker '{target_id or target_name or req.query}' not found in the roster database.")
        
    w_data = worker_df.fillna("").iloc[0].to_dict()
    worker_id = w_data['worker_id']
    worker_name = w_data['name']
    
    # Load counts
    w, a, s, f, c, fs = load_data(**DATA_PATHS)
    att_count = len(a[a['worker_id'] == worker_id])
    present_count = len(a[(a['worker_id'] == worker_id) & (a['status'] == 'Present')])
    cancellations_count = int(w_data.get('total_cancellations', 0))
    rating = w_data.get('avg_customer_rating', 0)
    completion = w_data.get('avg_completion_rate', 0)
    fraud_risk = w_data.get('fraud_risk_score', 0)
    gps_mismatch = w_data.get('gps_mismatch', 'No')
    device_change = w_data.get('device_change', 'No')
    suspicious_level = w_data.get('suspicious_activity_level', 'Low')
    current_status = w_data.get('status', 'Active')
    
    b_score = w_data.get('behavior_score', 0)
    b_risk = w_data.get('behavior_risk_level', 'Low')
    reliability = w_data.get('reliability_score', 0)
    risk_cat = w_data.get('risk_category', 'Reliable Worker')
    submitted_proofs = w_data.get('submitted_proofs', '')
    appeal_active = w_data.get('appeal_active', False)
    appeal_reason = w_data.get('appeal_reason', '')
    
    agent1_out = f"Retrieved record for worker {worker_name} ({worker_id}).\n" \
                 f"Role: {w_data['role']}\nCity: {w_data['city']}\nExperience: {w_data['experience_years']} years.\n" \
                 f"Current status: {current_status}\nReliability score: {reliability}% ({risk_cat})\n" \
                 f"Behavior score: {b_score}% ({b_risk} risk)\nFraud score: {fraud_risk}/100\n" \
                 f"Active Appeal: {'Yes' if appeal_active else 'No'} (Reason: {appeal_reason if appeal_reason else 'N/A'})\n" \
                 f"Submitted Verification Proofs: {submitted_proofs if submitted_proofs else 'No proof files submitted yet.'}"
    
    # BEHAVIOR ANALYST
    analyst_prompt = f"""You are the Behavior Analyst for GigGuard.
    Analyze the performance history for worker {worker_name} (ID: {worker_id}).
    Metrics:
    - Current Profile Status: {current_status}
    - Attendance Percentage: {w_data['attendance_percentage']:.1f}% ({present_count} days present out of {att_count} total days)
    - Average Customer Rating: {rating:.2f} / 5.0
    - Average Shift Completion Rate: {completion:.1f}%
    - Total Cancellations/No-Shows: {cancellations_count}
    - Calculated Behavior Score: {b_score}/100 ({b_risk} Risk)
    - Active Appeal: {'Yes' if appeal_active else 'No'} (Reason: {appeal_reason if appeal_reason else 'N/A'})
    - Submitted Proofs/Documents: {submitted_proofs if submitted_proofs else 'None submitted.'}
    
    Write a concise analysis of this worker's behavioral reliability. Point out specific performance bottlenecks.
    You must align your explanation with the Current Profile Status:
    - If status is 'Active' or 'Verified': Assess if their behavioral metrics justify keeping this active status or if warning levels have been exceeded.
    - If status is 'Awaiting Proofs': Explain that the profile has been placed on hold pending proof submission, and note the missing info.
    - If status is 'Proofs Submitted': Carefully evaluate the submitted verification proofs. Explain if the proof (e.g. doctor logs, scheduling errors) justifies the bottlenecks (cancellations/no-shows) to clear them.
    - If status is 'Under Investigation': Address the active appeal reason if they contested warning flags. Evaluate if the explanation makes sense.
    - If status is 'Suspended': Assess if they have appealed or submitted proofs that justify restoring the account, or if the current attendance warrants keeping it suspended.
    - If status is 'Coached': Evaluate their compliance metrics post-coaching.
    
    CRITICAL INSTRUCTION FOR RELIABLE WORKERS:
    - If this worker is a 'Reliable Worker' (Reliability Score: {reliability} >= 80) and has low fraud signals (Fraud Score: {fraud_risk} <= 40), do NOT search for or exaggerate performance bottlenecks. Emphasize their excellent metrics (Attendance: {w_data['attendance_percentage']:.1f}%, Rating: {rating:.2f}/5) and confirm they are in high standing with no behavioral concerns. Keep the tone completely positive.
    
    Do not use markdown like asterisks (**). Output should be text."""
    
    try:
        res2 = client.chat.completions.create(
            messages=[{"role": "user", "content": analyst_prompt}], model="llama-3.1-8b-instant"
        )
        agent2_out = res2.choices[0].message.content.strip().replace("**", "")
    except Exception as e:
        agent2_out = f"Behavior analysis failed: {str(e)}"
        
    # FRAUD INVESTIGATOR
    fraud_prompt = f"""You are the Fraud Investigator for GigGuard.
    Evaluate the fraud indicators for worker {worker_name} (ID: {worker_id}).
    Indicators:
    - Current Profile Status: {current_status}
    - Fraud Risk Score: {fraud_risk} / 100
    - GPS Mismatch: {gps_mismatch}
    - Device Change: {device_change}
    - Suspicious Activity Level: {suspicious_level}
    - Active Fraud Flag: {w_data['fraud_alert']} (Explanation: {w_data.get('fraud_explanation', '')})
    - Active Appeal: {'Yes' if appeal_active else 'No'} (Reason: {appeal_reason if appeal_reason else 'N/A'})
    - Submitted Proofs/Documents: {submitted_proofs if submitted_proofs else 'None submitted.'}
    
    Synthesize these indicators and explain whether they represent high risk or systemic abuse (e.g., account sharing, location spoofing).
    You must align your explanation with the Current Profile Status:
    - If status is 'Active' or 'Verified': Explain if their security indicators are clear or if flags require restriction.
    - If status is 'Awaiting Proofs': State that system is waiting for worker to upload proofs of hardware or connection anomalies.
    - If status is 'Proofs Submitted': Analyze the submitted proofs (e.g. repair receipt, carrier GPS network logs). Explain if they successfully clarify and resolve the GPS mismatch, device change, or suspicious activity flags.
    - If status is 'Under Investigation': Review the appeal explanation for device/location anomalies.
    - If status is 'Suspended': Assess if the fraud signals remain unresolved, or if any submitted appeal/proof warrants reinstating them.
    - If status is 'Coached': Review if any device flags persisted post-coaching.
    
    CRITICAL INSTRUCTION FOR LOW-RISK PROFILES:
    - If Fraud Risk Score is low ({fraud_risk} <= 40) and there are no active flags (GPS Mismatch = {gps_mismatch}, Device Change = {device_change}), you MUST explicitly state that there are no fraud indicators, the profile is clean, and there is zero evidence of system abuse. Do NOT invent, hypothesize, or suggest potential fraud risks. Keep the report strictly clean and supportive.
    
    Do not use markdown like asterisks (**). Output should be text."""
    
    try:
        res3 = client.chat.completions.create(
            messages=[{"role": "user", "content": fraud_prompt}], model="llama-3.1-8b-instant"
        )
        agent3_out = res3.choices[0].message.content.strip().replace("**", "")
    except Exception as e:
        agent3_out = f"Fraud investigation failed: {str(e)}"
        
    # INVESTIGATION WORKSPACE
    investigation_prompt = f"""You are the Investigation Agent for GigGuard.
    Review the behavioral and fraud profiles for worker {worker_name} (ID: {worker_id}):
    - Current Profile Status: {current_status}
    Behavior Analysis:
    - Calculated Behavior Score: {b_score}/100
    - Attendance Rate: {w_data['attendance_percentage']:.1f}%
    - Customer Rating: {rating:.2f}/5.0
    - Cancellations: {cancellations_count}
    
    Security & Fraud Analysis:
    - Fraud Risk Score: {fraud_risk}/100
    - GPS Mismatch: {gps_mismatch}
    - Device Change: {device_change}
    - Suspicious Activity: {suspicious_level}
    - Active Appeal: {'Yes' if appeal_active else 'No'} (Reason: {appeal_reason if appeal_reason else 'N/A'})
    - Submitted Proofs/Documents: {submitted_proofs if submitted_proofs else 'None submitted.'}
    
    Investigate historical patterns and aggregate evidence. Compare this case to common gig economy exploits (e.g. credential sharing, GPS location spoofing, automated check-in bots).
    You must align your explanation with the Current Profile Status:
    - If status is 'Active' or 'Verified': Outline if they have a clean, trusted profile or if initial warning flags have been tripped.
    - If status is 'Awaiting Proofs': Explain that the case is paused awaiting verification proof files.
    - If status is 'Proofs Submitted': Thoroughly inspect the uploaded documents. Formulate a clear conclusion on whether the proof successfully clears the anomalies or is insufficient/fake.
    - If status is 'Under Investigation': Address the appeal details and explain how it affects the exploit analysis.
    - If status is 'Suspended': Assess if the suspension is justified by the evidence or if appeal/proof details show it should be reversed.
    
    CRITICAL POLICY INSTRUCTIONS:
    - If the worker is a "Reliable Worker" with high behavior score (e.g. >= 80), low cancellations (e.g. <= 2), and low fraud indicators (Fraud Risk Score <= 40, GPS Mismatch = No, Device Change = No, Suspicious Activity = Low), you MUST NOT fabricate suspicious risk indicators. Having a high behavior score and zero cancellations are POSITIVE markers of stellar performance, NOT signs of artificial profile manipulation.
    - Treat positive performance with praise. Only call out actual evidence-based anomalies if there is a real mismatch, high fraud risk, or high cancellation rate. Ensure that for a reliable worker, the report is entirely positive and contains zero warnings or false indicators.
    
    Write a detailed investigation report, evidence summary, and list of risk indicators (if any exist). Do not use markdown like asterisks (**). Output should be text."""
    
    try:
        res4 = client.chat.completions.create(
            messages=[{"role": "user", "content": investigation_prompt}], model="llama-3.1-8b-instant"
        )
        agent4_out = res4.choices[0].message.content.strip().replace("**", "")
    except Exception as e:
        agent4_out = f"Investigation report failed: {str(e)}"
        
    # RISK SCORER
    scoring_prompt = f"""You are the Risk Scorer for GigGuard.
    Synthesize the findings for worker {worker_name} (ID: {worker_id}):
    - Current Profile Status: {current_status}
    - Calculated Behavior Score: {b_score}/100
    - Fraud Risk Score: {fraud_risk}/100
    - Final Calculated Reliability Score: {reliability}/100
    - Final Risk Classification: {risk_cat}
    - Active Appeal: {'Yes' if appeal_active else 'No'} (Reason: {appeal_reason if appeal_reason else 'N/A'})
    - Submitted Proofs/Documents: {submitted_proofs if submitted_proofs else 'None submitted.'}
    
    Provide a professional breakdown of the final reliability score composition and risk classification. Explain how behavioral performance and security/fraud risk contributed to the final score, justifying the categorization of {risk_cat}.
    You must align your explanation with the Current Profile Status:
    - Explain if the current status ('{current_status}') matches the calculated risk classification.
    - If they are 'Awaiting Proofs' or 'Under Investigation', comment on how the pending status affects their risk standing.
    - If proofs were submitted ('Proofs Submitted') or an appeal is active, explain how this new context mitigates the behavioral and security risk calculations.
    - If the worker is classified as a 'Reliable Worker', emphasize that their score reflects a strong combination of high behavioral metrics and low security/fraud risks, framing this as a positive justification.
    
    CRITICAL RULE FOR RELIABLE WORKERS:
    - If the worker is classified as a 'Reliable Worker' ({risk_cat}), you MUST focus your analysis on explaining their high trust score and excellent standing. Do not raise hypothetical concerns or list potential risks for this worker. Keep the output entirely positive, professional, and clear of any negative bias.
    
    Do not use markdown like asterisks (**). Output should be text."""
    
    try:
        res5 = client.chat.completions.create(
            messages=[{"role": "user", "content": scoring_prompt}], model="llama-3.1-8b-instant"
        )
        agent5_out = res5.choices[0].message.content.strip().replace("**", "")
    except Exception as e:
        agent5_out = f"Risk scoring summary failed: {str(e)}"
        
    # COMPLIANCE POLICY ENGINE
    policy_prompt = f"""You are the Policy and Consensus Agent for GigGuard.
    Review the complete dossier for worker {worker_name} (ID: {worker_id}):
    - Current Profile Status: {current_status}
    - Behavior Risk: Behavior Score {b_score}/100 ({b_risk} Risk)
    - Fraud Risk: Fraud Score {fraud_risk}/100
    - Reliability Score: {reliability}/100 ({risk_cat})
    - Active Appeal: {'Yes' if appeal_active else 'No'} (Reason: {appeal_reason if appeal_reason else 'N/A'})
    - Submitted Proofs/Documents: {submitted_proofs if submitted_proofs else 'None submitted.'}
    
    Based on compliance guidelines and fair employment policy, propose the final recommended action.
    Options: 'Suspend Worker', 'Send Coaching Email', 'Under Investigation', 'Request Proofs from Worker', 'No Action'.
    
    Evaluate the following Triggers for Human Review:
    1. Is Fraud Score > 70? {'Yes' if fraud_risk > 70 else 'No'}
    2. Is Suspension Recommended? {'Yes' if risk_cat == 'High Risk' or w_data['fraud_alert'] else 'No'}
    3. Is Account Restriction Requested? {'Yes' if w_data['fraud_alert'] else 'No'}
    4. Are there significant unresolved anomalies (like GPS mismatch, device change, or high cancellations) and NO verification proofs are submitted? If yes, you should recommend 'Request Proofs from Worker' to allow them to clarify before initiating suspension.
    5. Have verification proofs been submitted that explain and resolve the anomalies? If yes, you should recommend 'No Action' or clear them.
    6. Is there an active appeal and the explanation is justified? Recommend request proofs or status updates accordingly.
    
    You must formulate the policy justification with respect to the Current Profile Status '{current_status}':
    - If current status is 'Awaiting Proofs': Recommended action should be 'Request Proofs from Worker' or 'Under Investigation' since proof is pending.
    - If current status is 'Proofs Submitted': Determine if the submitted proofs successfully clear the worker. If yes, recommend 'No Action' or 'Verify Worker' (which maps to No Action). If no, recommend 'Suspend Worker' or 'Send Coaching Email'.
    - If current status is 'Under Investigation': Determine if we should escalate to suspension, coach, request proofs, or clear them.
    - If current status is 'Suspended': Decide if the appeal details justify reinstating them to active.
    
    CRITICAL DECISION GUIDELINES:
    - If the worker's Reliability Classification is 'Reliable Worker' (score >= 80) and they have NO active fraud alerts (Fraud Risk Score <= 40, fraud_alert is False), your proposed action MUST be 'No Action'. Do not formulate warnings or flags.
    - If there are unresolved high-risk signals (e.g. GPS mismatch or device change) but NO proofs have been uploaded, recommend 'Request Proofs from Worker' instead of immediate suspension.
    - If verification proofs have been uploaded and they resolve the concern, recommend 'No Action' to clear the case.
    
    Output a valid JSON format with EXACTLY these keys:
    "findings_summary": "1-2 sentence summary of core consensus findings with respect to current status '{current_status}'",
    "proposed_action": "Suspend Worker" or "Send Coaching Email" or "Under Investigation" or "Request Proofs from Worker" or "No Action",
    "policy_justification": "Why this action complies with fair employment policy, evidence, and transition from current status '{current_status}'",
    "email_draft": "Subject: ... \\n\\nDear {worker_name}, ... \\n\\nBest regards, ... ",
    "confidence_score": 0-100 (percentage integer representing recommendation confidence)
    
    Ensure NO markdown is present in the values and output is strictly valid JSON."""
    
    try:
        res6 = client.chat.completions.create(
            messages=[{"role": "user", "content": policy_prompt}], 
            model="llama-3.1-8b-instant",
            response_format={"type": "json_object"}
        )
        policy_json = json.loads(res6.choices[0].message.content)
    except Exception as e:
        policy_json = {
            "findings_summary": "Policy verification encountered an error.",
            "proposed_action": "No Action",
            "policy_justification": f"Failsafe triggered due to LLM error: {str(e)}",
            "email_draft": "",
            "confidence_score": 50
        }
        
    agent6_out = f"Findings Summary: {policy_json.get('findings_summary', '')}\n" \
                 f"Proposed Action: {policy_json.get('proposed_action', '')}\n" \
                 f"Policy Justification: {policy_json.get('policy_justification', '')}\n" \
                 f"Consensus Confidence: {policy_json.get('confidence_score', 50)}%"

    # Collect active triggers
    active_triggers = []
    if fraud_risk > 70:
        active_triggers.append("Fraud Score > 70")
    if risk_cat == 'High Risk' or w_data['fraud_alert']:
        active_triggers.append("Suspension Recommended")
    if w_data['fraud_alert']:
        active_triggers.append("Account Restriction Requested")
    if w_data.get('gps_mismatch') == 'Yes' and w_data.get('device_change') == 'Yes':
        active_triggers.append("Verification Failed")
    # Appeal check: we'll check worker state details in hitl/appeals
    state_db = read_state_db()
    worker_states = state_db.get("worker_states", {})
    if worker_states.get(worker_id, {}).get("appeal_active"):
        active_triggers.append("Worker Appeal Raised")
        
    return {
        "worker": worker_name,
        "worker_id": worker_id,
        "behavior_score": b_score,
        "behavior_risk_level": b_risk,
        "fraud_score": fraud_risk,
        "reliability_score": reliability,
        "risk_category": risk_cat,
        "active_triggers": active_triggers,
        "agent_chain": [
            {"agent": "Data Retriever", "status": "Success", "output": agent1_out},
            {"agent": "Behavior Analyst", "status": "Success", "output": agent2_out},
            {"agent": "Fraud Investigator", "status": "Success", "output": agent3_out},
            {"agent": "Investigation Agent", "status": "Success", "output": agent4_out},
            {"agent": "Risk Scorer", "status": "Success", "output": agent5_out},
            {"agent": "Policy & Consensus", "status": "Success", "output": agent6_out}
        ],
        "proposed_action": policy_json.get("proposed_action", "No Action"),
        "email_draft": policy_json.get("email_draft", ""),
        "confidence_score": policy_json.get("confidence_score", 50),
        "hitl_required": True
    }

@app.post("/api/agent/hitl")
def hitl_action(req: HITLApproval):
    state_db = read_state_db()
    
    # Find worker details to log name
    df = get_processed_data()
    w_row = df[df['worker_id'] == req.worker_id]
    worker_name = w_row.iloc[0]['name'] if not w_row.empty else "Unknown"
    
    action_to_take = req.custom_action if req.custom_action else req.action
    
    # ACTION EXECUTION SERVICES (Suspension, Coaching, Investigation, Verification, Status Update)
    execution_logs = []
    
    if req.approved:
        status_result = "EXECUTED"
        if action_to_take == "Suspend Worker":
            status_val = "Suspended"
            execution_logs.append("[Suspension Service] Restricted app credentials and suspended account access.")
        elif action_to_take == "Send Coaching Email":
            status_val = "Coached"
            execution_logs.append("[Coaching/Training Service] Registered worker in mandatory reliability coaching training modules.")
        elif action_to_take == "Under Investigation":
            status_val = "Under Investigation"
            execution_logs.append("[Investigation Service] Issued temporary verification hold and assigned forensic investigator.")
        elif action_to_take == "Verify Worker":
            status_val = "Verified"
            execution_logs.append("[Verification Service] Cleared worker registry security flags and marked as fully verified.")
        elif action_to_take == "Request Proofs from Worker":
            status_val = "Awaiting Proofs"
            execution_logs.append("[Verification Service] Dispatched email/notification requesting verification proofs from worker. Case status set to Awaiting Proofs.")
        elif action_to_take == "Restore Worker" or action_to_take == "No Action":
            status_val = "Active"
            execution_logs.append("[Status Update Service] Restored/activated worker account in good standing.")
        else:
            status_val = "Active"
            execution_logs.append(f"[Status Update Service] Executed custom override update to status: {action_to_take}.")
    else:
        status_result = "REJECTED"
        status_val = "Active"
        execution_logs.append("[Abort Service] Proposed action rejected by human review officer. Operation aborted.")

    # AUDIT & NOTIFICATION SERVICES (Audit Logger, Email, SMS, In-App Notifications, Compliance Report Generator)
    notification_logs = []
    
    if req.approved:
        # Update worker state database
        w_state = state_db.get("worker_states", {}).get(req.worker_id, {})
        w_state.update({
            "status": status_val,
            "notes": req.notes,
            "updated_at": datetime.now().isoformat()
        })
        # If active status changes to verified or active, clear appeal flags
        if status_val in ["Verified", "Active"]:
            w_state["appeal_active"] = False
            w_state["appeal_reason"] = ""
            
        state_db["worker_states"][req.worker_id] = w_state
        
    notification_logs.append("[Audit Logger] Logged permanent consensus audit record.")
    
    if req.approved and action_to_take != "No Action":
        # Email Service
        if req.email_draft:
            notification_logs.append(f"[Email Service] Emailed worker regarding status transition to {status_val}.")
            
        # SMS Service
        sms_body = f"GigGuard Alert: Account updated to {status_val}. Please log in to view details."
        notification_logs.append(f"[SMS Service] Dispatched SMS alert: '{sms_body}'")
        
        # In-App Notifications
        notification_logs.append(f"[In-App Notifications] Posted critical dashboard alert for status {status_val}.")
        
    # Compliance Report Generator
    report_content = f"""==================================================
GIG WORKER RELIABILITY COMPLIANCE DOSSIER
==================================================
Case Timestamp    : {datetime.now().isoformat()}
Worker ID         : {req.worker_id}
Worker Name       : {worker_name}
Risk Category     : {w_row.iloc[0]['risk_category'] if not w_row.empty else 'Unknown'}
Reliability Score : {w_row.iloc[0]['reliability_score'] if not w_row.empty else '0'}%

--------------------------------------------------
DECISION DETAILS
--------------------------------------------------
Proposed Action   : {req.action}
Human Verdict     : {status_result}
Executed Action   : {action_to_take if req.approved else "None (Rejected)"}
Notes / Reason    : {req.notes if req.notes else "No notes provided."}

--------------------------------------------------
EXECUTION PHASE LOGS (Action Execution)
--------------------------------------------------
* {chr(10).join(execution_logs)}

--------------------------------------------------
AUDIT & NOTIFICATION LOGS (Audit & Dispatch)
--------------------------------------------------
* {chr(10).join(notification_logs)}

--------------------------------------------------
EMAIL TRANSMISSION LOG
--------------------------------------------------
{req.email_draft if req.email_draft else "No email template dispatched."}

==================================================
Generated automatically by GigGuard Hybrid Pod.
"""
    notification_logs.append("[Compliance Report Generator] Formatted downloadable PDF/dossier compliance dossier.")
    
    audit_item = {
        "timestamp": datetime.now().isoformat(),
        "worker_id": req.worker_id,
        "worker_name": worker_name,
        "proposed_action": req.action,
        "executed_action": action_to_take if req.approved else "None (Rejected)",
        "approved": req.approved,
        "status": status_result,
        "notes": req.notes,
        "email_draft": req.email_draft if req.approved and req.email_draft else "",
        "execution_logs": execution_logs,
        "notification_logs": notification_logs,
        "compliance_report": report_content
    }
    state_db["audit_logs"].append(audit_item)
    write_state_db(state_db)
    
    return {
        "message": f"Action '{action_to_take}' for {worker_name} ({req.worker_id}) was {status_result} by compliance officer.",
        "audit": audit_item
    }

@app.get("/api/audit-logs")
def get_audit_logs():
    state_db = read_state_db()
    # Sort audit logs by timestamp descending
    logs = state_db.get("audit_logs", [])
    try:
        logs = sorted(logs, key=lambda x: x.get("timestamp", ""), reverse=True)
    except Exception:
        pass
    return logs

from fastapi.responses import PlainTextResponse

@app.get("/api/workers/{worker_id}/report")
def get_compliance_report(worker_id: str):
    state_db = read_state_db()
    # Find the latest audit log entry for this worker that contains a compliance report
    worker_logs = [log for log in state_db.get("audit_logs", []) if log.get("worker_id") == worker_id and "compliance_report" in log]
    
    if not worker_logs:
        df = get_processed_data()
        w_row = df[df['worker_id'] == worker_id]
        if w_row.empty:
            raise HTTPException(status_code=404, detail="Worker not found")
        w_data = w_row.iloc[0]
        report_content = f"""==================================================
GIG WORKER RELIABILITY COMPLIANCE DOSSIER (SNAPSHOT)
==================================================
Case Timestamp    : {datetime.now().isoformat()}
Worker ID         : {worker_id}
Worker Name       : {w_data['name']}
Risk Category     : {w_data['risk_category']}
Reliability Score : {w_data['reliability_score']}%

No formal compliance action has been approved yet. This is a snapshot of the worker profile.
==================================================
"""
        return PlainTextResponse(
            content=report_content, 
            media_type="text/plain", 
            headers={"Content-Disposition": f"attachment; filename=compliance_report_{worker_id}.txt"}
        )
        
    # Sort logs by timestamp descending and take the latest one
    worker_logs = sorted(worker_logs, key=lambda x: x.get("timestamp", ""), reverse=True)
    latest_report = worker_logs[0]["compliance_report"]
    return PlainTextResponse(
        content=latest_report, 
        media_type="text/plain", 
        headers={"Content-Disposition": f"attachment; filename=compliance_report_{worker_id}.txt"}
    )

class AppealRequest(BaseModel):
    reason: str

@app.post("/api/workers/{worker_id}/appeal")
def raise_appeal(worker_id: str, req: AppealRequest):
    state_db = read_state_db()
    
    # Verify worker exists
    df = get_processed_data()
    w_row = df[df['worker_id'] == worker_id]
    if w_row.empty:
        raise HTTPException(status_code=404, detail="Worker not found")
        
    worker_name = w_row.iloc[0]['name']
    
    # Update state
    w_state = state_db.get("worker_states", {}).get(worker_id, {})
    w_state.update({
        "appeal_active": True,
        "appeal_reason": req.reason,
        "appeal_date": datetime.now().isoformat(),
        "status": "Under Investigation"  # Set status under investigation when appeal is raised
    })
    state_db["worker_states"][worker_id] = w_state
    
    # Log in audit
    audit_item = {
        "timestamp": datetime.now().isoformat(),
        "worker_id": worker_id,
        "worker_name": worker_name,
        "proposed_action": "Process Worker Appeal",
        "executed_action": "Status updated to Under Investigation",
        "approved": True,
        "status": "EXECUTED",
        "notes": f"Worker raised appeal: '{req.reason}'",
        "email_draft": ""
    }
    state_db["audit_logs"].append(audit_item)
    write_state_db(state_db)
    
    return {
        "message": f"Appeal raised successfully for {worker_name} ({worker_id}). Risk scoring agent has flagged the profile for compliance review.",
        "worker_state": w_state
    }

class ProofRequest(BaseModel):
    proof_description: str

@app.post("/api/workers/{worker_id}/submit-proofs")
def submit_proofs(worker_id: str, req: ProofRequest):
    state_db = read_state_db()
    
    # Verify worker exists
    df = get_processed_data()
    w_row = df[df['worker_id'] == worker_id]
    if w_row.empty:
        raise HTTPException(status_code=404, detail="Worker not found")
        
    worker_name = w_row.iloc[0]['name']
    
    # Update state
    w_state = state_db.get("worker_states", {}).get(worker_id, {})
    w_state.update({
        "submitted_proofs": req.proof_description,
        "status": "Proofs Submitted",
        "proofs_submitted_at": datetime.now().isoformat()
    })
    state_db["worker_states"][worker_id] = w_state
    
    # Log in audit
    audit_item = {
        "timestamp": datetime.now().isoformat(),
        "worker_id": worker_id,
        "worker_name": worker_name,
        "proposed_action": "Worker Submits Verification Proofs",
        "executed_action": "Status updated to Proofs Submitted",
        "approved": True,
        "status": "EXECUTED",
        "notes": f"Worker submitted verification proofs: '{req.proof_description}'",
        "email_draft": ""
    }
    state_db["audit_logs"].append(audit_item)
    write_state_db(state_db)
    
    return {
        "message": f"Verification proofs submitted successfully for {worker_name} ({worker_id}). Case status updated to Proofs Submitted.",
        "worker_state": w_state
    }

