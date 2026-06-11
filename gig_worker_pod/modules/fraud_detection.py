import pandas as pd

def detect_fraud(df):
    """Flags high-risk users and generates a fraud explanation."""
    def check_fraud(row):
        is_fraud = False
        reasons = []
        
        # Fraud Risk Score > 80
        if row.get('fraud_risk_score', 0) > 80:
            is_fraud = True
            reasons.append('Fraud Risk Score > 80')
            
        # gps_mismatch = Yes AND device_change = Yes
        gps_mismatch = str(row.get('gps_mismatch', '')).strip().lower() == 'yes'
        device_change = str(row.get('device_change', '')).strip().lower() == 'yes'
        if gps_mismatch and device_change:
            is_fraud = True
            reasons.append('GPS mismatch paired with Device change')
            
        # suspicious_activity_level = High
        if str(row.get('suspicious_activity_level', '')).strip().lower() == 'high':
            is_fraud = True
            reasons.append('Suspicious activity level is High')
            
        explanation = ' | '.join(reasons) if is_fraud else 'No alert'
        return pd.Series({'fraud_alert': is_fraud, 'fraud_explanation': explanation})

    fraud_info = df.apply(check_fraud, axis=1)
    df = pd.concat([df, fraud_info], axis=1)
    
    return df
