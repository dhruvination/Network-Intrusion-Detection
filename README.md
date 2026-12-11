# NetGuard | Network Intrusion Detection Using Machine Learning

A local capstone application for classifying pre-extracted network flow records with a Random Forest model. FastAPI + Jinja2 + SQLite; no frontend framework or cloud service required.

## Quick start (Windows PowerShell)

Install Python 3.11 or 3.12 (64-bit). Extract the ZIP and open a terminal in the `NetGuard` folder (the folder containing `train.py`).

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe train.py --demo
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload
```

Open http://127.0.0.1:8000. The commands use the virtual environment's Python directly so PowerShell activation policy does not interfere. If you have Python 3.11, substitute `py -3.11`. A bundled demo model is provided; training regenerates it for the installed dependency versions. On Linux/macOS use `python3 -m venv .venv`, then `.venv/bin/python` in place of the Windows Python path.

### Try the app

1. Open **Single prediction** and submit the example features.
2. Open **CSV analysis**, download the sample CSV, then upload it. The sample contains 40 synthetic holdout flows. Download the result CSV.
3. Open **Model performance** for accuracy, macro precision/recall/F1, confusion matrix and feature importance.
4. Open **Scan history** to see saved aggregate counts. Demo and user-trained runs are marked separately. Dashboard totals include both.
5. Open `/docs` for the interactive FastAPI API documentation. `/api/predict` takes a JSON object keyed by the ten exact feature names, with numeric values; `/api/health` reports model readiness.

## Real dataset training (recommended for final capstone)

Official CICIDS2017 dataset: https://www.unb.ca/cic/datasets/ids-2017.html

Download the `MachineLearningCSV.zip` archive and extract the labelled CSV files into `data/raw/` (nested directories are supported). The application uses ten numeric flow features from the dataset and preserves its original `Label` categories, including `BENIGN`. No real dataset is redistributed in this project.

```powershell
.\.venv\Scripts\python.exe train.py --data data/raw
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload
```

By default the trainer samples up to 40,000 rows from each CSV to reduce memory use. Set `--max-per-file 100000` for a larger sample or `--max-per-file 0` to use all rows (much higher memory and time). Rare classes with fewer than five retained rows are excluded and listed in metrics; some rare attacks may be missing from a sample. For inference, upload a small subset of real CSV rows (up to 5,000 / 8 MB). The label is ignored when predicting. The sample CSV remains synthetic even after training a real model; do not use it to evaluate real model performance.

The preprocessing strips header whitespace, converts numeric columns, removes invalid/negative rows for training, removes duplicate/conflicting feature vectors, and performs a stratified 75/25 random split. Inference rejects invalid input rather than silently imputing. A class-balanced Random Forest is fitted on the training partition only. Metrics come from the held-out test set. For stronger real-data evaluation, use a separate capture/day or external dataset, inspect label quality and class imbalance, and report per-class results. Random split scores can overestimate generalization.

## Required feature schema

| CSV header | Meaning |
|---|---|
| Flow Duration | Duration in microseconds |
| Total Fwd Packets | Forward packet count |
| Total Backward Packets | Backward packet count |
| Total Length of Fwd Packets | Total forward bytes |
| Total Length of Bwd Packets | Total backward bytes |
| Flow Bytes/s | Bytes per second |
| Flow Packets/s | Packets per second |
| Packet Length Mean | Average packet length in bytes |
| SYN Flag Count | SYN flag count |
| ACK Flag Count | ACK flag count |

Training also needs `Label`. Inference ignores extra columns. Values must be finite and nonnegative. Header names are case-sensitive after whitespace trimming.

## Architecture

```text
Training CSV / synthetic generator
    -> clean features & labels -> train/test split -> Random Forest
    -> models/model.joblib + metrics.json

Browser (Jinja2 HTML) / REST client
    -> FastAPI -> validate flow features -> loaded Random Forest
    -> predicted label + class probability -> results / CSV export
    -> SQLite (aggregate run history)
```

## Project structure

```text
NetGuard/
  app/
    main.py             FastAPI routes, SQLite and model loading
    config.py           Paths and feature schema
    ml.py               Preprocessing and inference
    templates/          Jinja2 pages
    static/style.css    Responsive dashboard
  data/
    sample_traffic.csv  Synthetic held-out examples
  models/
    model.joblib        Trained demo model
    metrics.json        Demo evaluation metrics
  tests/test_app.py     HTTP endpoint and validation tests
  train.py              Demo and real-data training
  requirements.txt      Tested dependency versions
  README.md
```

## Tests

After training:

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

## Limitations and responsible use

- Demo data is generated by code and not captured network traffic. Its accuracy is not real-world detection accuracy.
- This is a supervised, offline, flow-based classifier, not a real-time packet sniffer, firewall, attack generator or intrusion prevention system. Use only authorized data.
- Model confidence is an uncalibrated class probability estimate. A predicted attack may be a false positive; a benign prediction does not prove safety.
- Local academic prototype; no user authentication or hardened production upload infrastructure. Bind to localhost; do not expose publicly. Only load trusted local Joblib models because deserialization can execute code.
- SQLite retains aggregate counts, not uploaded network records. Delete `data/history.db` while the server is stopped to reset history.
