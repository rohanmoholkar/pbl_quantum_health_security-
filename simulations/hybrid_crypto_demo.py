# NOTE (2026-12 audit): this is an ORIGINAL script, kept for history. It only illustrates the flow and performs no real
# ML-KEM, ML-DSA or AES. The working protocol is research/adaptive/protocol.py.
# Its figures now go to ieee_paper_latex/figures/legacy/ and are not used in the paper.
# See docs/RESEARCH_AUDIT.md.
"""
hybrid_crypto_demo.py — Hybrid QKD + ML-KEM Cryptography Demo
===============================================================
Demonstrates hybrid session key establishment and QKD failure fallback.

Architecture (Point 20):
  QKD (BB84) + ML-KEM-768 (FIPS 203)
  → Hybrid session key derivation
  → AES-256-GCM encrypted EHR transport

  ML-DSA-44 (FIPS 204)
  → Identity authentication
  → Consent signing
  → Transaction signing

Fallback logic (Point 21):
  QKD available?
    YES → hybrid QKD + ML-KEM → derive AES session key
    NO  → ML-KEM-only fallback
         → raise security event / log
         → continue service

Output: ieee_paper_latex/figures/legacy/hybrid_crypto_flow.png
"""

import os
import hashlib
import time
import secrets
from datetime import datetime

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches

FIG_DIR = os.path.join(os.path.dirname(__file__), '..', 'ieee_paper_latex', 'figures', 'legacy')
os.makedirs(FIG_DIR, exist_ok=True)


def simulate_qkd_key(distance_km: float = 50.0) -> dict:
    """Simulate QKD key generation (BB84 over fiber)."""
    # Simulate: QKD is available if distance < ~120km
    available = distance_km < 120
    if available:
        qkd_key = secrets.token_hex(32)  # 256-bit key
        latency_ms = 0.5 + (distance_km * 0.01)  # Simulated latency
        return {
            'available': True,
            'key': qkd_key,
            'protocol': 'BB84',
            'security': 'Information-theoretic (under protocol assumptions)',
            'distance_km': distance_km,
            'latency_ms': round(latency_ms, 2),
        }
    else:
        return {
            'available': False,
            'reason': f'Fiber distance {distance_km}km exceeds QKD range',
        }


def simulate_mlkem_key() -> dict:
    """Simulate ML-KEM-768 key encapsulation."""
    shared_secret = secrets.token_hex(32)  # 256-bit shared secret
    return {
        'algorithm': 'ML-KEM-768 (FIPS 203)',
        'shared_secret': shared_secret,
        'pk_size_bytes': 1184,
        'ct_size_bytes': 1088,
        'security_level': '192-bit post-quantum',
        'latency_us': 18,  # Encapsulation time
    }


def derive_hybrid_session_key(qkd_key: str, mlkem_secret: str) -> str:
    """
    Derive a hybrid session key by combining QKD and ML-KEM outputs.
    Uses SHA-256(QKD_key || ML-KEM_secret) for simplicity.
    Production: use HKDF with domain separation.
    """
    combined = (qkd_key + mlkem_secret).encode()
    return hashlib.sha256(combined).hexdigest()


def simulate_aes_encryption(session_key: str, plaintext: str) -> dict:
    """Simulate AES-256-GCM encryption of EHR data."""
    iv = secrets.token_hex(12)  # 96-bit IV
    ciphertext_hash = hashlib.sha256(
        (session_key + iv + plaintext).encode()
    ).hexdigest()
    return {
        'algorithm': 'AES-256-GCM',
        'iv': iv,
        'ciphertext_hash': ciphertext_hash,
        'tag': secrets.token_hex(16),  # 128-bit auth tag
    }


