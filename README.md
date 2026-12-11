# 🛡️ NetGuard — Network Intrusion Detection Using Machine Learning

A machine learning-powered cybersecurity dashboard that identifies suspicious network traffic using a Random Forest classifier. Built with **FastAPI, Jinja2 and Scikit-learn**, NetGuard provides single-flow predictions, batch CSV analysis, model evaluation and scan history through a responsive web interface.

![Python](https://img.shields.io/badge/Python-3.11%20%7C%203.12-3776AB?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-Backend-009688?logo=fastapi&logoColor=white)
![Scikit-learn](https://img.shields.io/badge/Scikit--learn-Random%20Forest-F7931E?logo=scikitlearn&logoColor=white)
![Jinja2](https://img.shields.io/badge/Jinja2-Templates-B41717?logo=jinja&logoColor=white)
![SQLite](https://img.shields.io/badge/SQLite-Database-003B57?logo=sqlite&logoColor=white)

## Overview

Network intrusion detection helps identify potentially harmful activities in computer networks. NetGuard applies supervised machine learning to pre-extracted network flow statistics and classifies traffic as normal (`BENIGN`) or a suspected intrusion. It is designed as an academic capstone project demonstrating the integration of cybersecurity, machine learning and web development.

## Features

- Interactive security dashboard with traffic statistics and attack distribution.
- Manual prediction using ten network flow features.
- Bulk CSV analysis with up to 5,000 records and an 8 MB upload limit.
- Multiclass attack detection with estimated prediction confidence.
- Downloadable prediction results in CSV format.
- Model evaluation with accuracy, precision, recall, F1-score, confusion matrix and feature importance.
- SQLite-based scan history storing aggregate analysis results.
- Synthetic demo dataset for quick setup and CICIDS2017 support for real-data training.
- Responsive Jinja2 frontend and interactive REST API documentation.

## Technology Stack

| Layer | Technology |
| --- | --- |
| Language | Python |
| Backend | FastAPI, Uvicorn |
| Frontend | Jinja2, HTML, CSS, JavaScript |
| Machine learning | Scikit-learn, Random Forest |
| Data processing | Pandas, NumPy |
| Model persistence | Joblib |
| Database | SQLite |
| Dataset | CICIDS2017 / synthetic demo data |

## System Architecture

```mermaid
flowchart TD
    A[Labelled network flow dataset] --> B[Data cleaning and feature selection]
    B --> C[Stratified train-test split]
    C --> D[Random Forest training and evaluation]
    D --> E[Saved model and metrics]
    F[Manual input or CSV upload] --> G[FastAPI input validation]
    E --> H[ML inference]
    G --> H
    H --> I[Normal or suspected intrusion]
    I --> J[Jinja2 dashboard and CSV results]
    I --> K[SQLite scan history]
```

## Dataset

The recommended real-world research dataset is **CICIDS2017**, published by the Canadian Institute for Cybersecurity at the University of New Brunswick.

- [Official CICIDS2017 dataset page](https://www.unb.ca/cic/datasets/ids-2017.html)
- Download the `MachineLearningCSV.zip` archive and extract the CSV files to `data/raw/`.
- The complete research dataset is not included in this repository.

The demo model supports `BENIGN`, `Brute Force`, `DDoS`, `DoS` and `PortScan`. Real-data training preserves the original dataset labels for classes retained after preprocessing and sampling, which may include additional attack categories.

### Input Features

| Required CSV column | Description |
| --- | --- |
| `Flow Duration` | Flow duration in microseconds |
| `Total Fwd Packets` | Forward packet count |
| `Total Backward Packets` | Backward packet count |
| `Total Length of Fwd Packets` | Total forward bytes |
| `Total Length of Bwd Packets` | Total backward bytes |
| `Flow Bytes/s` | Bytes per second |
| `Flow Packets/s` | Packets per second |
| `Packet Length Mean` | Average packet length |
| `SYN Flag Count` | SYN flag count |
| `ACK Flag Count` | ACK flag count |

All ten features must be finite, nonnegative numeric values. Column names are case-sensitive after whitespace trimming. Training files also require a `Label` column. Extra columns, including `Label`, are ignored during prediction.

## Installation and Setup

### 1. Clone the repository

```bash
git clone https://github.com/dhruvination/Network-Intrusion-Detection.git
cd Network-Intrusion-Detection
```

### 2. Create a virtual environment

Use Python 3.11 or 3.12 (64-bit). For Windows PowerShell:

```powershell
python --version
python -m venv .venv
```

### 3. Install dependencies

```powershell
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

### 4. Train the demo model

```powershell
.\.venv\Scripts\python.exe train.py --demo
```

This creates synthetic training data, trains the classifier and generates the model and metrics in `models/`. No external dataset is required for this mode.

### 5. Start the application

```powershell
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload
```

Open **http://127.0.0.1:8000** in your browser.

On Linux/macOS, create the environment using `python3 -m venv .venv` and replace `.\.venv\Scripts\python.exe` with `.venv/bin/python` in the remaining commands.

## Train on CICIDS2017

1. Download and extract `MachineLearningCSV.zip`.
2. Place its CSV files inside `data/raw/`.
3. Stop the application server and execute:

```powershell
.\.venv\Scripts\python.exe train.py --data data/raw
```

4. Restart the FastAPI server.

The trainer samples up to 40,000 rows per CSV by default to reduce memory usage. For a larger sample, use:

```powershell
.\.venv\Scripts\python.exe train.py --data data/raw --max-per-file 100000
```

Use `--max-per-file 0` to process all rows, which can require substantially more memory and training time. Rare categories with fewer than five retained examples are excluded and recorded in the training metrics.

## Machine Learning Workflow

1. Load labelled flow data.
2. Clean column names and convert selected features into numeric values.
3. Remove invalid, negative, duplicate and conflicting feature records.
4. Split the dataset into 75% training and 25% testing using stratification.
5. Train a class-balanced Random Forest classifier.
6. Evaluate the classifier on the held-out partition.
7. Save the trained model with Joblib and expose predictions through FastAPI.

Random Forest combines multiple decision trees to classify traffic and is well suited to structured tabular data.

## Model Performance

The original synthetic demo model was evaluated using 6,000 generated flow records (4,500 training and 1,500 testing).

| Evaluation metric | Demo result |
| --- | ---: |
| Accuracy | 88.53% |
| Macro precision | 83.10% |
| Macro recall | 82.75% |
| Macro F1-score | 82.86% |

**These results are from synthetic data, not CICIDS2017.** Results after real-data training depend on the selected records, retained attack classes and evaluation split. See the Model Performance page for the metrics of your current model. For a stronger assessment, evaluate on independent captures not used during training; random splits may overestimate generalization.

## How to Use

1. Start the server and open the dashboard.
2. Select **Single Prediction** to enter network flow features manually, or **CSV Analysis** for batch classification.
3. Download the sample CSV from the website for a quick demo, or upload a small compatible CSV from real network traffic.
4. Analyse the data and review predicted categories and confidence scores.
5. Download the results and inspect the Model Performance and Scan History pages.

The bundled `data/sample_traffic.csv` contains synthetic demo examples. After training on real data, use compatible real traffic examples instead; synthetic samples may not produce the expected attack predictions with a real-data-trained model.

## Application Routes

| Route | Method | Purpose |
| --- | --- | --- |
| `/` | GET | Security dashboard |
| `/predict` | GET, POST | Single-flow prediction |
| `/batch` | GET, POST | CSV batch analysis |
| `/model` | GET | Model metrics and evaluation |
| `/history` | GET | Scan history |
| `/sample.csv` | GET | Sample CSV download |
| `/api/health` | GET | Model readiness |
| `/api/predict` | POST | JSON-based flow prediction |
| `/docs` | GET | Swagger API documentation |

## Project Structure

```text
Network-Intrusion-Detection/
├── app/
│   ├── __init__.py
│   ├── main.py            # FastAPI routes and scan history
│   ├── config.py          # Configuration and feature schema
│   ├── ml.py              # Preprocessing and model inference
│   ├── templates/         # Jinja2 HTML pages
│   └── static/
│       └── style.css      # Dashboard styling
├── data/
│   ├── sample_traffic.csv # Demo input
│   └── raw/               # Local research CSVs (not committed)
├── models/                # Generated model and metrics
├── tests/
│   └── test_app.py
├── train.py
├── requirements.txt
├── .gitignore
└── README.md
```

## Testing

After training the model, run the application tests:

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

## Limitations and Responsible Use

- NetGuard analyses pre-extracted flow records rather than capturing live network packets.
- Predicted attacks are suspected intrusions, not definitive proof of malicious activity. Confidence is an uncalibrated model probability estimate.
- This is a local academic prototype, not a production firewall or intrusion prevention system.
- Use authorized network data only, keep the server on localhost and load only trusted Joblib models.
- Keep large datasets, local history, private network records and secrets out of GitHub. Trained artifacts can be regenerated using `train.py`.

## Future Enhancements

- Authorized real-time network flow ingestion.
- Comparative evaluation of additional machine learning algorithms.
- Improved minority-class detection and cross-capture evaluation.
- Explainable AI for individual predictions.
- Authentication, role-based access and secure deployment.
- Alert notifications and security monitoring integrations.

## Acknowledgements

- Canadian Institute for Cybersecurity (UNB) for CICIDS2017.
- FastAPI, Jinja2, Scikit-learn, Pandas and the Python open-source community.

---

Developed as a cybersecurity and machine learning capstone project.

If you find this project useful, consider giving the repository a ⭐.
