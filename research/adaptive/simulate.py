"""Which sessions should get scarce QKD keys?  Discrete-time simulation of a QKD key store feeding a hospital link.

Supply    finite-key decoy BB84 (results/qkd/summary.json, block 1e7), delivered block by block, with random link outages
Demand    Poisson sessions with a day/night profile, three classes: emergency, long-retention, routine; one 256-bit key each
Fallback  every session always runs ML-KEM-768 + X25519; a QKD key is mixed in only if the policy grants one. No session is ever blocked.
Policies  greedy      any session takes a key while the store is non-empty (what the original demo implies)
          exclusive   only emergency and long-retention sessions may use QKD keys
          static      routine sessions may use keys only above 50% store fill (static90: above 90%)
          adaptive    routine sessions may use keys only above theta(t) = min(0.9 C, 256 * lambda_HE(t) * T_cover); lambda_HE is
                      estimated online (EWMA). This is trunk reservation sized to ride through an outage of length T_cover.
All policies see identical arrivals and outages (common random numbers).
"""
import os, sys
from concurrent.futures import ProcessPoolExecutor
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from common import CFG, load_json, save_csv, save_json

P = CFG["adaptive"]
POL = ["greedy", "exclusive", "static", "adaptive"]
fin = load_json("qkd/summary.json")["finite"][str(int(P["block"]))]
fL, fR, fT = (np.array([r[k] or 0 for r in fin]) for k in ("L", "rate", "block_seconds"))
FS = CFG["qkd"]["baseline"]["pulse_rate_hz"]


def supply(L):
    r = np.exp(np.interp(L, fL[fR > 0], np.log(fR[fR > 0]))) * FS
    T = np.exp(np.interp(L, fL[fR > 0], np.log(fT[fR > 0])))
    return r, T                        # secret bits/s while up, seconds per block


def run(cfgs, p=P, seed=CFG["seed"]):
    """cfgs: list of (distance_km, mean sessions/s). Returns dict of arrays [policy, cfg, rep]."""
    rng = np.random.default_rng(seed); nC, nR = len(cfgs), p["reps"]; dt = p["dt_s"]; kb = p["key_bits"]
    R, T = map(np.array, zip(*[supply(L) for L, _ in cfgs])); lam = np.array([c[1] for c in cfgs])[:, None]
    keys_block = np.floor(R * T / kb)[:, None]; T = T[:, None]; C = float(p["store_keys"]); sh = (nC, nR)
    store = np.full((4, *sh), C / 2); prog = np.zeros(sh); up = np.ones(sh, bool); sw = rng.exponential(p["mtbf_h"] * 3600, sh)
    est = lam * (p["share_emergency"] + p["share_long"]) * np.ones(sh); al = dt / (p["ewma_h"] * 3600)
    got = {c: np.zeros((4, *sh)) for c in "EHR"}; tot = {c: np.zeros(sh) for c in "EHR"}; sup = np.zeros(sh); spill = np.zeros((4, *sh))
    static = p["static_fraction"] * C; steps = int(p["days"] * 86400 / dt); downt = np.zeros(sh); outage_got, outage_tot = np.zeros((4, *sh)), np.zeros(sh)
    for i in range(steps):
        t = i * dt; flip = t >= sw
        if flip.any():
            up = up ^ flip; sw = np.where(flip, t + rng.exponential(np.where(up, p["mtbf_h"], p["mttr_h"]) * 3600), sw)
        prog += up * dt; nb = np.floor(prog / T); prog -= nb * T; add = nb * keys_block; sup += add; downt += ~up
        store += add; over = np.maximum(store - C, 0); spill += over; store -= over
        l = lam * dt * (1 + p["diurnal"] * np.sin(2 * np.pi * (t / 86400 - 0.3)))
        E, H, Rn = (rng.poisson(np.broadcast_to(l * s, sh)) for s in (p["share_emergency"], p["share_long"], 1 - p["share_emergency"] - p["share_long"]))
        est += al * ((E + H) / dt - est); tot["E"] += E; tot["H"] += H; tot["R"] += Rn
        theta = np.stack([np.zeros(sh), np.full(sh, np.inf), np.full(sh, static), np.minimum(0.9 * C, est * p["t_cover_h"] * 3600)])
        # within a step: greedy serves classes in proportion to arrivals; the others serve E, then H, then R above theta
        n = E + H + Rn; f = np.minimum(1, store[0] / np.maximum(n, 1))
        gE, gH, gR = np.empty((4, *sh)), np.empty((4, *sh)), np.empty((4, *sh)); gE[0], gH[0], gR[0] = E * f, H * f, Rn * f
        s = store[1:]; gE[1:] = np.minimum(E, s); gH[1:] = np.minimum(H, s - gE[1:]); gR[1:] = np.clip(s - gE[1:] - gH[1:] - theta[1:], 0, Rn)
        store -= gE + gH + gR; np.maximum(store, 0, out=store)
        for c, g in zip("EHR", (gE, gH, gR)): got[c] += g
        outage_got += (gE + gH) * ~up; outage_tot += (E + H) * ~up
    he = tot["E"] + tot["H"]
    return dict(cov_HE=(got["E"] + got["H"]) / he, cov_R=got["R"] / tot["R"], cov_all=sum(got.values()) / (he + tot["R"]),
                used_of_supply=sum(got.values()) / np.maximum(sup + C / 2, 1), cov_HE_outage=np.where(outage_tot > 0, outage_got / np.maximum(outage_tot, 1), np.nan),
                rho=np.broadcast_to(lam * kb / R[:, None], (4, *sh)), availability=np.broadcast_to(1 - downt / steps, (4, *sh)))


