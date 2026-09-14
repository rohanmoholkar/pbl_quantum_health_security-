"""
pqc_compare.py — Post-Quantum Cryptography vs Classical Algorithm Benchmark
=============================================================================
Compares key generation latency and security strength between:
  - Classical: RSA-2048 (PKCS#1), ECC-256 (NIST P-256)
  - PQC (NIST-finalized): CRYSTALS-Kyber-512 (FIPS 203), Dilithium-II (FIPS 204)

Data source: NIST PQC Round 3 submission benchmarks (Intel Core i7-8700K reference).
Note: Values are representative approximations from published benchmarks.
For hardware-reproducible results, use liboqs or pqcrypto Python bindings
on a fixed reference platform.

Output: ieee_paper_latex/figures/pqc_comparison.png
Reference Section: 3.2 / Table I & Figure 2 in main.tex

Known refinement needed:
  - Replace approximated values with live measurements via:
      pip install liboqs-python
    and profile on a fixed CPU at fixed clock speed.
"""
import os
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np

FIG_DIR = os.path.join(os.path.dirname(__file__), '..', 'ieee_paper_latex', 'figures')
os.makedirs(FIG_DIR, exist_ok=True)

# ── Benchmark Data ────────────────────────────────────────────
# Sources: NIST PQC Round 3 evaluation reports; OpenSSL 3.x benchmarks
algorithms = ['RSA-2048', 'ECC-256', 'Kyber-512\n(NIST PQC)', 'Dilithium-II\n(NIST PQC)']

# Key Generation Time (microseconds) — lower is better
# RSA-2048: ~160ms average (highly variable); ECC-256: ~200µs; Kyber/Dilithium from NIST benchmarks
key_gen_time_us = [160_000, 200, 10, 20]

# Security Level (bits) — higher is better
# Note: RSA-2048 provides only ~112 classical bits of security (NIST SP 800-57)
security_bits = [112, 128, 128, 128]

colors_speed    = ['#ef4444', '#f97316', '#22d3ee', '#a78bfa']  # red→orange for classical, cyan/purple for PQC
colors_security = ['#64748b', '#94a3b8', '#22c55e', '#22c55e']

x     = np.arange(len(algorithms))
width = 0.35

# ── Plot ──────────────────────────────────────────────────────
fig, ax1 = plt.subplots(figsize=(11, 6))

# Left axis: Key generation time (log scale)
bars1 = ax1.bar(x - width / 2, key_gen_time_us, width,
                color=colors_speed, alpha=0.9, label='Key Gen Time (µs)')
ax1.set_yscale('log')
ax1.set_ylabel('Key Generation Time (µs) — Log Scale', fontsize=12, color='#1e293b')
ax1.tick_params(axis='y', labelcolor='#1e293b')
ax1.set_ylim(1, 10_000_000)

# Right axis: Security strength
ax2 = ax1.twinx()
bars2 = ax2.bar(x + width / 2, security_bits, width,
                color=colors_security, alpha=0.85, label='Security (bits)')
ax2.set_ylabel('Security Strength (bits)', fontsize=12, color='#475569')
ax2.tick_params(axis='y', labelcolor='#475569')
ax2.set_ylim(0, 180)

# Annotate bars
for bar, val in zip(bars1, key_gen_time_us):
    label = f'{val:,}µs' if val >= 1000 else f'{val}µs'
    ax1.text(bar.get_x() + bar.get_width() / 2, bar.get_height() * 1.5,
             label, ha='center', va='bottom', fontsize=9, color='#1e293b')

for bar, val in zip(bars2, security_bits):
    ax2.text(bar.get_x() + bar.get_width() / 2, val + 3,
             f'{val}b', ha='center', va='bottom', fontsize=9, color='#475569')

ax1.set_xticks(x)
ax1.set_xticklabels(algorithms, fontsize=10)
ax1.set_xlabel('Algorithm', fontsize=12)
ax1.set_title('Classical vs. Post-Quantum Cryptography: Key Generation Speed vs. Security\n'
              '(Source: NIST PQC Round 3 Reference Benchmarks)', fontsize=12)

# Combined legend
lines1, labels1 = ax1.get_legend_handles_labels()
lines2, labels2 = ax2.get_legend_handles_labels()
ax1.legend(lines1 + lines2, labels1 + labels2, loc='upper right', fontsize=10)

fig.tight_layout()
out_path = os.path.join(FIG_DIR, 'pqc_comparison.png')
fig.savefig(out_path, dpi=300)
print(f"Graph saved: {out_path}")
print(f"  Kyber-512 is {key_gen_time_us[0] // key_gen_time_us[2]:,}x faster than RSA-2048")
print(f"  Kyber-512 security: {security_bits[2]} bits (vs RSA-2048: {security_bits[0]} bits effective)")
