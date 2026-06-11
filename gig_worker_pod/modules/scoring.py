import pandas as pd
import numpy as np

def calculate_behavior_score(df):
    """Calculates behavior score (0-100) and risk level based on performance metrics (Agent 2)."""
    # Penalize cancellations up to a maximum penalty of 100
    cancellation_score = (100 - (df['total_cancellations'] * 5)).clip(lower=0)
    rating_score = (df['avg_customer_rating'] / 5.0) * 100
    
    df['behavior_score'] = (
        df['attendance_percentage'] * 0.30 +
        df['avg_completion_rate'] * 0.30 +
        rating_score * 0.20 +
        cancellation_score * 0.20
    ).round(2)
    
    def classify_behavior(score):
        if score >= 80:
            return 'Low'
        elif score >= 60:
            return 'Medium'
        else:
            return 'High'
            
    df['behavior_risk_level'] = df['behavior_score'].apply(classify_behavior)
    return df

def calculate_reliability(df):
    """Calculates final reliability score by combining behavior and fraud risk (Agent 5)."""
    if 'behavior_score' not in df.columns:
        df = calculate_behavior_score(df)
        
    # Reliability combines Behavior (60%) and Security/Fraud Safety (40%)
    # Fraud safety is 100 - fraud_risk_score
    fraud_safety = 100 - df['fraud_risk_score']
    
    df['reliability_score'] = (df['behavior_score'] * 0.60 + fraud_safety * 0.40).round(2)
    
    # Worker Classification
    def classify_worker(score):
        if score >= 80:
            return 'Reliable Worker'
        elif score >= 60:
            return 'Moderate Risk'
        else:
            return 'High Risk'
            
    df['risk_category'] = df['reliability_score'].apply(classify_worker)
    return df

