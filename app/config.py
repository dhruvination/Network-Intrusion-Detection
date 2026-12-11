from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
MODEL = ROOT / 'models' / 'model.joblib'
DB = ROOT / 'data' / 'history.db'
FEATURES = {
    'Flow Duration': ('Duration (microseconds)', 120000),
    'Total Fwd Packets': ('Forward packet count', 12),
    'Total Backward Packets': ('Backward packet count', 10),
    'Total Length of Fwd Packets': ('Forward bytes', 4800),
    'Total Length of Bwd Packets': ('Backward bytes', 7200),
    'Flow Bytes/s': ('Bytes per second', 100000),
    'Flow Packets/s': ('Packets per second', 183),
    'Packet Length Mean': ('Mean packet length (bytes)', 545),
    'SYN Flag Count': ('SYN flag count', 1),
    'ACK Flag Count': ('ACK flag count', 1),
}
COLS = list(FEATURES)
MAX_BYTES = 8 * 1024 * 1024
MAX_ROWS = 5000
