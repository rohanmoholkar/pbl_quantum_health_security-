"""Hybrid QKD + ML-KEM + X25519 session establishment with REAL cryptography (OpenSSL via `cryptography`).

Only the QKD keys are simulated: KeyStore hands out random keys with IDs, like an ETSI GS QKD 014 KME pair.

Modes          key material                              authentication
  classical    X25519                                    ECDSA P-256
  pqc          ML-KEM-768                                ML-DSA-65
  qkd          QKD key                                   HMAC with a pre-shared key
  hybrid       QKD key + ML-KEM-768 + X25519             ML-DSA-65
  fallback     ML-KEM-768 + X25519 (QKD store empty)     ML-DSA-65

Combiner: K = HKDF-SHA384(salt = H(transcript), IKM = len|k_1|len|k_2|..., info = label). The transcript holds the mode, the
sensitivity class, all public values and the QKD key ID, and is signed, so a forced downgrade is detected.
"""
import hashlib, hmac, os, secrets, struct, sys, time
import numpy as np
from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.asymmetric import ec, mldsa, mlkem, x25519
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.hkdf import HKDF
from cryptography.hazmat.primitives.serialization import Encoding, PublicFormat
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from common import CFG, save_json

USES = {"classical": (0, 0, 1), "pqc": (0, 1, 0), "qkd": (1, 0, 0), "hybrid": (1, 1, 1), "fallback": (0, 1, 1)}   # qkd, ml-kem, x25519


class KeyStore:
    """Pair of synchronised QKD key stores; every key is delivered once."""
    def __init__(self, n): self.a = {secrets.token_bytes(16): secrets.token_bytes(32) for _ in range(n)}; self.b = dict(self.a)
    def next(self): return self.a.popitem()
    def by_id(self, i): return self.b.pop(i)            # KeyError if replayed


class Party:
    def __init__(self):
        self.ec, self.pq = ec.generate_private_key(ec.SECP256R1()), mldsa.MLDSA65PrivateKey.generate()

    def sign(self, mode, m, psk):
        if mode == "qkd": return hmac.new(psk, m, hashlib.sha384).digest()
        return self.ec.sign(m, ec.ECDSA(hashes.SHA256())) if mode == "classical" else self.pq.sign(m)


def verify(mode, peer, sig, m, psk):
    if mode == "qkd":
        if not hmac.compare_digest(sig, hmac.new(psk, m, hashlib.sha384).digest()): raise InvalidSignature
    elif mode == "classical": peer.ec.public_key().verify(sig, m, ec.ECDSA(hashes.SHA256()))
    else: peer.pq.public_key().verify(sig, m)


def lp(*xs): return b"".join(struct.pack(">I", len(x)) + x for x in xs)


def derive(mode, cls, transcript, secrets_):
    return HKDF(hashes.SHA384(), 32, hashlib.sha384(transcript).digest(), lp(b"abdm-hybrid-v1", mode.encode(), cls.encode())).derive(lp(*secrets_))


def session(mode, A, B, store, psk, cls="routine", tamper=None):
    """A initiates, B responds. Returns (key_A, key_B, bytes on the wire). Raises InvalidSignature on tampering."""
    q, k, x = USES[mode]
    m1, sa = [mode.encode(), cls.encode(), os.urandom(32)], []
    if q: kid, kq = store.next(); m1.append(kid)
    if k: dk = mlkem.MLKEM768PrivateKey.generate(); m1.append(dk.public_key().public_bytes_raw())
    if x: xa = x25519.X25519PrivateKey.generate(); m1.append(xa.public_key().public_bytes_raw())
    w1 = lp(*m1)
    if tamper: w1 = tamper(w1)
    # responder
    f, i = [], 0
    while i < len(w1): n = struct.unpack(">I", w1[i:i + 4])[0]; f.append(w1[i + 4:i + 4 + n]); i += 4 + n
    mb, cb = f[0].decode(), f[1].decode(); q2, k2, x2 = USES[mb]; rest = f[3:]; m2, sb = [os.urandom(32)], []
    if q2: sb.append(store.by_id(rest.pop(0)))
    if k2: ss, ct = mlkem.MLKEM768PublicKey.from_public_bytes(rest.pop(0)).encapsulate(); sb.append(ss); m2.append(ct)
    if x2: xb = x25519.X25519PrivateKey.generate(); sb.append(xb.exchange(x25519.X25519PublicKey.from_public_bytes(rest.pop(0)))); m2.append(xb.public_key().public_bytes_raw())
    w2 = lp(*m2); tb = w1 + w2; sig_b = B.sign(mb, b"B" + tb, psk); key_b = derive(mb, cb, tb, sb)
    # initiator checks the responder's signature over ITS OWN view of the transcript
    ta = lp(*m1) + w2; verify(mode, B, sig_b, b"B" + ta, psk)
    j = 1
    if q: sa.append(kq)
    if k: sa.append(dk.decapsulate(m2[j])); j += 1
    if x: sa.append(xa.exchange(x25519.X25519PublicKey.from_public_bytes(m2[j])))
    key_a = derive(mode, cls, ta, sa); sig_a = A.sign(mode, b"A" + ta, psk); verify(mb, A, sig_a, b"A" + tb, psk)
    return key_a, key_b, len(w1) + len(w2) + len(sig_a) + len(sig_b)