def run_hybrid_demo(distance_km: float, scenario_name: str):
    """Run a single hybrid crypto scenario."""
    print(f"\n{'─' * 60}")
    print(f"  Scenario: {scenario_name}")
    print(f"  Hospital distance: {distance_km} km")
    print(f"{'─' * 60}")

    # Step 1: Attempt QKD
    print("\n  [1] QKD Key Exchange (BB84)...")
    qkd_result = simulate_qkd_key(distance_km)

    if qkd_result['available']:
        print(f"      ✓ QKD available at {distance_km}km")
        print(f"        Protocol: {qkd_result['protocol']}")
        print(f"        Security: {qkd_result['security']}")
        print(f"        Latency:  {qkd_result['latency_ms']}ms")
    else:
        print(f"      ✗ QKD UNAVAILABLE: {qkd_result['reason']}")
        print(f"        → Falling back to ML-KEM-only mode")
        print(f"        → SECURITY EVENT LOGGED")

    # Step 2: ML-KEM key encapsulation (always runs)
    print("\n  [2] ML-KEM Key Encapsulation...")
    mlkem_result = simulate_mlkem_key()
    print(f"      ✓ {mlkem_result['algorithm']}")
    print(f"        Security: {mlkem_result['security_level']}")
    print(f"        PK size: {mlkem_result['pk_size_bytes']} bytes")
    print(f"        CT size: {mlkem_result['ct_size_bytes']} bytes")
    print(f"        Latency: {mlkem_result['latency_us']}µs")

    # Step 3: Derive session key
    print("\n  [3] Session Key Derivation...")
    if qkd_result['available']:
        session_key = derive_hybrid_session_key(
            qkd_result['key'], mlkem_result['shared_secret']
        )
        mode = "HYBRID (QKD + ML-KEM)"
        print(f"      ✓ Mode: {mode}")
        print(f"        Method: SHA-256(QKD_key || ML-KEM_secret)")
        print(f"        Security: Information-theoretic + post-quantum")
    else:
        session_key = mlkem_result['shared_secret']
        mode = "ML-KEM-ONLY (FALLBACK)"
        print(f"      ⚠ Mode: {mode}")
        print(f"        Security: Post-quantum only (no QKD layer)")
        print(f"        Action: Security event raised, service continues")

    # Step 4: Encrypt EHR
    print("\n  [4] EHR Encryption...")
    ehr_plaintext = '{"patient":"ABHA-91-1234","diagnosis":"Stable Angina"}'
    enc_result = simulate_aes_encryption(session_key, ehr_plaintext)
    print(f"      ✓ {enc_result['algorithm']}")
    print(f"        IV:  {enc_result['iv']}")
    print(f"        Tag: {enc_result['tag']}")

    # Step 5: Authentication (ML-DSA)
    print("\n  [5] Identity Authentication (ML-DSA-44, FIPS 204)...")
    print(f"      ✓ Doctor identity verified via ML-DSA-44 signature")
    print(f"      ✓ Consent signed with ML-DSA-44")
    print(f"      ✓ Transaction signed for blockchain audit")

    print(f"\n  ═══ Result: {mode} ═══")
    return mode


