# NOTE (2026-12 audit): this is an ORIGINAL script, kept for history. It assumes a constant 3% error rate and therefore
# overestimates the rate. Superseded by research/qkd/.
# Its figures now go to ieee_paper_latex/figures/legacy/ and are not used in the paper.
# See docs/RESEARCH_AUDIT.md.
"""
qkd_model.py — QKD Secure Key Rate Simulation
==============================================
Models photon loss over SMF-28 fiber using a simplified GLLP formula.
Outputs a semi-log plot of SKR vs. distance for inclusion in the IEEE paper.

IMPORTANT: This is an *illustrative simulation* under explicitly stated
parameters. It does NOT represent a universal maximum secure distance.
QKD performance depends on fiber attenuation, wavelength, detector
efficiency, dark counts, QBER, error-correction efficiency, mean photon
number, finite-key effects, and protocol-specific details.

For distances beyond the simulated range, trusted relay nodes, twin-field
QKD, or satellite QKD links are required.

Simulation Parameters (explicitly stated for reproducibility):
  ┌────────────────────────────────┬──────────────────────┐
  │ Parameter                      │ Value                │
  ├────────────────────────────────┼──────────────────────┤
  │ Fiber type                     │ SMF-28 (ITU-T G.652) │
  │ Wavelength                     │ 1550 nm              │
  │ Fiber attenuation (α)          │ 0.2 dB/km            │
  │ Detector efficiency (η)        │ 0.10 (InGaAs APD)    │
  │ Dark count probability (p_d)   │ 1×10⁻⁶ per pulse     │
  │ Mean photon number (µ)         │ 0.5 (WCP source)     │
  │ QBER (e_d)                     │ 0.03 (3%)            │
  │ Error-correction efficiency (f)│ 1.16 (CASCADE)       │
  │ Pulse rate (f_s)               │ 1 GHz                │
  │ Distance range                 │ 0–150 km             │
  │ Finite-key corrections         │ Not included         │
  │ Decoy-state analysis           │ Not included         │
  └────────────────────────────────┴──────────────────────┘

Output: ieee_paper_latex/figures/legacy/qkd_skr_vs_distance.png
Reference Section: 3.1 / Figure 1 in main.tex
"""
import os
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np

# ── Physical Constants / Simulation Parameters ────────────────
FIBER_TYPE            = "SMF-28 (ITU-T G.652)"
WAVELENGTH_NM         = 1550
ATTENUATION_DB_PER_KM = 0.2     # Fiber loss at 1550nm (dB/km)
DETECTOR_EFFICIENCY   = 0.10    # InGaAs APD single-photon detector
DARK_COUNT_PROB       = 1e-6    # Dark count probability per pulse
MEAN_PHOTON_NUMBER    = 0.5     # Weak coherent pulse (WCP) source
QBER                  = 0.03    # Quantum Bit Error Rate (3%)
ERROR_CORR_EFFICIENCY = 1.16    # CASCADE protocol efficiency
SOURCE_RATE_HZ        = 1e9     # 1 GHz pulsed photon source
DISTANCE_MIN_KM       = 0
DISTANCE_MAX_KM       = 150
DISTANCE_STEPS        = 300

FIG_DIR = os.path.join(os.path.dirname(__file__), '..', 'ieee_paper_latex', 'figures', 'legacy')
os.makedirs(FIG_DIR, exist_ok=True)


def binary_entropy(x: float) -> float:
    """Binary Shannon entropy H_2(x) = -x·log₂(x) - (1-x)·log₂(1-x)."""
    if x <= 0 or x >= 1:
        return 0.0
    return -x * np.log2(x) - (1 - x) * np.log2(1 - x)


def calculate_transmittance(distance_km: float) -> float:
    """Channel transmittance T = 10^(-α·L / 10) from Beer-Lambert law."""
    loss_db = ATTENUATION_DB_PER_KM * distance_km
    return 10 ** (-loss_db / 10)


def estimate_secure_key_rate(distance_km: float) -> float:
    """
    Estimates Secure Key Rate (SKR) in bits/second using a simplified
    GLLP-inspired model for BB84 with weak coherent pulses.

    SKR ≈ f_s · µ · T · η · [1 - H₂(QBER)] - f_s · Q · f(e_d) · H₂(e_d)

    where:
        f_s  = source pulse rate
        µ    = mean photon number
        T    = fiber transmittance
        η    = detector efficiency
        Q    = detection probability ≈ µ·T·η + p_dark
        e_d  = QBER
        f    = error-correction inefficiency factor

    Note: A full GLLP implementation requires decoy-state analysis
    and finite-key corrections not included in this illustrative model.
    Actual deployed systems will yield more conservative SKR estimates.
    """
    T = calculate_transmittance(distance_km)

    # Detection probability (signal + dark counts)
    Q_mu = MEAN_PHOTON_NUMBER * T * DETECTOR_EFFICIENCY + DARK_COUNT_PROB

    # Information-theoretic key rate (simplified)
    privacy_amplification = 1.0 - binary_entropy(QBER)
    error_correction_cost = ERROR_CORR_EFFICIENCY * binary_entropy(QBER)

    skr = SOURCE_RATE_HZ * Q_mu * (privacy_amplification - error_correction_cost)

    return float(np.maximum(skr, 0))


