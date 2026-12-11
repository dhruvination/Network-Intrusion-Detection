import numpy as np
import pandas as pd
from .config import COLS

# Real CICIDS2017 files have leading spaces in some headers.
def clean_features(df):
    df = df.copy()
    df.columns = [str(c).strip().lstrip('\ufeff').strip() for c in df.columns]
    if df.columns.duplicated().any():
        raise ValueError('Duplicate column names after trimming whitespace.')
    missing = [c for c in COLS if c not in df]
    if missing:
        raise ValueError('Missing columns: ' + ', '.join(missing))
    return df[COLS].apply(pd.to_numeric, errors='coerce').replace([np.inf, -np.inf], np.nan)

def validate_features(df):
    x = clean_features(df)
    if x.empty:
        raise ValueError('No traffic rows supplied.')
    bad = x.isna().any(axis=1) | (x < 0).any(axis=1)
    if bad.any():
        rows = ', '.join(str(i + 1) for i in np.flatnonzero(bad.to_numpy())[:8])
        raise ValueError(f'Invalid, missing or negative values in data row(s): {rows}.')
    return x

def predict(bundle, df):
    x = validate_features(df)
    model = bundle['model']
    probs = model.predict_proba(x)
    indices = probs.argmax(axis=1)
    return [dict(row=i+1, label=str(model.classes_[j]),
                 status='Normal' if str(model.classes_[j]).upper() == 'BENIGN' else 'Suspected intrusion',
                 confidence=round(float(probs[i, j])*100, 2)) for i, j in enumerate(indices)]
