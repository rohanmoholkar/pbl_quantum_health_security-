"""Smoke test for the web demo.   .venv/bin/python tests/test_app.py"""
import os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT); sys.path.insert(0, ROOT)
import app as demo

client = demo.app.test_client()
for url in ("/", "/script.js", "/styles.css", "/health"):
    assert client.get(url).status_code == 200, url
for url in ("/app.py", "/.git/config", "/../app.py", "/models/cicids_rf_model.pkl"):   # only web/ may be served
    assert client.get(url).status_code == 404, url

correct = 0
for _ in range(50):
    r = client.get("/api/analyze_traffic"); d = r.get_json()
    assert r.status_code == 200, d
    assert d["is_actual_attack"] == (d["true_label"] != "BENIGN"), d
    assert set(d["telemetry"]) == set(demo.DISPLAY_FEATURES) and 50 <= d["confidence"] <= 100, d
    correct += d["correct_prediction"]
assert correct >= 45, f"only {correct} of 50 correct; model and samples do not match"

model, demo.model = demo.model, None
assert client.get("/api/analyze_traffic").status_code == 503      # missing model is reported, not a crash
demo.model = model
print(f"OK: demo serves only web/, {correct} of 50 predictions correct")
