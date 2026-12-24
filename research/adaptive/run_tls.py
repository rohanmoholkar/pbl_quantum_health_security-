"""Build and run tls_bench.c; add an explicit network model to the measured CPU time and bytes."""
import math, os, subprocess, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from common import ROOT, save_json
here = f"{ROOT}/research/adaptive"
prefix = os.environ.get("OPENSSL_PREFIX") or subprocess.run(["brew", "--prefix", "openssl"], capture_output=True, text=True).stdout.strip()
exe = f"{ROOT}/results/.tls_bench"
subprocess.run(["cc", "-O2", "-o", exe, f"{here}/tls_bench.c", f"-I{prefix}/include", f"-L{prefix}/lib", "-lssl", "-lcrypto"], check=True)
p = subprocess.run([exe, sys.argv[1] if len(sys.argv) > 1 else "3"], capture_output=True, text=True); os.remove(exe)
print(p.stderr, end="")
if p.returncode: sys.exit(1)
MSS, IW = 1460, 10
rows = []
for l in p.stdout.splitlines():
    g, s, n, med, p5, p95, cb, sb, cert = l.split(",")
    r = dict(group=g, auth=s, handshakes=int(n), cpu_median_us=float(med), cpu_p5_us=float(p5), cpu_p95_us=float(p95), client_bytes=int(cb), server_bytes=int(sb), certificate_bytes=int(cert))
    # MODEL: TCP (1 RTT) + TLS (1 RTT) + extra RTTs if the server flight exceeds the initial window (slow start doubles) + serialisation
    seg, w, extra = math.ceil(r["server_bytes"] / MSS), IW, 0
    while seg > w: seg -= w; w *= 2; extra += 1
    r["extra_rtts"] = extra
    r["model_ms"] = {f"{km} km, {mbps} Mbit/s": 2 * (2 + extra) * km * 4.9e-3 + (r["client_bytes"] + r["server_bytes"]) * 8 / (mbps * 1e3) + r["cpu_median_us"] / 1e3
                     for km in (50, 500) for mbps in (2, 100)}
    rows.append(r); print(r)
save_json("adaptive/tls.json", dict(kind="CPU time and bytes MEASURED in memory; model_ms is a MODEL (fibre delay 4.9 us/km, TCP initial window 10 x 1460 B)", skipped=p.stderr.strip(), rows=rows))
