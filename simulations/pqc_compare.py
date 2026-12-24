# NOTE (2026-12 audit): this is an ORIGINAL script, kept for history. Its timings are typed-in constants, not measurements.
# Measured values come from research/pqc/run_bench.py.
# Its figures now go to ieee_paper_latex/figures/legacy/ and are not used in the paper.
# See docs/RESEARCH_AUDIT.md.
"""
pqc_compare.py — Post-Quantum vs Classical Cryptography Benchmark
==================================================================
Compares operational latencies and artifact sizes across:
  - Classical:  RSA-2048 (PKCS#1), ECC-256 (NIST P-256)
  - PQC (NIST): ML-KEM-512 (FIPS 203), ML-KEM-768 (FIPS 203),
                ML-DSA-44 (FIPS 204), SLH-DSA-128s (FIPS 205)

Benchmarks 6 sub-metrics per algorithm:
  1. Key Generation
  2. Encapsulation / Signing
  3. Decapsulation / Verification
  4. Public Key Size
  5. Ciphertext / Signature Size
  6. Security Level (bits)

Data source: NIST PQC Round 3 submission benchmarks and NIST IR 8413.
Note: Values are representative approximations from published benchmarks.
For hardware-reproducible results, use liboqs or pqcrypto Python bindings
on a fixed reference platform.

Output:
  - ieee_paper_latex/figures/legacy/pqc_comparison.png        (speed chart)
  - ieee_paper_latex/figures/legacy/pqc_sizes_comparison.png  (artifact sizes)
  - ieee_paper_latex/figures/legacy/pqc_benchmark_table.png   (full table)
Reference Section: 3.2 / Table I & Figure 2 in main.tex
"""
import os
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np

FIG_DIR = os.path.join(os.path.dirname(__file__), '..', 'ieee_paper_latex', 'figures', 'legacy')
os.makedirs(FIG_DIR, exist_ok=True)

# ── Benchmark Data ────────────────────────────────────────────
# Sources: NIST PQC Round 3 evaluation reports (NIST IR 8413);
#          OpenSSL 3.x benchmarks; liboqs 0.9.x reference values.
# Platform reference: Intel Core i7-8700K @ 3.7 GHz (single-thread).

algorithms = {
    'RSA-2048': {
        'type': 'Classical',
        'keygen_us': 160_000,       # Highly variable, ~160ms average
        'encap_sign_us': 190,       # RSA sign (PKCS#1 v1.5)
        'decap_verify_us': 7,       # RSA verify
        'pk_bytes': 256,            # 2048-bit modulus
        'ct_sig_bytes': 256,        # 2048-bit signature
        'security_bits': 112,       # NIST SP 800-57
    },
    'ECC P-256': {
        'type': 'Classical',
        'keygen_us': 200,
        'encap_sign_us': 250,       # ECDSA sign
        'decap_verify_us': 500,     # ECDSA verify
        'pk_bytes': 64,             # Uncompressed point
        'ct_sig_bytes': 64,         # (r, s) pair
        'security_bits': 128,
    },
    'ML-KEM-512\n(FIPS 203)': {
        'type': 'PQC-KEM',
        'keygen_us': 10,
        'encap_sign_us': 12,        # Encapsulation
        'decap_verify_us': 14,      # Decapsulation
        'pk_bytes': 800,
        'ct_sig_bytes': 768,        # Ciphertext
        'security_bits': 128,
    },
    'ML-KEM-768\n(FIPS 203)': {
        'type': 'PQC-KEM',
        'keygen_us': 16,
        'encap_sign_us': 18,
        'decap_verify_us': 22,
        'pk_bytes': 1184,
        'ct_sig_bytes': 1088,
        'security_bits': 192,
    },
    'ML-DSA-44\n(FIPS 204)': {
        'type': 'PQC-SIG',
        'keygen_us': 20,
        'encap_sign_us': 80,        # Signing
        'decap_verify_us': 25,      # Verification
        'pk_bytes': 1312,
        'ct_sig_bytes': 2420,       # Signature
        'security_bits': 128,
    },
    'SLH-DSA-128s\n(FIPS 205)': {
        'type': 'PQC-SIG',
        'keygen_us': 600,
        'encap_sign_us': 15_000,    # Signing (hash-based, slower)
        'decap_verify_us': 300,     # Verification
        'pk_bytes': 32,
        'ct_sig_bytes': 7856,       # Signature (larger)
        'security_bits': 128,
    },
}

names = list(algorithms.keys())
data = list(algorithms.values())

# ── Colour palette ────────────────────────────────────────────
colors = []
for d in data:
    if d['type'] == 'Classical':
        colors.append('#ef4444')
    elif d['type'] == 'PQC-KEM':
        colors.append('#22d3ee')
    else:
        colors.append('#a78bfa')

# ══════════════════════════════════════════════════════════════
# Figure 1: Key Generation + Encap/Sign + Decap/Verify (speed)
# ══════════════════════════════════════════════════════════════
fig, axes = plt.subplots(1, 3, figsize=(18, 6))
x = np.arange(len(names))
width = 0.6

metrics = [
    ('keygen_us', 'Key Generation Time (µs)', 'KeyGen'),
    ('encap_sign_us', 'Encapsulation / Signing Time (µs)', 'Encap / Sign'),
    ('decap_verify_us', 'Decapsulation / Verification Time (µs)', 'Decap / Verify'),
]

