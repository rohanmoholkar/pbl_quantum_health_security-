from flask import Flask, jsonify
import os
import random
import numpy as np
import joblib

app = Flask(__name__, static_folder='web', static_url_path='')

print("=== Booting Full-Stack AI Defense Server (CICIDS2017) ===")

MODEL_DIR = 'models'
DATA_DIR  = 'datasets/cicids2017'

# ── Load models ───────────────────────────────────────────────
try:
    model  = joblib.load(os.path.join(MODEL_DIR, 'cicids_rf_model.pkl'))
    scaler = joblib.load(os.path.join(MODEL_DIR, 'cicids_scaler.pkl'))
    le     = joblib.load(os.path.join(MODEL_DIR, 'cicids_label_encoder.pkl'))
    print("✓ CICIDS2017 Random Forest model loaded")
    print(f"  Model classes (binary): {model.classes_}")
    print(f"  Label encoder classes ({len(le.classes_)}): {list(le.classes_)}")
except Exception as e:  # missing file, or a pickle from another scikit-learn version
    print(f"✗ ERROR: Model could not be loaded — {e}")
    print("  Run: python research/build_demo.py --write  to rebuild the demo files.")
    model = scaler = le = None

# ── Load test samples ─────────────────────────────────────────
# We store the raw (pre-scaled) feature matrix alongside the binary
# ground-truth labels so the demo always tells the truth.
try:
    X_test   = np.load(os.path.join(DATA_DIR, 'X_test_sample.npy'))
    y_test   = np.load(os.path.join(DATA_DIR, 'y_test_sample.npy'))
    y_labels = np.load(os.path.join(DATA_DIR, 'y_test_labels.npy'), allow_pickle=True)

    # ── FIX: re-derive binary label from the multi-class string label
    # (avoids the index-drift mismatch in the original save logic)
    y_binary_from_labels = np.where(y_labels == 'BENIGN', 0, 1)

    print(f"✓ Loaded {len(X_test):,} authentic test samples")

    # Attack-type distribution in the loaded slice
    unique_lbls, lbl_counts = np.unique(y_labels, return_counts=True)
    for ul, lc in sorted(zip(unique_lbls, lbl_counts), key=lambda x: -x[1]):
        print(f"  {str(ul):<35} {lc:>8,} ({lc/len(y_labels)*100:.1f}%)")

except FileNotFoundError as e:
    print(f"✗ ERROR: Dataset file not found — {e}")
    print("  Run: git checkout -- datasets/cicids2017  to restore the test samples.")
    X_test = y_test = y_labels = y_binary_from_labels = None

print("Server Ready!")

# ── Displayed features: name → column index in the CICIDS2017 feature matrix ──
# (column 0 is the destination port; the original list was shifted by one)
DISPLAY_FEATURES = {
    "Flow Duration": 1, "Total Fwd Packets": 2, "Total Bwd Packets": 3,
    "Flow Bytes/s": 14, "Flow Packets/s": 15
}

# ── Attack-type severity / colour mapping for the frontend ────
ATTACK_META = {
    'BENIGN':                    {'severity': 'safe',     'color': '#22c55e', 'icon': '✓'},
    'DoS Hulk':                  {'severity': 'critical', 'color': '#ef4444', 'icon': '⚠'},
    'DoS GoldenEye':             {'severity': 'critical', 'color': '#ef4444', 'icon': '⚠'},
    'DoS slowloris':             {'severity': 'high',     'color': '#f97316', 'icon': '⚠'},
    'DoS Slowhttptest':          {'severity': 'high',     'color': '#f97316', 'icon': '⚠'},
    'DDoS':                      {'severity': 'critical', 'color': '#dc2626', 'icon': '⚡'},
    'PortScan':                  {'severity': 'medium',   'color': '#eab308', 'icon': '🔍'},
    'Bot':                       {'severity': 'high',     'color': '#f97316', 'icon': '🤖'},
    'FTP-Patator':               {'severity': 'medium',   'color': '#eab308', 'icon': '🔑'},
    'SSH-Patator':               {'severity': 'medium',   'color': '#eab308', 'icon': '🔑'},
    'Web Attack \ufffd Brute Force': {'severity': 'high',   'color': '#f97316', 'icon': '💥'},
    'Web Attack \ufffd Sql Injection':{'severity': 'critical','color': '#ef4444', 'icon': '💉'},
    'Web Attack \ufffd XSS':         {'severity': 'high',   'color': '#f97316', 'icon': '📜'},
    'Infiltration':              {'severity': 'critical', 'color': '#dc2626', 'icon': '🕵'},
    'Heartbleed':                {'severity': 'critical', 'color': '#dc2626', 'icon': '💔'},
}

# ── Routes ────────────────────────────────────────────────────

@app.route('/')
def index():
    return app.send_static_file('index.html')


@app.route('/health')
def health():
    return jsonify({
        "model_loaded":   model   is not None,
        "dataset_loaded": X_test  is not None,
        "samples":        int(len(X_test)) if X_test is not None else 0,
        "attack_types":   list(le.classes_) if le is not None else []
    })


@app.route('/api/analyze_traffic')
def analyze_traffic():
    if model is None or X_test is None:
        return jsonify({
            "status": "error",
            "message": "Model or dataset not loaded. The server log shows the command that fixes it."
        }), 503

    # ── Sample one authentic row ──────────────────────────────
    idx    = random.randint(0, len(X_test) - 1)
    sample = X_test[idx]

    # Ground truth derived from the multi-class string label (no index drift)
    true_label  = str(y_labels[idx])
    is_attack   = bool(y_binary_from_labels[idx] == 1)

    # ── Model inference (sample is already scaled) ────────────
    pred_binary  = int(model.predict(sample.reshape(1, -1))[0])
    proba        = model.predict_proba(sample.reshape(1, -1))[0]
    confidence   = float(np.max(proba) * 100)
    pred_is_attack = bool(pred_binary == 1)

    # ── Build display telemetry ───────────────────────────────
    # The stored sample is standardised; show the original units.
    raw = scaler.inverse_transform(sample.reshape(1, -1))[0]
    telemetry = {name: round(float(raw[i]), 2) for name, i in DISPLAY_FEATURES.items()}

    # ── Attack metadata for richer frontend display ───────────
    meta = ATTACK_META.get(true_label, {'severity': 'unknown', 'color': '#94a3b8', 'icon': '?'})

    return jsonify({
        "status":             "success",
        "dataset":            "CICIDS2017",
        "sample_index":       idx,
        "telemetry":          telemetry,

        # Ground truth
        "true_label":         true_label,
        "is_actual_attack":   is_attack,

        # Prediction
        "is_attack_prediction": pred_is_attack,
        "confidence":         confidence,
        "attack_proba":       float(proba[1]),
        "benign_proba":       float(proba[0]),

        # Enrichment
        "severity":           meta['severity'],
        "threat_color":       meta['color'],
        "threat_icon":        meta['icon'],
        "correct_prediction": bool(pred_is_attack == is_attack),
    })


if __name__ == '__main__':
    app.run(port=5001)  # no debug mode: its debugger can run code
