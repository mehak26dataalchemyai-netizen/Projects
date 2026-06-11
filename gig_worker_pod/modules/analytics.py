def generate_professional_summary(row):
    """Generates an AI-like summary for a specific worker's profile."""
    worker_id = row['worker_id']
    risk_category = row['risk_category']
    att = row['attendance_percentage']
    comp = row['avg_completion_rate']
    fraud = row['fraud_alert']
    
    summary = f"Worker {worker_id} is classified as {risk_category}. "
    
    issues = []
    if att < 60:
        issues.append("low attendance")
    if comp < 50:
        issues.append("poor completion rate")
    if fraud:
        issues.append("elevated fraud indicators")
        
    if issues:
        summary += f"Identified issues include {', '.join(issues)}. "
        
    if risk_category == 'High Risk' or fraud:
        summary += "Immediate HR review is strongly recommended."
    elif risk_category == 'Moderate Risk':
        summary += "Monitor performance over the next period."
    else:
        summary += "Worker demonstrates consistent and reliable performance."
        
    return summary

def create_visualizations(df):
    """Generates Plotly figures for the dashboard."""
    figs = {}
    
    # 1. Reliability Score Distribution Histogram
    figs['rel_dist'] = px.histogram(
        df, x='reliability_score', color='risk_category',
        title='Reliability Score Distribution',
        category_orders={"risk_category": ["High Risk", "Moderate Risk", "Reliable Worker"]},
        color_discrete_map={"High Risk": "red", "Moderate Risk": "orange", "Reliable Worker": "green"}
    )
    
    # 2. Risk Category Pie Chart
    risk_counts = df['risk_category'].value_counts().reset_index()
    risk_counts.columns = ['Risk Category', 'Count']
    figs['risk_pie'] = px.pie(
        risk_counts, names='Risk Category', values='Count',
        title='Risk Category Distribution',
        color='Risk Category',
        color_discrete_map={"High Risk": "red", "Moderate Risk": "orange", "Reliable Worker": "green"}
    )
    
    # 3. Fraud Risk Score Distribution
    figs['fraud_dist'] = px.histogram(
        df, x='fraud_risk_score', title='Fraud Risk Score Distribution', color_discrete_sequence=['purple']
    )
    
    # 4. City-wise Worker Performance
    city_perf = df.groupby('city')['reliability_score'].mean().reset_index()
    figs['city_perf'] = px.bar(
        city_perf, x='city', y='reliability_score', title='Average Reliability Score by City',
        color='reliability_score', color_continuous_scale='Viridis'
    )
    
    # 5. Attendance Percentage Distribution
    figs['att_dist'] = px.histogram(df, x='attendance_percentage', title='Attendance Percentage Distribution')
    
    # 6. Completion Rate Distribution
    figs['comp_dist'] = px.histogram(df, x='avg_completion_rate', title='Completion Rate Distribution')
    
    return figs
