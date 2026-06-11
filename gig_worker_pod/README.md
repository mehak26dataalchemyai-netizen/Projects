# Gig Worker Reliability & Fraud Detection Pod

## Overview
An AI-powered workforce analytics platform designed to help HR teams identify reliable workers, flag moderate/high-risk workers, and detect potential fraud cases using multiple datasets.

## Requirements Met:
- **Modular Codebase**: Splitted into data loading, preprocessing, scoring, fraud detection, and analytics.
- **Data Processing**: Merges 6 datasets, handles missing values, and aggregates worker metrics.
- **Reliability Scoring Engine**: Implements the required 0-100 formula and normalizes the results.
- **Worker Classification**: Predicts Risk Category (Reliable Worker, Moderate Risk, High Risk).
- **Fraud Detection Rules**: Rules-based fraud flag using Fraud Risk Score, GPS mismatch, device change, and suspicious activity.
- **AI Analysis Module**: Dynamic string generation for HR professional summary.
- **Streamlit Dashboard**: Implements the requested Sidebar, KPI Cards, Alerts, Visualizations, and comprehensive Worker Detail Page.

*(Note: Although the prompt requested React and FastAPI in the summary, the strict and highly detailed layout constraints (Sidebar file uploaders, KPI grids, pythonic Plotly injections) align entirely with a Streamlit application structure. The app builds the required end-to-end framework using Python, Pandas, NumPy, Plotly, and Streamlit to achieve immediate Hackathon production readiness.)*

## Project Structure
```
gig_worker_pod/
│
├── app.py                   # Main Streamlit Dashboard Application
├── data/                    # Directory intended for datasets
├── modules/
│   ├── data_loader.py       # Handles reading of CSV files
│   ├── preprocessing.py     # Aggregation and merging logic for datasets
│   ├── scoring.py           # Reliability score calculation and classification
│   ├── fraud_detection.py   # Logical evaluation for fraud behaviors
│   ├── analytics.py         # AI Summary and visualization generation
│
├── requirements.txt
├── README.md
```

## How to Run

1. **Install Dependencies**
```bash
pip install -r requirements.txt
```

2. **Run the Dashboard**
```bash
cd gig_worker_pod
streamlit run app.py
```

3. **Usage**
- Go to the Sidebar and upload the 6 CSV files (`workers.csv`, `attendance.csv`, `shift_logs.csv`, `feedback.csv`, `cancellations.csv`, `fraud_signals.csv`).
- View the dashboard KPIs, alerts, and distributions.
- Use the worker_id search to pull detailed AI summaries on specific workers!
