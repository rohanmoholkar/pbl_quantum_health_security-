"""
qkd_model.py — QKD Secure Key Rate Simulation
==============================================
Models photon loss over SMF-28 fiber using a simplified GLLP formula.
Outputs a semi-log plot of SKR vs. distance for inclusion in the IEEE paper.

Physical Parameters (ITU-T G.652 SMF-28 at 1550nm):
  - Attenuation   : 0.2 dB/km  (standard telecom window)
  - Detector eff. : 0.10       (InGaAs APD, typical)
  - Dark count    : 1e-6       (per pulse)
  - Pulse rate    : 1e9 Hz     (1 GHz source)

Output: ieee_paper_latex/figures/qkd_skr_vs_distance.png
Reference Section: 3.1 / Figure 1 in main.tex
"""
import os
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np

# ── Physical Constants ────────────────────────────────────────
ATTENUATION_DB_PER_KM = 0.2    # SMF-28 fiber loss at 1550nm (dB/km)
DETECTOR_EFFICIENCY   = 0.1    # InGaAs APD single-photon detector
DARK_COUNT_RATE       = 1e-6   # Dark count probability per pulse
SOURCE_RATE_HZ        = 1e9    # 1 GHz pulsed photon source

FIG_DIR = os.path.join(os.path.dirname(__file__), '..', 'ieee_paper_latex', 'figures')
os.makedirs(FIG_DIR, exist_ok=True)


def calculate_photon_survival(distance_km: float) -> float:
    """Linear transmittance T = 10^(-alpha * L / 10) from Beer-Lambert law."""
    loss_db = ATTENUATION_DB_PER_KM * distance_km
    return 10 ** (-loss_db / 10)


def estimate_secure_key_rate(distance_km: float) -> float:
    """
    Estimates Secure Key Rate (SKR) in bits/second.

    Uses a simplified GLLP-inspired formula:
        SKR ~ f_s * T * eta * (1 - d / (T * eta))
    where:
        f_s = source pulse rate
        T   = fiber transmittance
        eta = detector efficiency
        d   = dark count rate

    Note: A full GLLP implementation requires decoy-state analysis
    and finite-key corrections not included here (see paper Sec. 7).
    """
    T = calculate_photon_survival(distance_km)
    raw_rate = SOURCE_RATE_HZ * T * DETECTOR_EFFICIENCY
    skr = raw_rate * (1.0 - (DARK_COUNT_RATE / (T * DETECTOR_EFFICIENCY)))
    return float(np.maximum(skr, 0))


# ── Simulation ────────────────────────────────────────────────
distances  = np.linspace(0, 150, 200)  # 0 to 150 km, 200 steps
skr_values = [estimate_secure_key_rate(d) for d in distances]

# Find the practical cutoff distance (where SKR falls below 1 bit/s)
cutoff_km = next((d for d, s in zip(distances, skr_values) if s < 1), 150)
print(f"Practical QKD range (SKR > 1 bit/s): {cutoff_km:.1f} km")

# ── Plot ──────────────────────────────────────────────────────
fig, ax = plt.subplots(figsize=(10, 6))
ax.semilogy(distances, skr_values, color='#22d3ee', linewidth=2.5, label='Secure Key Rate (GLLP model)')
ax.axvline(x=100, color='#ef4444', linestyle='--', linewidth=1.8, label='100 km practical limit')
ax.set_title('QKD Feasibility: Secure Key Rate vs. Fiber Distance\n(BB84 / SMF-28 / 1 GHz source)', fontsize=13)
ax.set_xlabel('Fiber Distance (km)', fontsize=12)
ax.set_ylabel('Secure Key Rate (bits/second) — Log Scale', fontsize=12)
ax.grid(True, which='both', linestyle='-', alpha=0.3)
ax.legend(fontsize=11)
fig.tight_layout()

out_path = os.path.join(FIG_DIR, 'qkd_skr_vs_distance.png')
fig.savefig(out_path, dpi=300)
print(f"Graph saved: {out_path}")

