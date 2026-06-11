import pandas as pd

def load_data(workers_path, attendance_path, shift_logs_path, feedback_path, cancellations_path, fraud_signals_path):
    """Loads all dataset CSVs into pandas DataFrames."""
    try:
        workers = pd.read_csv(workers_path)
        attendance = pd.read_csv(attendance_path)
        shift_logs = pd.read_csv(shift_logs_path)
        feedback = pd.read_csv(feedback_path)
        cancellations = pd.read_csv(cancellations_path)
        fraud_signals = pd.read_csv(fraud_signals_path)
        return workers, attendance, shift_logs, feedback, cancellations, fraud_signals
    except Exception as e:
        raise Exception(f"Failed to load data: {str(e)}")