def self_test():
    A, B, st, psk = Party(), Party(), KeyStore(50), secrets.token_bytes(48); r = {}
    for m in USES: a, b, _ = session(m, A, B, st, psk); r[f"{m}: both sides derive the same key"] = a == b
    def expect(fn, exc):
        try: fn(); return False
        except exc: return True
    down = lambda w: lp(b"fallback") + w[4 + len("hybrid"):]
    r["stripping 'hybrid' to 'fallback' on the wire is detected"] = expect(lambda: session("hybrid", A, B, st, psk, tamper=down), (InvalidSignature, ValueError, struct.error))
    r["changing the sensitivity class on the wire is detected"] = expect(lambda: session("hybrid", A, B, st, psk, cls="routine", tamper=lambda w: w.replace(b"routine", b"ROUTINE")), InvalidSignature)
    t, s = b"t", [os.urandom(32) for _ in range(3)]; base = derive("hybrid", "r", t, s)
    r["key changes if any one component changes"] = all(derive("hybrid", "r", t, [os.urandom(32) if i == j else v for i, v in enumerate(s)]) != base for j in range(3))
    kid, _ = st.next(); st.by_id(kid); r["a QKD key ID cannot be used twice"] = expect(lambda: st.by_id(kid), KeyError)
    return r


def timed(fn, batches, warm=0.15, minb=0.02):
    t0, n = time.perf_counter(), 0
    while time.perf_counter() - t0 < warm: fn(); n += 1
    per = max(1, int(minb / (warm / n))); v = []
    for _ in range(batches):
        t = time.perf_counter()
        for _ in range(per): fn()
        v.append((time.perf_counter() - t) / per * 1e6)
    bs = np.median(np.random.default_rng(1).choice(v, (2000, len(v))), 1)
    return dict(median_us=float(np.median(v)), ci95_us=[float(np.percentile(bs, 2.5)), float(np.percentile(bs, 97.5))], sd_us=float(np.std(v, ddof=1)))


if __name__ == "__main__":
    tests = self_test()
    for k, v in tests.items(): print("PASS" if v else "FAIL", k)
    assert all(tests.values())
    A, B, psk, store = Party(), Party(), secrets.token_bytes(48), KeyStore(200_000)
    est, aead = {}, {}
    for m in USES:
        wire = [session(m, A, B, store, psk)[2] for _ in range(20)]
        est[m] = dict(**timed(lambda: session(m, A, B, store, psk), 30), wire_bytes=int(np.median(wire)), qkd_bits_used=256 * USES[m][0])
        print(m, est[m])
    key = AESGCM(secrets.token_bytes(32))
    for size in (2_000, 20_000, 200_000, 2_000_000, 20_000_000):
        pt, nonce = os.urandom(size), os.urandom(12); ct = key.encrypt(nonce, pt, None)
        aead[size] = dict(encrypt=timed(lambda: key.encrypt(nonce, pt, None), 15), decrypt=timed(lambda: key.decrypt(nonce, ct, None), 15))
        print(size, round(aead[size]["encrypt"]["median_us"], 1), round(aead[size]["decrypt"]["median_us"], 1))
    save_json("adaptive/protocol.json", dict(kind="MEASURED on this machine, both endpoints in one process, no network; QKD keys simulated", tests=tests, establishment=est, aes256gcm=aead))