# ── Simulation ────────────────────────────────────────────────
distances = np.linspace(DISTANCE_MIN_KM, DISTANCE_MAX_KM, DISTANCE_STEPS)
skr_values = [estimate_secure_key_rate(d) for d in distances]

# Find the practical cutoff distance (where SKR falls below 1 bit/s)
cutoff_km = next((d for d, s in zip(distances, skr_values) if s < 1), DISTANCE_MAX_KM)

# ── Print parameter table ─────────────────────────────────────
print("=" * 60)
print("  QKD Secure Key Rate Simulation")
print("  (Illustrative — BB84 / GLLP simplified model)")
print("=" * 60)
print()
print("  Simulation Parameters:")
print(f"  {'Fiber type':<32} {FIBER_TYPE}")
print(f"  {'Wavelength':<32} {WAVELENGTH_NM} nm")
print(f"  {'Fiber attenuation (α)':<32} {ATTENUATION_DB_PER_KM} dB/km")
print(f"  {'Detector efficiency (η)':<32} {DETECTOR_EFFICIENCY}")
print(f"  {'Dark count probability (p_d)':<32} {DARK_COUNT_PROB}")
print(f"  {'Mean photon number (µ)':<32} {MEAN_PHOTON_NUMBER}")
print(f"  {'QBER (e_d)':<32} {QBER} ({QBER*100:.0f}%)")
print(f"  {'Error-correction efficiency (f)':<32} {ERROR_CORR_EFFICIENCY}")
print(f"  {'Pulse rate (f_s)':<32} {SOURCE_RATE_HZ/1e9:.0f} GHz")
print(f"  {'Distance range':<32} {DISTANCE_MIN_KM}–{DISTANCE_MAX_KM} km")
print(f"  {'Finite-key corrections':<32} Not included")
print(f"  {'Decoy-state analysis':<32} Not included")
print()
print(f"  Practical cutoff (SKR > 1 bit/s): {cutoff_km:.1f} km")
print(f"  (Under these specific parameters only; NOT a universal limit)")
print()
print("  NOTE: For inter-hospital links exceeding this range,")
print("  trusted relay nodes or alternative QKD architectures")
print("  (twin-field QKD, satellite QKD) are required.")
print()

# ── Plot ──────────────────────────────────────────────────────
fig, ax = plt.subplots(figsize=(10, 7))

ax.semilogy(distances, skr_values, color='#22d3ee', linewidth=2.5,
            label='Secure Key Rate (simplified GLLP model)')

# Mark the cutoff as an annotation, not a hard universal limit
ax.axvline(x=cutoff_km, color='#f97316', linestyle='--', linewidth=1.5, alpha=0.7,
           label=f'SKR → 0 at {cutoff_km:.0f} km (this simulation)')

ax.set_title('QKD Feasibility: Secure Key Rate vs. Fiber Distance\n'
             '(BB84 / SMF-28 / Illustrative Simulation Under Stated Parameters)',
             fontsize=12, fontweight='bold')
ax.set_xlabel('Fiber Distance (km)', fontsize=12)
ax.set_ylabel('Secure Key Rate (bits/second) — Log Scale', fontsize=12)
ax.grid(True, which='both', linestyle='-', alpha=0.3)
ax.legend(fontsize=10, loc='upper right')

# Add parameter box to the figure
param_text = (
    f"Simulation Parameters:\n"
    f"  α = {ATTENUATION_DB_PER_KM} dB/km (SMF-28, 1550 nm)\n"
    f"  η = {DETECTOR_EFFICIENCY} (InGaAs APD)\n"
    f"  p_d = {DARK_COUNT_PROB} per pulse\n"
    f"  µ = {MEAN_PHOTON_NUMBER} (WCP source)\n"
    f"  QBER = {QBER*100:.0f}%\n"
    f"  f = {ERROR_CORR_EFFICIENCY} (CASCADE)\n"
    f"  f_s = {SOURCE_RATE_HZ/1e9:.0f} GHz\n"
    f"  Decoy/finite-key: not included"
)
ax.text(0.02, 0.02, param_text, transform=ax.transAxes, fontsize=7.5,
        verticalalignment='bottom', fontfamily='monospace',
        bbox=dict(boxstyle='round,pad=0.5', facecolor='#0f172a', alpha=0.85,
                  edgecolor='#334155'))

fig.tight_layout()

out_path = os.path.join(FIG_DIR, 'qkd_skr_vs_distance.png')
fig.savefig(out_path, dpi=300, bbox_inches='tight')
print(f"  Graph saved: {out_path}")