def ci(v): v = v[~np.isnan(v)]; return (float(v.mean()), float(2.045 * v.std(ddof=1) / np.sqrt(len(v)))) if len(v) > 1 else (float("nan"),) * 2


def table(cfgs, res, **extra):
    out = []
    for i, (L, lam) in enumerate(cfgs):
        for j, pol in enumerate(POL):
            r = dict(distance_km=L, sessions_per_s=lam, policy=pol, load=float(res["rho"][j, i, 0]), **extra)
            for k in ("cov_HE", "cov_R", "cov_all", "used_of_supply", "cov_HE_outage"): r[k], r[k + "_ci"] = ci(res[k][j, i])
            r["gain_HE_vs_greedy"], r["gain_HE_vs_greedy_ci"] = ci(res["cov_HE"][j, i] - res["cov_HE"][0, i]); out.append(r)
    return out


def job(a): return run(a[0], a[1])


if __name__ == "__main__":
    L0 = 100.0; R0 = supply(L0)[0]
    loads = [.1, .3, .5, .8, 1, 1.25, 1.5, 2, 3, 5, 8]
    a = [(L0, x * R0 / 256) for x in loads]
    grid = [(L, lam) for L in (25, 50, 75, 100, 110, 120, 130, 140, 150) for lam in (1, 5, 20, 100)]
    b = [(L0, x * R0 / 256) for x in (.8, 2)]
    sweep = [(n, v) for n, vals in dict(t_cover_h=(1, 2, 4, 8), mttr_h=(1, 2, 8), store_keys=(25_000, 100_000, 400_000), share_long=(.05, .18, .4)).items() for v in vals]
    d = [(L0, x * R0 / 256) for x in (.3, .8, 2)]; stores = (25_000, 100_000, 400_000, 1_600_000); f90 = {"static_fraction": 0.9}
    jobs = [(a, P), (a, {**P, **f90}), (grid, {**P, "reps": 10})] + [(b, {**P, n: v, "reps": 10}) for n, v in sweep] + [(d, {**P, "store_keys": C, **o}) for C in stores for o in ({}, f90)]
    with ProcessPoolExecutor(5) as ex: out = list(ex.map(job, jobs))      # every run has its own seeded generator, so the order does not matter
    load_rows = table(a, out[0])
    # does adaptation help, or only the size of the reserve? same arrivals and outages, fixed reserve of 90%
    load_rows += [dict(r, policy="static90") for r in table(a, out[1]) if r["policy"] == "static"]
    grid_rows = table(grid, out[2])
    sens = [r for (n, v), o in zip(sweep, out[3:]) for r in table(b, o, parameter=n, value=v) if r["policy"] in ("greedy", "adaptive", "exclusive")]
    # is there "no gain from adapting" only where the threshold hits its 90% cap? repeat with other store sizes, paired by repetition
    adapt = []; o = out[3 + len(sweep):]
    for C, x, y in zip(stores, o[0::2], o[1::2]):
        for i, (_, lam) in enumerate(d):
            need = lam * (P["share_emergency"] + P["share_long"]) * P["t_cover_h"] * 3600
            r = dict(store_keys=C, load=float(x["rho"][3, i, 0]), mean_threshold_fraction=min(.9, need / C))
            for k in ("cov_HE", "cov_R", "cov_HE_outage"):
                r["adaptive_" + k], r["static90_" + k] = ci(x[k][3, i])[0], ci(y[k][2, i])[0]; r["diff_" + k], r["diff_" + k + "_ci"] = ci(x[k][3, i] - y[k][2, i])
            adapt.append(r)
    save_csv("adaptive/adaptivity.csv", adapt)
    save_csv("adaptive/load_sweep.csv", load_rows); save_csv("adaptive/distance_grid.csv", grid_rows); save_csv("adaptive/sensitivity.csv", sens)
    save_json("adaptive/simulation.json", dict(kind="SIMULATED", parameters=P, supply_bps_at_100km=R0, load_sweep=load_rows, distance_grid=grid_rows, sensitivity=sens, adaptivity=adapt))
    for r in load_rows: print(f"load {r['load']:.2f} {r['policy']:<10} HE {r['cov_HE']:.3f}±{r['cov_HE_ci']:.3f} R {r['cov_R']:.3f} use {r['used_of_supply']:.3f} outageHE {r['cov_HE_outage']:.3f} gain {r['gain_HE_vs_greedy']:+.3f}±{r['gain_HE_vs_greedy_ci']:.3f}")
    for r in grid_rows:
        if r["policy"] in ("greedy", "adaptive"): print(f"L {r['distance_km']} lam {r['sessions_per_s']} load {r['load']:.2f} {r['policy']} HE {r['cov_HE']:.3f} all {r['cov_all']:.3f}")
    for r in adapt: print(f"store {r['store_keys']} load {r['load']:.1f} threshold {r['mean_threshold_fraction']:.2f} | adaptive - fixed 90%: HE {100 * r['diff_cov_HE']:+.2f}±{100 * r['diff_cov_HE_ci']:.2f}  R {100 * r['diff_cov_R']:+.2f}±{100 * r['diff_cov_R_ci']:.2f}  outage HE {100 * r['diff_cov_HE_outage']:+.2f}±{100 * r['diff_cov_HE_outage_ci']:.2f}")
    for r in sens: print(r["parameter"], r["value"], round(r["load"], 2), r["policy"], round(r["cov_HE"], 3), round(r["cov_R"], 3))
