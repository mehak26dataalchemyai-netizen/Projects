import pandas as pd

def preprocess_and_merge(workers, attendance, shift_logs, feedback, cancellations, fraud_signals):
    """Merges all datasets and creates aggregated metrics."""
    # 1. Attendance Percentage
    att_agg = attendance.groupby('worker_id').agg(
        total_days=('date', 'count'),
        present_days=('status', lambda x: (x == 'Present').sum())
    ).reset_index()
    att_agg['attendance_percentage'] = (att_agg['present_days'] / att_agg['total_days']) * 100
    
    # 2. Average Customer Rating
    feed_agg = feedback.groupby('worker_id')['customer_rating'].mean().reset_index()
    feed_agg.rename(columns={'customer_rating': 'avg_customer_rating'}, inplace=True)
    
    # 3. Average Completion Rate
    shift_agg = shift_logs.groupby('worker_id')['completion_rate'].mean().reset_index()
    shift_agg.rename(columns={'completion_rate': 'avg_completion_rate'}, inplace=True)
    
    # 4. Total Cancellation Count
    if 'cancellation_count' not in cancellations.columns:
        if 'shifts_cancelled' in cancellations.columns and 'no_show_count' in cancellations.columns:
            cancellations['cancellation_count'] = cancellations['shifts_cancelled'] + cancellations['no_show_count']
        elif 'shifts_cancelled' in cancellations.columns:
            cancellations['cancellation_count'] = cancellations['shifts_cancelled']
        else:
            cancellations['cancellation_count'] = 0
            
    canc_agg = cancellations.groupby('worker_id')['cancellation_count'].sum().reset_index()
    canc_agg.rename(columns={'cancellation_count': 'total_cancellations'}, inplace=True)
    
    # 5. Fraud Signals deduplication or selection (assuming unique per worker)
    # Using fraud_signals as is since it should be 1:1 with worker_id
    
    # Merge all into one master dataframe
    df = workers.merge(att_agg[['worker_id', 'attendance_percentage']], on='worker_id', how='left')
    df = df.merge(feed_agg, on='worker_id', how='left')
    df = df.merge(shift_agg, on='worker_id', how='left')
    df = df.merge(canc_agg, on='worker_id', how='left')
    df = df.merge(fraud_signals, on='worker_id', how='left')
    
    # Handle missing values
    df['attendance_percentage'] = df['attendance_percentage'].fillna(0)
    df['avg_customer_rating'] = df['avg_customer_rating'].fillna(df['avg_customer_rating'].median() if not df['avg_customer_rating'].dropna().empty else 3.0)
    df['avg_completion_rate'] = df['avg_completion_rate'].fillna(0)
    df['total_cancellations'] = df['total_cancellations'].fillna(0)
    df['fraud_risk_score'] = df['fraud_risk_score'].fillna(0)
    
    df['gps_mismatch'] = df['gps_mismatch'].fillna('No')
    df['device_change'] = df['device_change'].fillna('No')
    df['suspicious_activity_level'] = df['suspicious_activity_level'].fillna('Low')
    
    return df
