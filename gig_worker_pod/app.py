import streamlit as st
import pandas as pd
import os
import groq

from modules.data_loader import load_data
from modules.preprocessing import preprocess_and_merge
from modules.scoring import calculate_reliability
from modules.fraud_detection import detect_fraud
from modules.analytics import generate_professional_summary, create_visualizations

# Page Configuration
st.set_page_config(page_title="Gig Worker Reliability Pod", layout="wide", page_icon="👷")

st.title("AI-Powered Gig Worker Reliability & Fraud Detection Pod")

# --- SIDEBAR & API KEY ---
st.sidebar.header("Configuration")
groq_api_key = st.sidebar.text_input("Groq API Key (Optional for Real AI)", type="password", help="Get a free key from console.groq.com")

if groq_api_key:
    client = groq.Groq(api_key=groq_api_key)

# Local data paths
DATA_PATHS = {
    "workers_path": "data/workers.csv",
    "attendance_path": "data/attendance.csv",
    "shift_logs_path": "data/shift_logs.csv",
    "feedback_path": "data/feedback.csv",
    "cancellations_path": "data/cancellations.csv",
    "fraud_signals_path": "data/fraud_signals.csv"
}

# Check if data exists locally
data_ready = all(os.path.exists(p) for p in DATA_PATHS.values())

