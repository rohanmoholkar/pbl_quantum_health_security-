"""All QKD experiments -> results/qkd/*.  Model rates, not measurements."""
import os, sys
from concurrent.futures import ProcessPoolExecutor
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import CFG, save_csv, save_json
from decoy_bb84 import *

Q, B = CFG["qkd"], CFG["qkd"]["baseline"]
F, FS = Q["finite"], B["pulse_rate_hz"]
base = link_from_baseline(B)
eff = replace(base, q=1.0)                       # efficient (biased-basis) sifting, upper reference for finite key


def legacy(L):
    """simulations/qkd_model.py, unchanged: constant 3% QBER, no multi-photon penalty."""
    g = 0.5 * 10 ** (-0.2 * L / 10) * 0.10 + 1e-6
    return max(FS * g * (1 - h2(0.03) - 1.16 * h2(0.03)), 0)


asym = lambda k, L: rate_decoy(k, L, B["mu"], B["nu1"], B["nu2"])
inf_opt = lambda k, L: best_mu(lambda m: rate_infinite_decoy(k, L, m))[1]


def finite_curve(args):
    link, n, dist = args
    x0, out = None, []
    for L in dist:
        r, x0n = optimise_finite(link, L, n, F["eps_sec"], F["eps_cor"], x0)
        d = finite_rate(link, L, n, F["eps_sec"], F["eps_cor"], x0n, details=True) if r > 0 else None
        out.append(dict(L=float(L), rate=r, block_seconds=(d[1]["pulses"] / FS if d else None),
                        phase_error=(d[1]["phase_error"] if d else None)))
        x0 = x0n if r > 0 else None
        if r == 0: break
    return n, out


def main():
    g = Q["gys"]
    k = Link(g["alpha_db_per_km"], g["eta_bob"], g["Y0"], g["e_det"], f_ec=g["f_ec"], q=g["q"])
    validation = [
        dict(case="GYS, infinite decoys, mu=0.48", published_km=142.05, ours_km=cutoff(lambda L: rate_infinite_decoy(k, L, .48))),
        dict(case="GYS, vacuum+weak, mu=0.48, nu=0.05", published_km=140.55, ours_km=cutoff(lambda L: rate_decoy(k, L, .48, .05))),
    ]
    dist = np.union1d(np.arange(0, 201, 2.0), np.arange(0, 201, 5.0))      # includes every distance tabulated in the paper
    fd = np.arange(0, 201, 5.0)
    with ProcessPoolExecutor(5) as ex:
        fin = dict(ex.map(finite_curve, [(base, n, fd) for n in F["block_sizes"]]))
    curve = [dict(L=float(L), transmittance=10 ** (-B["alpha_db_per_km"] * L / 10), qber_signal=base.qber(L, B["mu"]),
                  legacy_bps=legacy(L), no_decoy_mu05_bps=rate_no_decoy(base, L, .5) * FS,
                  no_decoy_opt_bps=rate_no_decoy_opt(base, L)[1] * FS, decoy_asym_bps=asym(base, L) * FS,
                  infinite_decoy_efficient_bps=inf_opt(eff, L) * FS,
                  plob_bps=-np.log2(1 - min(10 ** (-B["alpha_db_per_km"] * L / 10), 1 - 1e-12)) * FS) for L in dist]
    sweeps = {}
    for p, vals in Q["sweeps"].items():
        sweeps[p] = {str(v): dict(cutoff_km=cutoff(lambda L: asym(link_from_baseline(B, **{p: v}), L)),
                                  L=dist.tolist(), bps=[asym(link_from_baseline(B, **{p: v}), L) * FS for L in dist]) for v in vals}
    dead = {str(t): {str(L): asym(base, L) * FS * link_from_baseline(B, dead_time_s=t).live_fraction(L, B["mu"], FS)
                     for L in (10, 25, 50, 100)} for t in (0.0, 1e-8, 1e-7, 1e-6, 1e-5)}
    # propagate engineering uncertainty (independent, ranges are assumptions stated in the paper)
    rng = np.random.default_rng(CFG["seed"])
    draws = [link_from_baseline(B, alpha_db_per_km=rng.uniform(.18, .25), eta_det=rng.uniform(.10, .25),
                                p_dark_per_gate=10 ** rng.uniform(-7, -5), e_det=rng.uniform(.005, .03)) for _ in range(1000)]
    mcL = np.arange(0, 201, 10.0)
    mc = np.array([[asym(d, L) * FS for L in mcL] for d in draws])
    cut = np.array([cutoff(lambda L, d=d: asym(d, L), tol=.1) for d in draws])
    unc = dict(L=mcL.tolist(), p5=np.percentile(mc, 5, 0).tolist(), p50=np.median(mc, 0).tolist(), p95=np.percentile(mc, 95, 0).tolist(),
               cutoff_km=dict(p5=float(np.percentile(cut, 5)), p50=float(np.median(cut)), p95=float(np.percentile(cut, 95))))
    cut_all = dict(no_decoy_mu05=cutoff(lambda L: rate_no_decoy(base, L, .5)), no_decoy_optimal_mu=cutoff(lambda L: rate_no_decoy_opt(base, L)[1]),
                   vacuum_weak_asymptotic=cutoff(lambda L: asym(base, L)), infinite_decoy=cutoff(lambda L: rate_infinite_decoy(base, L, .5)))
    save_csv("qkd/curves.csv", curve)
    save_json("qkd/summary.json", dict(kind="SIMULATED (analytical model)", validation=validation, curve=curve,
              finite={str(int(n)): v for n, v in fin.items()}, sweeps=sweeps, dead_time_bps=dead, uncertainty=unc, cutoffs_km=cut_all, legacy_at_120km_bps=legacy(120), legacy_at_150km_bps=legacy(150)))
    for v in validation: print(v)
    print(cut_all, unc["cutoff_km"]); print({p: {v: round(d["cutoff_km"], 1) for v, d in s.items()} for p, s in sweeps.items()})
    for n, c in fin.items(): print(int(n), [(r["L"], round(r["rate"] * FS), r["block_seconds"] and round(r["block_seconds"], 2)) for r in c if r["L"] % 25 == 0], "last", c[-1]["L"])
    print("asym", [(L, round(asym(base, L) * FS)) for L in (10, 25, 50, 75, 100, 125, 150)]); print(dead)


if __name__ == "__main__":
    main()