def generate_architecture_diagram():
    """Generate the hybrid crypto architecture flow diagram."""
    fig, ax = plt.subplots(figsize=(14, 10))
    ax.set_xlim(0, 14)
    ax.set_ylim(0, 10)
    ax.axis('off')

    # Title
    ax.text(7, 9.5, 'Hybrid QKD + ML-KEM Cryptographic Architecture',
            ha='center', va='center', fontsize=16, fontweight='bold')
    ax.text(7, 9.1, '(Session Key Establishment with QKD Failure Fallback)',
            ha='center', va='center', fontsize=11, color='#64748b')

    def draw_box(x, y, w, h, label, color, sublabel=None):
        rect = mpatches.FancyBboxPatch((x, y), w, h,
                                        boxstyle="round,pad=0.1",
                                        facecolor=color, edgecolor='#334155',
                                        linewidth=1.5, alpha=0.9)
        ax.add_patch(rect)
        ax.text(x + w/2, y + h/2 + (0.1 if sublabel else 0), label,
                ha='center', va='center', fontsize=9, fontweight='bold', color='white')
        if sublabel:
            ax.text(x + w/2, y + h/2 - 0.15, sublabel,
                    ha='center', va='center', fontsize=7, color='#cbd5e1')

    def draw_arrow(x1, y1, x2, y2, label=None):
        ax.annotate('', xy=(x2, y2), xytext=(x1, y1),
                    arrowprops=dict(arrowstyle='->', color='#94a3b8', lw=1.5))
        if label:
            mx, my = (x1 + x2) / 2, (y1 + y2) / 2
            ax.text(mx, my + 0.15, label, ha='center', va='center',
                    fontsize=7, color='#94a3b8', style='italic')

    # Layer 1: QKD
    draw_box(0.5, 7.5, 3, 0.8, 'QKD (BB84)', '#0891b2', 'Information-theoretic key')
    draw_box(0.5, 6.3, 3, 0.8, 'QKD Available?', '#475569')

    # Decision branches
    draw_box(4.5, 7.5, 3, 0.8, 'ML-KEM-768', '#7c3aed', 'FIPS 203 — KEM')
    draw_box(4.5, 6.3, 3, 0.8, 'ML-DSA-44', '#7c3aed', 'FIPS 204 — Signatures')

    # Hybrid derivation
    draw_box(1, 4.8, 6.5, 0.8, 'Hybrid Session Key = SHA-256(QKD || ML-KEM)', '#0d9488')

    # Fallback
    draw_box(9, 7.5, 4.5, 0.8, 'QKD Unavailable?', '#dc2626')
    draw_box(9, 6.3, 4.5, 0.8, 'ML-KEM-Only Fallback', '#f97316', '+ Security Event Logged')

    # AES
    draw_box(2, 3.3, 5, 0.8, 'AES-256-GCM Encryption', '#059669', 'Encrypted EHR payload')

    # Storage
    draw_box(0.5, 1.8, 3.5, 0.8, 'Off-chain Storage', '#1e40af', 'Encrypted EHR + wrapped key')
    draw_box(5, 1.8, 3.5, 0.8, 'Blockchain', '#b45309', 'Hash + consent + audit')
    draw_box(9.5, 1.8, 4, 0.8, 'AI IDS Monitor', '#dc2626', 'RF + MLP + SHAP alerts')

    # Arrows
    draw_arrow(2, 7.5, 2, 6.3 + 0.8)
    draw_arrow(6, 7.5, 6, 6.3 + 0.8)
    draw_arrow(3.5, 7.9, 4.5, 7.9)
    draw_arrow(2, 6.3, 4.25, 5.2, 'YES')
    draw_arrow(3.5, 6.7, 9, 7.9)
    draw_arrow(4.25, 4.8, 4.25, 3.3 + 0.8)
    draw_arrow(11.25, 6.3, 4.25 + 3.25, 5.2)
    draw_arrow(2.25, 3.3, 2.25, 1.8 + 0.8, 'store')
    draw_arrow(5.5, 3.3, 6.75, 1.8 + 0.8, 'hash')
    draw_arrow(8.5, 2.2, 9.5, 2.2, 'monitor')

    # Legend
    legend_y = 0.5
    for color, label in [('#0891b2', 'QKD Layer'), ('#7c3aed', 'PQC Layer'),
                          ('#059669', 'Symmetric Encryption'), ('#b45309', 'Blockchain Audit'),
                          ('#dc2626', 'Security Monitoring')]:
        rect = mpatches.FancyBboxPatch((0.5, legend_y), 0.3, 0.25,
                                        boxstyle="round,pad=0.05",
                                        facecolor=color, alpha=0.8)
        ax.add_patch(rect)
        ax.text(1.0, legend_y + 0.12, label, va='center', fontsize=8, color='#64748b')
        legend_y -= 0.35

    fig.tight_layout()
    out_path = os.path.join(FIG_DIR, 'hybrid_crypto_flow.png')
    fig.savefig(out_path, dpi=300, bbox_inches='tight', facecolor='#0f172a')
    plt.close()
    return out_path


# ── Main ──────────────────────────────────────────────────────
if __name__ == "__main__":
    print("=" * 60)
    print("  Hybrid QKD + ML-KEM Cryptography Demo")
    print("  (Session Key Establishment & QKD Fallback)")
    print("=" * 60)

    # Scenario 1: QKD available (intra-city, 50km)
    run_hybrid_demo(50, "Intra-city hospital link (QKD available)")

    # Scenario 2: QKD available (metro edge, 100km)
    run_hybrid_demo(100, "Metro edge hospital (QKD near limit)")

    # Scenario 3: QKD unavailable (rural, 200km)
    run_hybrid_demo(200, "Rural hospital (QKD unavailable — ML-KEM fallback)")

    # Generate architecture diagram
    print(f"\n{'=' * 60}")
    print("  Generating hybrid crypto architecture diagram...")
    out = generate_architecture_diagram()
    print(f"  ✓ Saved: {out}")

    print(f"\n{'=' * 60}")
    print("  DEMO COMPLETE")
    print(f"{'=' * 60}")
    print("\n  Key principle: QKD and ML-KEM are used TOGETHER")
    print("  (hybrid), not as alternatives. If QKD is unavailable,")
    print("  the system gracefully falls back to ML-KEM-only while")
    print("  logging a security event.")