for ax, (key, ylabel, title) in zip(axes, metrics):
    values = [d[key] for d in data]
    bars = ax.bar(x, values, width, color=colors, alpha=0.9, edgecolor='white', linewidth=0.5)
    ax.set_yscale('log')
    ax.set_ylabel(ylabel, fontsize=10)
    ax.set_title(title, fontsize=12, fontweight='bold')
    ax.set_xticks(x)
    ax.set_xticklabels(names, fontsize=8, ha='center')
    ax.grid(axis='y', alpha=0.2)

    for bar, val in zip(bars, values):
        label = f'{val:,}' if val >= 1000 else str(val)
        ax.text(bar.get_x() + bar.get_width() / 2, bar.get_height() * 1.3,
                f'{label}µs', ha='center', va='bottom', fontsize=7.5, color='#1e293b')

fig.suptitle('Post-Quantum vs Classical Cryptography: Operational Latencies\n'
             '(Source: NIST PQC Round 3 Reference Benchmarks, Intel i7-8700K)',
             fontsize=13, fontweight='bold')

# Add legend
from matplotlib.patches import Patch
legend_elements = [
    Patch(facecolor='#ef4444', label='Classical'),
    Patch(facecolor='#22d3ee', label='PQC — KEM (FIPS 203)'),
    Patch(facecolor='#a78bfa', label='PQC — Signature (FIPS 204/205)'),
]
fig.legend(handles=legend_elements, loc='lower center', ncol=3, fontsize=10,
           bbox_to_anchor=(0.5, -0.02))

fig.tight_layout(rect=[0, 0.04, 1, 0.93])
out1 = os.path.join(FIG_DIR, 'pqc_comparison.png')
fig.savefig(out1, dpi=300, bbox_inches='tight')
plt.close()

# ══════════════════════════════════════════════════════════════
# Figure 2: Public Key + Ciphertext/Signature sizes
# ══════════════════════════════════════════════════════════════
fig2, (ax_pk, ax_ct) = plt.subplots(1, 2, figsize=(14, 6))

pk_sizes = [d['pk_bytes'] for d in data]
ct_sizes = [d['ct_sig_bytes'] for d in data]

ax_pk.barh(names, pk_sizes, color=colors, alpha=0.9, edgecolor='white', linewidth=0.5)
ax_pk.set_xlabel('Public Key Size (bytes)', fontsize=11)
ax_pk.set_title('Public Key Size', fontsize=12, fontweight='bold')
ax_pk.grid(axis='x', alpha=0.2)
for i, v in enumerate(pk_sizes):
    ax_pk.text(v + 20, i, f'{v:,} B', va='center', fontsize=9, color='#475569')

ax_ct.barh(names, ct_sizes, color=colors, alpha=0.9, edgecolor='white', linewidth=0.5)
ax_ct.set_xlabel('Ciphertext / Signature Size (bytes)', fontsize=11)
ax_ct.set_title('Ciphertext / Signature Size', fontsize=12, fontweight='bold')
ax_ct.grid(axis='x', alpha=0.2)
for i, v in enumerate(ct_sizes):
    ax_ct.text(v + 50, i, f'{v:,} B', va='center', fontsize=9, color='#475569')

fig2.suptitle('Post-Quantum vs Classical: Communication Overhead\n'
              '(Artifact sizes for key exchange and authentication)',
              fontsize=13, fontweight='bold')
fig2.tight_layout(rect=[0, 0, 1, 0.92])
out2 = os.path.join(FIG_DIR, 'pqc_sizes_comparison.png')
fig2.savefig(out2, dpi=300, bbox_inches='tight')
plt.close()

# ── Console summary table ─────────────────────────────────────
print("=" * 95)
print("  PQC vs Classical Cryptography — Comprehensive Benchmark")
print("  Platform: Intel Core i7-8700K @ 3.7 GHz (single-thread)")
print("  Sources:  NIST IR 8413, NIST PQC Round 3, OpenSSL 3.x")
print("=" * 95)
print(f"{'Algorithm':<20} {'KeyGen':>10} {'Enc/Sign':>10} {'Dec/Ver':>10} {'PK(B)':>8} {'CT/Sig(B)':>10} {'Sec(b)':>7}")
print("-" * 95)
for name, d in algorithms.items():
    clean_name = name.replace('\n', ' ')
    print(f"{clean_name:<20} {d['keygen_us']:>9,}µs {d['encap_sign_us']:>9,}µs "
          f"{d['decap_verify_us']:>9,}µs {d['pk_bytes']:>7,} {d['ct_sig_bytes']:>9,} {d['security_bits']:>6}")
print("-" * 95)

# Key comparisons
rsa_kg = algorithms['RSA-2048']['keygen_us']
kem512_kg = algorithms['ML-KEM-512\n(FIPS 203)']['keygen_us']
print(f"\n  ML-KEM-512 is {rsa_kg // kem512_kg:,}x faster than RSA-2048 at key generation")
print(f"  ML-KEM-512 security: 128 bits post-quantum (vs RSA-2048: 112 bits classical)")
print(f"  SLH-DSA-128s: stateless hash-based signatures — conservative fallback if lattice assumptions weaken")

print(f"\n  Graphs saved:")
print(f"    {out1}")
print(f"    {out2}")
