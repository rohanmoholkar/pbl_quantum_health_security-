"""Decoy-state BB84 key-rate model (asymptotic and finite-key).

Replaces the 'GLLP-inspired' approximation in simulations/qkd_model.py, which kept the
QBER constant with distance and applied no multi-photon (photon-number-splitting) penalty.

Asymptotic model: Ma, Qi, Zhao, Lo, PRA 72, 012326 (2005)  [channel model, vacuum+weak and
                  two-weak-decoy bounds, GLLP rate R >= q{Q1[1-H2(e1)] - Q_mu f H2(E_mu)}]
No-decoy GLLP   : Gottesman, Lo, Luetkenhaus, Preskill, QIC 4, 325 (2004), worst-case tagging
Finite-key      : Lim, Curty, Walenta, Xu, Zbinden, PRA 89, 022307 (2014), three intensities

These are *model* rates: security statements hold only under the assumptions of the cited
proofs (phase-randomised source, characterised intensities, trusted devices, no side channels).
"""
from __future__ import annotations
import math
from dataclasses import dataclass, replace
import numpy as np
from scipy.optimize import minimize, minimize_scalar


def h2(x):
    x = np.clip(x, 1e-15, 1 - 1e-15)
    return float(-x * np.log2(x) - (1 - x) * np.log2(1 - x))


@dataclass(frozen=True)
class Link:
    alpha: float           # fibre loss, dB/km
    eta_bob: float         # receiver transmittance x detector efficiency
    Y0: float              # background yield per pulse (all detectors)
    e_det: float           # misalignment error (NOT the QBER)
    e0: float = 0.5        # error rate of background counts
    f_ec: float = 1.16     # error-correction inefficiency
    q: float = 0.5         # BB84 sifting factor
    dead_time_s: float = 0.0
    n_det: int = 2

    def eta(self, L):
        return 10 ** (-self.alpha * L / 10) * self.eta_bob

    def gain(self, L, k):
        return self.Y0 + 1 - math.exp(-self.eta(L) * k)

    def qber(self, L, k):
        s = 1 - math.exp(-self.eta(L) * k)
        return (self.e0 * self.Y0 + self.e_det * s) / (self.Y0 + s)

    def live_fraction(self, L, k, pulse_rate):
        """Non-paralysable dead-time correction on the total click rate."""
        return 1 / (1 + pulse_rate * self.gain(L, k) * self.dead_time_s / self.n_det)


def link_from_baseline(b, **over):
    b = {**b, **over}
    return Link(alpha=b["alpha_db_per_km"], eta_bob=b["eta_det"] * 10 ** (-b["loss_bob_db"] / 10),
                Y0=1 - (1 - b["p_dark_per_gate"]) ** b["n_detectors"], e_det=b["e_det"], e0=b["e0"],
                f_ec=b["f_ec"], dead_time_s=b.get("dead_time_s", 0.0), n_det=b["n_detectors"])


# ---------------------------------------------------------------- asymptotic
def rate_infinite_decoy(k: Link, L, mu):
    eta = k.eta(L)
    Y1 = k.Y0 + eta - k.Y0 * eta
    e1 = (k.e0 * k.Y0 + k.e_det * eta) / Y1
    return _gllp(k, L, mu, Y1, e1)


def decoy_bounds(k: Link, L, mu, nu1, nu2=0.0):
    """Lower bound on Y1 and upper bound on e1 from two weak decoys (nu2=0: vacuum+weak)."""
    Qm, Q1, Q2 = k.gain(L, mu), k.gain(L, nu1), (k.gain(L, nu2) if nu2 > 0 else k.Y0)
    E1, E2 = k.qber(L, nu1), (k.qber(L, nu2) if nu2 > 0 else k.e0)
    Y0L = max((nu1 * Q2 * math.exp(nu2) - nu2 * Q1 * math.exp(nu1)) / (nu1 - nu2), 0.0)
    Y1L = mu / (mu * nu1 - mu * nu2 - nu1**2 + nu2**2) * (
        Q1 * math.exp(nu1) - Q2 * math.exp(nu2)
        - (nu1**2 - nu2**2) / mu**2 * (Qm * math.exp(mu) - Y0L))
    if Y1L <= 0:
        return 0.0, 0.5
    e1U = (E1 * Q1 * math.exp(nu1) - E2 * Q2 * math.exp(nu2)) / ((nu1 - nu2) * Y1L)
    return Y1L, min(max(e1U, 0.0), 0.5)


def rate_decoy(k: Link, L, mu, nu1, nu2=0.0):
    return _gllp(k, L, mu, *decoy_bounds(k, L, mu, nu1, nu2))


def _gllp(k, L, mu, Y1, e1):
    if Y1 <= 0 or e1 >= 0.5:
        return 0.0
    r = k.q * (Y1 * mu * math.exp(-mu) * (1 - h2(e1)) - k.gain(L, mu) * k.f_ec * h2(k.qber(L, mu)))
    return max(r, 0.0)


