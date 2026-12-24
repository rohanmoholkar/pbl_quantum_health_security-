"""Constrained evasion of flow-based detectors: action model, adaptive search, white-box PGD (used by adversarial*.py).

The attacker controls only its own (forward) side and can act in three ways that keep a flow valid:
  pad    p extra payload bytes on every forward packet (total stays within a 1460-byte MSS)
  slow   stretch the flow in time by a factor s >= 1 (it cannot speed the victim up)
  dummy  k extra forward packets of average size
All dependent CICFlowMeter statistics are recomputed from the action, as ratios to the original values,
so the identity action reproduces the record exactly and rates, means and totals stay consistent.
Limits: feature-level emulation, not replayed packets; large slow-down makes volumetric DoS weaker.
Attack: score-based black-box random search (Q queries per flow, lowest score kept).
"""
from pipeline import *

df, feats, trm, tem = load("impr_time")
lab = df.label.astype(str).to_numpy(); C = {c: i for i, c in enumerate(feats)}
LEVELS = {k: tuple(v) for k, v in CFG["ids"]["evasion_levels"].items()}   # max pad bytes, max slow-down factor, max dummy packets
Q = CFG["ids"]["evasion_queries"]


def act(X, p, s, k):
    """Apply per-row actions; returns float32 features."""
    X = X.astype(np.float64); Z = X.copy(); g = lambda c: X[:, C[c]]
    nf, nb, tf, tb = g("Total Fwd Packet"), g("Total Bwd packets"), g("Total Length of Fwd Packet"), g("Total Length of Bwd Packet")
    p = np.clip(np.minimum(p, 1460 - g("Fwd Packet Length Max")), 0, None); nz = np.maximum(nf, 1)
    mf, vf = tf / nz, g("Fwd Packet Length Std") ** 2; mb, vb = tb / np.maximum(nb, 1), g("Bwd Packet Length Std") ** 2
    nf2, tf2 = nf + k, tf + p * nf + k * (mf + p); D2 = g("Flow Duration") * s
    vf2 = vf * np.maximum(nf - 1, 0) / np.maximum(nf2 - 1, 1); n, n2 = nf + nb, nf2 + nb
    pool = lambda a, ma, va, b, mb_, vb_: (np.maximum(a - 1, 0) * va + np.maximum(b - 1, 0) * vb_ + a * b / np.maximum(a + b, 1) * (ma - mb_) ** 2) / np.maximum(a + b - 1, 1)
    v1, v2 = pool(nf, mf, vf, nb, mb, vb), pool(nf2, mf + p, vf2, nb, mb, vb)
    ratio = lambda a, b: np.where(np.abs(b) > 1e-12, a / np.where(np.abs(b) > 1e-12, b, 1), 1.0)

    def st(c, v): Z[:, C[c]] = v
    def mul(c, r): Z[:, C[c]] = X[:, C[c]] * r
    st("Total Fwd Packet", nf2); st("Total Length of Fwd Packet", tf2); st("Flow Duration", D2)
    for c in ("Fwd Packet Length Max", "Fwd Packet Length Min"): st(c, g(c) + p)
    st("Fwd Packet Length Mean", g("Fwd Packet Length Mean") + p); st("Fwd Segment Size Avg", g("Fwd Segment Size Avg") + p)
    mul("Fwd Packet Length Std", np.sqrt(ratio(vf2, vf)))
    rn, rnf = ratio(np.maximum(n - 1, 1), np.maximum(n2 - 1, 1)), ratio(np.maximum(nf - 1, 1), np.maximum(nf2 - 1, 1))
    for c in ("Flow IAT Mean", "Flow IAT Std"): mul(c, s * rn)
    for c in ("Fwd IAT Mean", "Fwd IAT Std"): mul(c, s * rnf)
    for c in ("Flow IAT Max", "Flow IAT Min", "Fwd IAT Total", "Fwd IAT Max", "Fwd IAT Min", "Bwd IAT Total", "Bwd IAT Mean", "Bwd IAT Std",
              "Bwd IAT Max", "Bwd IAT Min", "Active Mean", "Active Std", "Active Max", "Active Min", "Idle Mean", "Idle Std", "Idle Max",
              "Idle Min", "Total TCP Flow Time"): mul(c, s)
    mul("Flow Bytes/s", ratio(tf2 + tb, tf + tb) / s); mul("Flow Packets/s", ratio(n2, n) / s)
    mul("Fwd Packets/s", ratio(nf2, nf) / s); mul("Bwd Packets/s", 1 / s)
    z0 = (tf + tb) == 0
    st("Flow Bytes/s", np.where(z0 & (D2 > 0), (tf2 + tb) / np.maximum(D2, 1) * 1e6, Z[:, C["Flow Bytes/s"]]))
    st("Packet Length Max", np.maximum(g("Packet Length Max"), Z[:, C["Fwd Packet Length Max"]]))
    st("Packet Length Min", np.where(nb > 0, np.minimum(Z[:, C["Fwd Packet Length Min"]], g("Bwd Packet Length Min")), g("Packet Length Min") + p))
    st("Packet Length Mean", g("Packet Length Mean") + (tf2 + tb) / np.maximum(n2, 1) - (tf + tb) / np.maximum(n, 1))
    st("Average Packet Size", g("Average Packet Size") + (tf2 + tb) / np.maximum(n2, 1) - (tf + tb) / np.maximum(n, 1))
    var = np.where(v1 > 1e-9, g("Packet Length Variance") * ratio(v2, v1), v2)
    st("Packet Length Variance", var); st("Packet Length Std", np.where(v1 > 1e-9, g("Packet Length Std") * np.sqrt(ratio(v2, v1)), np.sqrt(v2)))
    mul("Down/Up Ratio", ratio(nf, nf2)); mul("Fwd Header Length", ratio(nf2, nz)); mul("Subflow Fwd Packets", ratio(nf2, nz))
    st("Subflow Fwd Bytes", np.where(tf > 0, g("Subflow Fwd Bytes") * ratio(tf2, tf), g("Subflow Fwd Bytes")))
    st("Fwd Act Data Pkts", np.where(p > 0, np.maximum(nf2 - 1, 0), g("Fwd Act Data Pkts") + np.where(mf > 0, k, 0)))
    st("ACK Flag Count", g("ACK Flag Count") + np.where(g("ACK Flag Count") > 0, k, 0))
    return Z.astype(np.float32)