if data_ready:
    with st.spinner("Processing Local Data..."):
        w, a, s, f, c, fs = load_data(**DATA_PATHS)
        df = preprocess_and_merge(w, a, s, f, c, fs)
        df = calculate_reliability(df)
        df = detect_fraud(df)
        
        df['ai_summary'] = df.apply(generate_professional_summary, axis=1)

    # --- TOP KPI CARDS ---
    st.header("Executive Summary")
    col1, col2, col3, col4, col5, col6 = st.columns(6)
    col1.metric("Total Workers", len(df))
    col2.metric("Avg Reliability", f"{df['reliability_score'].mean():.1f}")
    col3.metric("Reliable Workers", len(df[df['risk_category'] == 'Reliable Worker']))
    col4.metric("Moderate Risk", len(df[df['risk_category'] == 'Moderate Risk']))
    col5.metric("High Risk", len(df[df['risk_category'] == 'High Risk']))
    col6.metric("Fraud Alerts", len(df[df['fraud_alert'] == True]))

    # --- ALERTS SECTION ---
    st.header("Active Alerts")
    alerts = []
    
    att_alerts = len(df[df['attendance_percentage'] < 60])
    comp_alerts = len(df[df['avg_completion_rate'] < 50])
    high_fraud = len(df[df['fraud_risk_score'] > 80])
    high_canc = len(df[df['total_cancellations'] > 10])
    low_rating = len(df[df['avg_customer_rating'] < 3])
    
    if att_alerts > 0: alerts.append(f"⚠️ {att_alerts} workers with Attendance < 60%")
    if comp_alerts > 0: alerts.append(f"⚠️ {comp_alerts} workers with Completion Rate < 50%")
    if high_fraud > 0: alerts.append(f"🚨 {high_fraud} workers with Fraud Risk Score > 80")
    if high_canc > 0: alerts.append(f"⚠️ {high_canc} workers with Cancellation Count > 10")
    if low_rating > 0: alerts.append(f"⚠️ {low_rating} workers with Customer Rating < 3")
    
    if alerts:
        for alert in alerts:
            st.warning(alert)
    else:
        st.success("No active alerts across the workforce.")

    # --- FILTERS ---
    st.sidebar.header("Global Filters")
    all_cities = ["All"] + list(df['city'].unique())
    all_roles = ["All"] + list(df['role'].unique())
    all_categories = ["All"] + list(df['worker_category'].unique())
    all_risks = ["All", "Reliable Worker", "Moderate Risk", "High Risk"]
    
    selected_city = st.sidebar.selectbox("Filter by City", all_cities)
    selected_role = st.sidebar.selectbox("Filter by Role", all_roles)
    selected_category = st.sidebar.selectbox("Filter by Worker Category", all_categories)
    selected_risk = st.sidebar.selectbox("Filter by Risk Category", all_risks)

    # Apply Filters
    filtered_df = df.copy()
    if selected_city != "All": filtered_df = filtered_df[filtered_df['city'] == selected_city]
    if selected_role != "All": filtered_df = filtered_df[filtered_df['role'] == selected_role]
    if selected_category != "All": filtered_df = filtered_df[filtered_df['worker_category'] == selected_category]
    if selected_risk != "All": filtered_df = filtered_df[filtered_df['risk_category'] == selected_risk]

    # --- VISUALIZATIONS ---
    st.header("Workforce Analytics")
    figs = create_visualizations(filtered_df)
    
    row1_c1, row1_c2 = st.columns(2)
    with row1_c1: st.plotly_chart(figs['rel_dist'], use_container_width=True)
    with row1_c2: st.plotly_chart(figs['risk_pie'], use_container_width=True)
    
    row2_c1, row2_c2 = st.columns(2)
    with row2_c1: st.plotly_chart(figs['fraud_dist'], use_container_width=True)
    with row2_c2: st.plotly_chart(figs['city_perf'], use_container_width=True)
    
    row3_c1, row3_c2 = st.columns(2)
    with row3_c1: st.plotly_chart(figs['att_dist'], use_container_width=True)
    with row3_c2: st.plotly_chart(figs['comp_dist'], use_container_width=True)
    
    # --- Top 10 DataFrames ---
    st.subheader("Top Performers Overview")
    tcol1, tcol2 = st.columns(2)
    with tcol1:
        st.markdown("**Top 10 Reliable Workers**")
        top_reliable = filtered_df[filtered_df['risk_category'] == 'Reliable Worker'].nlargest(10, 'reliability_score')
        st.dataframe(top_reliable[['worker_id', 'name', 'reliability_score']])
    with tcol2:
        st.markdown("**Top 10 High Risk Workers**")
        top_risk = filtered_df[filtered_df['risk_category'] == 'High Risk'].nsmallest(10, 'reliability_score')
        st.dataframe(top_risk[['worker_id', 'name', 'reliability_score']])

    # --- WORKER DETAIL PAGE ---
    st.header("Worker Detail View")
    search_id = st.sidebar.text_input("Search worker by worker_id")
    
    if search_id:
        worker_data = df[df['worker_id'] == search_id]
        if not worker_data.empty:
            w_row = worker_data.iloc[0]
            st.subheader(f"Profile: {w_row['name']} ({w_row['worker_id']})")
            
            d_col1, d_col2, d_col3 = st.columns(3)
            with d_col1:
                st.markdown(f"**City:** {w_row['city']}")
                st.markdown(f"**Role:** {w_row['role']}")
                st.markdown(f"**Experience:** {w_row['experience_years']} years")
            with d_col2:
                st.markdown(f"**Attendance:** {w_row['attendance_percentage']:.2f}%")
                st.markdown(f"**Completion Rate:** {w_row['avg_completion_rate']:.2f}%")
                st.markdown(f"**Customer Rating:** {w_row['avg_customer_rating']:.2f} / 5.0")
            with d_col3:
                st.markdown(f"**Cancellations:** {w_row['total_cancellations']}")
                st.markdown(f"**Fraud Risk Score:** {w_row['fraud_risk_score']}")
                st.markdown(f"**Fraud Alert:** {'Yes' if w_row['fraud_alert'] else 'No'} ({w_row['fraud_explanation']})")
                
            st.metric("Reliability Score", w_row['reliability_score'])
            st.markdown(f"**Risk Category:** {w_row['risk_category']}")
            
            # Request Real LLM Summary if API Key is configured
            if groq_api_key:
                st.markdown("### Generative AI Deep Dive")
                if st.button("Generate Real LLM Summary (Powered by Llama 3)"):
                    with st.spinner("Calling Groq Llama 3..."):
                        try:
                            prompt = f"""
                            You are an expert HR Analyst and Fraud Investigator. 
                            Write a professional 1-paragraph summary assessing the following gig worker.
                            Identify their reliability, performance risks, and any potential fraud alerts.
                            Provide a final recommendation for HR. Do not hallucinate data. Keep it concise.
                            
                            Worker Profile:
                            Name: {w_row['name']}
                            Role: {w_row['role']} in {w_row['city']}
                            Reliability Score: {w_row['reliability_score']} ({w_row['risk_category']})
                            Attendance: {w_row['attendance_percentage']}%
                            Completion Rate: {w_row['avg_completion_rate']}%
                            Customer Rating: {w_row['avg_customer_rating']}/5.0
                            Fraud Risk Score: {w_row['fraud_risk_score']}
                            Fraud Alert Active: {w_row['fraud_alert']}
                            """
                            
                            chat_completion = client.chat.completions.create(
                                messages=[
                                    {
                                        "role": "system",
                                        "content": "You are a helpful HR assistant."
                                    },
                                    {
                                        "role": "user",
                                        "content": prompt,
                                    }
                                ],
                                model="llama3-8b-8192",
                            )
                            st.success(chat_completion.choices[0].message.content)
                        except Exception as e:
                            st.error(f"Error connecting to LLM: {str(e)}")
            else:
                st.info(f"**Basic Auto-Generated Summary:**\n{w_row['ai_summary']}")
                st.caption("Provide a Groq API Key in the sidebar to unlock real LLM generation (Llama 3).")
        else:
            st.error("Worker ID not found.")

else:
    st.error("Dataset files not found in the `data` folder. Please ensure the 6 CSV files are placed in `gig_worker_pod/data/`.")