def rate_no_decoy(k: Link, L, mu):
    """GLLP without decoys: every multi-photon pulse is assumed tagged AND detected."""
    Q, E = k.gain(L, mu), k.qber(L, mu)
    single = 1 - (1 - math.exp(-mu) * (1 + mu)) / Q     # untagged fraction
    if single <= 0 or E / single >= 0.5:
        return 0.0
    return max(k.q * Q * (single * (1 - h2(E / single)) - k.f_ec * h2(E)), 0.0)


def best_mu(fn, lo=1e-4, hi=1.0):
    r = minimize_scalar(lambda m: -fn(m), bounds=(lo, hi), method="bounded", options={"xatol": 1e-5})
    return float(r.x), float(-r.fun)


def rate_no_decoy_opt(k: Link, L):
    # optimum is near mu ~ eta, so scan logarithmically before refining
    g = np.logspace(-6, 0, 200)
    v = [rate_no_decoy(k, L, m) for m in g]
    i = int(np.argmax(v))
    return (float(g[i]), float(v[i]))


def cutoff(fn, lo=0.0, hi=400.0, tol=0.01):
    """Largest distance with a strictly positive rate (rate assumed monotone)."""
    if fn(lo) <= 0:
        return 0.0
    while hi - lo > tol:
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if fn(mid) > 0 else (lo, mid)
    return lo


# ---------------------------------------------------------------- finite key
def finite_rate(k: Link, L, nX, eps_sec, eps_cor, params, mu3=2e-4, details=False):
    """Secret bits per emitted pulse for a sifted X-basis block of nX bits (Lim et al. 2014)."""
    mu1, mu2, p1, p2, pX = params
    p3 = 1 - p1 - p2
    if not (mu1 > mu2 + mu3 and mu2 > mu3 and min(p1, p2, p3) > 1e-4 and 0.05 < pX < 0.999 and mu1 < 1):
        return 0.0
    mus, ps = np.array([mu1, mu2, mu3]), np.array([p1, p2, p3])
    G = np.array([k.gain(L, m) for m in mus]); E = np.array([k.qber(L, m) for m in mus])
    Gbar = float(ps @ G)
    N = nX / (pX**2 * Gbar)                              # pulses needed to fill the block
    nXk = N * pX**2 * ps * G
    nZk = N * (1 - pX) ** 2 * ps * G
    mZk = nZk * E
    nZ, mZ = nZk.sum(), mZk.sum()
    lg = math.log(21 / eps_sec)
    w = np.exp(mus) / ps
    up = lambda v, tot: w * (v + math.sqrt(tot / 2 * lg))
    dn = lambda v, tot: w * np.maximum(v - math.sqrt(tot / 2 * lg), 0)
    tau = lambda n: float((ps * np.exp(-mus) * mus**n).sum() / math.factorial(n))
    t0, t1 = tau(0), tau(1)

    def singles(v, tot):
        U, D = up(v, tot), dn(v, tot)
        s0 = max(t0 * (mu2 * D[2] - mu3 * U[1]) / (mu2 - mu3), 0.0)
        s1 = t1 * mu1 * (D[1] - U[2] - (mu2**2 - mu3**2) / mu1**2 * (U[0] - s0 / t0)) / (
            mu1 * (mu2 - mu3) - mu2**2 + mu3**2)
        return s0, s1
    sX0, sX1 = singles(nXk, nX)
    _, sZ1 = singles(nZk, nZ)
    if sX1 <= 0 or sZ1 <= 0:
        return 0.0
    vZ1 = t1 * (up(mZk, mZ)[1] - dn(mZk, mZ)[2]) / (mu2 - mu3)
    b = min(max(vZ1 / sZ1, 1e-12), 0.5)
    if b >= 0.5:
        return 0.0
    c, d = sZ1, sX1
    gam = math.sqrt((c + d) * (1 - b) * b / (c * d * math.log(2)) *
                    math.log2((c + d) / (c * d * (1 - b) * b) * 21**2 / eps_sec**2))
    phi = b + gam
    if phi >= 0.5:
        return 0.0
    eX = float((nXk * E).sum() / nX)
    ell = sX0 + sX1 * (1 - h2(phi)) - nX * k.f_ec * h2(eX) - 6 * math.log2(21 / eps_sec) - math.log2(2 / eps_cor)
    r = max(ell / N, 0.0)
    return (r, dict(pulses=N, phase_error=phi, qber=eX, key_bits=max(ell, 0))) if details else r


def optimise_finite(k: Link, L, nX, eps_sec, eps_cor, x0=None):
    starts = [x0] if x0 is not None else []
    starts += [(0.5, 0.1, 0.6, 0.25, 0.8), (0.45, 0.15, 0.3, 0.45, 0.6), (0.4, 0.2, 0.15, 0.6, 0.5)]
    best = (0.0, starts[0])
    for s in starts:
        r = minimize(lambda p: -finite_rate(k, L, nX, eps_sec, eps_cor, p) * 1e6, s, method="Nelder-Mead",
                     options={"xatol": 1e-4, "fatol": 1e-9, "maxiter": 1500})
        if -r.fun / 1e6 > best[0]:
            best = (-r.fun / 1e6, tuple(map(float, r.x)))
    return best