def draw(rng, n, lvl):
    P, S, K = LEVELS[lvl]
    return rng.integers(0, P + 1, n).astype(float), np.exp(rng.uniform(0, np.log(S), n)), rng.integers(0, K + 1, n).astype(float)


def prob(name, m, X): return m.predict_proba(X if name != "RandomForest" else np.nan_to_num(X, nan=0., posinf=0., neginf=0.))[:, 1]


def attack(name, m, X, lvl, rng, q):
    best = prob(name, m, X); out = X.copy()
    for _ in range(q):
        Z = act(X, *draw(rng, len(X), lvl)); s = prob(name, m, Z); b = s < best
        best[b], out[b] = s[b], Z[b]
    return best, out


def pgd_mlp(pipe, X, eps, mask, steps=20):
    """White-box L-inf PGD in the MLP's standardised input space on attacker-controllable features only."""
    net = pipe[-1]; X0 = pipe[:-1].transform(X); Z = X0.copy()
    for _ in range(steps):
        a, zs = Z, []
        for W, b in zip(net.coefs_[:-1], net.intercepts_[:-1]): a = a @ W + b; zs.append(a > 0); a = a * zs[-1]
        g = np.repeat(net.coefs_[-1].T, len(Z), 0)
        for W, z in zip(net.coefs_[:-1][::-1], zs[::-1]): g = (g * z) @ W.T
        Z = np.clip(Z - 2.5 * eps / steps * np.sign(g) * mask, X0 - eps, X0 + eps)
    return net.predict_proba(Z)[:, 1]


itr, ite = np.flatnonzero(trm), np.flatnonzero(tem)
