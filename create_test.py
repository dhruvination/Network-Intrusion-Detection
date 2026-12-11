import pandas as pd
from pathlib import Path
from train import load_real
from app.ml import clean_features

# Load real CICIDS2017 data
df = load_real(Path("data/raw"), 10000)

# Clean network features
features = clean_features(df)
features["Label"] = df["Label"].str.strip()

features = features.dropna()
features = features[
    (features.drop(columns="Label") >= 0).all(axis=1)
]

# Select up to 50 records from every traffic category
samples = []

for label, group in features.groupby("Label"):
    samples.append(
        group.sample(
            n=min(50, len(group)),
            random_state=42
        )
    )

result = pd.concat(samples)
result = result.sample(frac=1, random_state=42)

# Save mixed traffic
result.to_csv("real_mixed_traffic.csv", index=False)

print(result["Label"].value_counts())
print("CSV created successfully!")
