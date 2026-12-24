# NOTE (2026-12 audit): this is an ORIGINAL script, kept for history. Gaussian noise creates flows that cannot exist;
# superseded by the constrained attacks in research/ids/evasion.py.
# Its figures now go to ieee_paper_latex/figures/legacy/ and are not used in the paper.
# See docs/RESEARCH_AUDIT.md.
"""
adversarial_robustness.py — Adversarial Robustness Evaluation
=============================================================
Tests how robust the trained Random Forest IDS model is against
adversarial perturbations (simulated feature manipulation).

Applies increasing levels of Gaussian noise to test features and
measures the degradation in F1-score.

This quantifies how vulnerable the detector is against adaptive
attackers who may attempt:
  - Adversarial traffic crafting / evasion
  - Feature manipulation
  - Data poisoning (not tested here — requires retraining)
  - Model drift (not tested — requires temporal data)

Output: ieee_paper_latex/figures/legacy/adversarial_robustness.png
"""

import os
import sys
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import joblib

from sklearn.metrics import f1_score, accuracy_score, precision_score, recall_score

MODEL_DIR = 'models'
DATA_DIR  = 'datasets/cicids2017'
FIG_DIR   = 'ieee_paper_latex/figures/legacy'
os.makedirs(FIG_DIR, exist_ok=True)

# ── Load model and test data ──────────────────────────────────
print("=" * 60)
print("  Adversarial Robustness Evaluation")
print("=" * 60)

try:
    model = joblib.load(os.path.join(MODEL_DIR, 'cicids_rf_model.pkl'))
    scaler = joblib.load(os.path.join(MODEL_DIR, 'cicids_scaler.pkl'))
    X_test = np.load(os.path.join(DATA_DIR, 'X_test_sample.npy'))
    y_test = np.load(os.path.join(DATA_DIR, 'y_test_sample.npy'))
    y_binary = y_test
    print(f"  ✓ Model loaded, {len(X_test):,} test samples")
except FileNotFoundError as e:
    print(f"  ✗ ERROR: {e}")
    print("  Run cicids2017_training.py first to generate models and test data.")
    sys.exit(1)

# ── Noise levels to evaluate ─────────────────────────────────
# Gaussian noise with std = fraction of each feature's std deviation
noise_levels = [0, 0.01, 0.02, 0.05, 0.1, 0.15, 0.2, 0.3, 0.5, 0.75, 1.0]

# Use a subsample for speed
sample_size = min(20000, len(X_test))
X_eval = X_test[:sample_size]
y_eval = y_binary[:sample_size]

# Feature standard deviations (for scaling noise)
feature_stds = np.std(X_eval, axis=0)
feature_stds[feature_stds == 0] = 1  # Avoid division by zero

# ── Evaluate at each noise level ──────────────────────────────
print(f"\n  Evaluating {len(noise_levels)} noise levels on {sample_size:,} samples...")
print(f"\n  {'Noise σ':>10} {'F1':>8} {'Acc':>8} {'Prec':>8} {'Recall':>8} {'ΔF1':>8}")
print("  " + "-" * 52)

metrics = {
    'noise': [], 'f1': [], 'accuracy': [],
    'precision': [], 'recall': []
}

baseline_f1 = None

for noise_std in noise_levels:
    if noise_std == 0:
        X_noisy = X_eval
    else:
        noise = np.random.RandomState(42).normal(
            0, noise_std, size=X_eval.shape
        ) * feature_stds
        X_noisy = X_eval + noise

    y_pred = model.predict(X_noisy)
    f1 = f1_score(y_eval, y_pred, average='binary')
    acc = accuracy_score(y_eval, y_pred)
    prec = precision_score(y_eval, y_pred, average='binary', zero_division=0)
    rec = recall_score(y_eval, y_pred, average='binary', zero_division=0)

    if baseline_f1 is None:
        baseline_f1 = f1

    delta_f1 = f1 - baseline_f1

    metrics['noise'].append(noise_std)
    metrics['f1'].append(f1)
    metrics['accuracy'].append(acc)
    metrics['precision'].append(prec)
    metrics['recall'].append(rec)

    print(f"  {noise_std:>10.2f} {f1:>8.4f} {acc:>8.4f} {prec:>8.4f} {rec:>8.4f} {delta_f1:>+8.4f}")

# ── Plot ──────────────────────────────────────────────────────
fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14, 6))

# F1 degradation
ax1.plot(metrics['noise'], metrics['f1'], 'o-', color='#22d3ee', linewidth=2.5,
         markersize=8, label='F1 Score')
ax1.plot(metrics['noise'], metrics['accuracy'], 's--', color='#a78bfa', linewidth=1.5,
         markersize=6, alpha=0.7, label='Accuracy')
ax1.axhline(y=baseline_f1, color='#22c55e', linestyle=':', linewidth=1.5,
            alpha=0.7, label=f'Baseline F1 = {baseline_f1:.4f}')
ax1.set_xlabel('Gaussian Noise σ (× feature std)', fontsize=12)
ax1.set_ylabel('Score', fontsize=12)
ax1.set_title('IDS Robustness: F1 & Accuracy vs. Adversarial Noise', fontsize=12)
ax1.legend(fontsize=10)
ax1.grid(True, alpha=0.2)
ax1.set_ylim([0, 1.05])

# Precision vs Recall under noise
ax2.plot(metrics['noise'], metrics['precision'], 'o-', color='#f97316', linewidth=2,
         markersize=7, label='Precision')
ax2.plot(metrics['noise'], metrics['recall'], 's-', color='#ef4444', linewidth=2,
         markersize=7, label='Recall')
ax2.set_xlabel('Gaussian Noise σ (× feature std)', fontsize=12)
ax2.set_ylabel('Score', fontsize=12)
ax2.set_title('Precision & Recall Degradation Under Noise', fontsize=12)
ax2.legend(fontsize=10)
ax2.grid(True, alpha=0.2)
ax2.set_ylim([0, 1.05])

fig.suptitle('Adversarial Robustness Evaluation: Random Forest IDS (CICIDS2017)\n'
             'Simulated feature manipulation via Gaussian noise perturbation',
             fontsize=13, fontweight='bold')
fig.tight_layout(rect=[0, 0, 1, 0.92])

out_path = os.path.join(FIG_DIR, 'adversarial_robustness.png')
fig.savefig(out_path, dpi=300, bbox_inches='tight')
plt.close()

print(f"\n  ✓ Graph saved: {out_path}")
print(f"\n  Baseline F1:      {baseline_f1:.4f}")
print(f"  F1 at σ=0.1:      {metrics['f1'][noise_levels.index(0.1)]:.4f}")
print(f"  F1 at σ=0.5:      {metrics['f1'][noise_levels.index(0.5)]:.4f}")
print(f"  F1 at σ=1.0:      {metrics['f1'][noise_levels.index(1.0)]:.4f}")
print()
print("  NOTE: This tests basic Gaussian perturbation robustness.")
print("  Sophisticated adversarial attacks (e.g., FGSM, PGD, C&W)")
print("  require gradient-based methods applicable to neural network models.")
