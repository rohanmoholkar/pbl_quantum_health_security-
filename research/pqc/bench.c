/* bench.c - latency, artefact size and heap use of classical and post-quantum primitives.
 * One library (OpenSSL libcrypto), one API (EVP), one thread, one machine, so rows are comparable
 * within a table. KEM operations and signature operations are reported as different classes.
 *
 *   bench <min_batch_s> <batches> <warmup_s> <message_bytes>     -> CSV on stdout
 *   T,class,alg,op,batch_index,ops_in_batch,ns_per_op    timing sample
 *   S,class,alg,item,bytes                               artefact size produced by the library
 *   M,class,alg,op,peak_heap_bytes                       extra heap during one operation (no stack)
 */
#include <openssl/evp.h>
#include <openssl/core_names.h>
#include <openssl/crypto.h>
#include <openssl/err.h>
#include <openssl/rsa.h>
#include <openssl/x509.h>
#include <malloc/malloc.h>
#ifdef __APPLE__
#include <pthread/qos.h>
#endif
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>

static size_t cur, peak; static int track;
static void add(void *p) { if (p) { cur += malloc_size(p); if (cur > peak) peak = cur; } }
static void sub(void *p) { if (p) { size_t s = malloc_size(p); cur = cur > s ? cur - s : 0; } }
static void *m_(size_t n, const char *f, int l) { void *p = malloc(n); if (track) add(p); return p; }
static void f_(void *p, const char *f, int l) { if (track) sub(p); free(p); }
static void *r_(void *p, size_t n, const char *f, int l) { if (track) sub(p); void *q = realloc(p, n); if (track) add(q); return q; }

static double now(void) { struct timespec t; clock_gettime(CLOCK_MONOTONIC_RAW, &t); return t.tv_sec + t.tv_nsec * 1e-9; }
static void die(const char *w) { fprintf(stderr, "FAIL %s\n", w); ERR_print_errors_fp(stderr); exit(1); }

typedef struct { const char *name, *type; int bits; const char *kemop; const char *md; int kem; } Alg;
static const Alg algs[] = {
  {"RSA-2048 (RSASVE)", "RSA", 2048, "RSASVE", 0, 1}, {"RSA-3072 (RSASVE)", "RSA", 3072, "RSASVE", 0, 1},
  {"ECDH P-256 (DHKEM)", "P-256", 0, "DHKEM", 0, 1}, {"X25519 (DHKEM)", "X25519", 0, "DHKEM", 0, 1},
  {"ML-KEM-512", "ML-KEM-512", 0, 0, 0, 1}, {"ML-KEM-768", "ML-KEM-768", 0, 0, 0, 1}, {"ML-KEM-1024", "ML-KEM-1024", 0, 0, 0, 1},
  {"X25519MLKEM768 (hybrid)", "X25519MLKEM768", 0, 0, 0, 1},
  {"RSA-2048 (PSS)", "RSA", 2048, 0, "SHA256", 0}, {"RSA-3072 (PSS)", "RSA", 3072, 0, "SHA256", 0},
  {"ECDSA P-256", "P-256", 0, 0, "SHA256", 0}, {"Ed25519", "ED25519", 0, 0, 0, 0},
  {"ML-DSA-44", "ML-DSA-44", 0, 0, 0, 0}, {"ML-DSA-65", "ML-DSA-65", 0, 0, 0, 0}, {"ML-DSA-87", "ML-DSA-87", 0, 0, 0, 0},
  {"SLH-DSA-SHA2-128s", "SLH-DSA-SHA2-128s", 0, 0, 0, 0}, {"SLH-DSA-SHA2-128f", "SLH-DSA-SHA2-128f", 0, 0, 0, 0},
  {"SLH-DSA-SHA2-256s", "SLH-DSA-SHA2-256s", 0, 0, 0, 0},
};
static unsigned char *msg; static size_t msglen;
static EVP_PKEY *key; static unsigned char *ct, *ss, *sig; static size_t ctl, ssl_, sigl;
static const Alg *A;

static EVP_PKEY *gen(void) {
  if (A->bits) return EVP_PKEY_Q_keygen(0, 0, "RSA", (size_t)A->bits);
  if (!strcmp(A->type, "P-256")) return EVP_PKEY_Q_keygen(0, 0, "EC", "P-256");
  return EVP_PKEY_Q_keygen(0, 0, A->type);
}
static void op_keygen(void) { EVP_PKEY *k = gen(); if (!k) die(A->name); EVP_PKEY_free(k); }
static void op_encaps(void) {
  EVP_PKEY_CTX *c = EVP_PKEY_CTX_new_from_pkey(0, key, 0); size_t a = 1 << 14, b = 1 << 10;
  if (EVP_PKEY_encapsulate_init(c, 0) <= 0 || (A->kemop && EVP_PKEY_CTX_set_kem_op(c, A->kemop) <= 0) ||
      EVP_PKEY_encapsulate(c, ct, &a, ss, &b) <= 0) die(A->name);
  ctl = a; ssl_ = b; EVP_PKEY_CTX_free(c);
}
static void op_decaps(void) {
  EVP_PKEY_CTX *c = EVP_PKEY_CTX_new_from_pkey(0, key, 0); size_t b = 1 << 10; unsigned char out[1 << 10];
  if (EVP_PKEY_decapsulate_init(c, 0) <= 0 || (A->kemop && EVP_PKEY_CTX_set_kem_op(c, A->kemop) <= 0) ||
      EVP_PKEY_decapsulate(c, out, &b, ct, ctl) <= 0 || b != ssl_ || memcmp(out, ss, b)) die(A->name);
  EVP_PKEY_CTX_free(c);
}
static void pss(EVP_PKEY_CTX *p) {
  if (A->bits && (EVP_PKEY_CTX_set_rsa_padding(p, RSA_PKCS1_PSS_PADDING) <= 0 ||
                  EVP_PKEY_CTX_set_rsa_pss_saltlen(p, RSA_PSS_SALTLEN_DIGEST) <= 0)) die("pss");
}
static void op_sign(void) {
  EVP_MD_CTX *c = EVP_MD_CTX_new(); EVP_PKEY_CTX *p = 0; size_t n = 1 << 16;
  if (EVP_DigestSignInit_ex(c, &p, A->md, 0, 0, key, 0) <= 0) die(A->name);
  pss(p); if (EVP_DigestSign(c, sig, &n, msg, msglen) <= 0) die(A->name);
  sigl = n; EVP_MD_CTX_free(c);
}
static void op_verify(void) {
  EVP_MD_CTX *c = EVP_MD_CTX_new(); EVP_PKEY_CTX *p = 0;
  if (EVP_DigestVerifyInit_ex(c, &p, A->md, 0, 0, key, 0) <= 0) die(A->name);
  pss(p); if (EVP_DigestVerify(c, sig, sigl, msg, msglen) != 1) die(A->name);
  EVP_MD_CTX_free(c);
}
static void measure(const char *op, void (*fn)(void), double minb, int nb, double warm) {
  double t0 = now(), t; long n = 0;
  do { fn(); n++; t = now() - t0; } while (t < warm);
  long per = (long)(minb / (t / n)) + 1;
  int is_rsa_keygen = A->bits && !strcmp(op, "keygen");      /* very wide distribution */
  int reps = is_rsa_keygen ? nb * 2 : nb;
  for (int b = 0; b < reps; b++) {
    t0 = now(); for (long i = 0; i < per; i++) fn(); t = now() - t0;
    printf("T,%s,%s,%s,%d,%ld,%.1f\n", A->kem ? "KEM" : "SIG", A->name, op, b, per, t / per * 1e9);
  }
  track = 1; cur = peak = 0; fn(); track = 0;
  printf("M,%s,%s,%s,%zu\n", A->kem ? "KEM" : "SIG", A->name, op, peak); fflush(stdout);
}
int main(int argc, char **argv) {
#ifdef __APPLE__
  pthread_set_qos_class_self_np(QOS_CLASS_USER_INTERACTIVE, 0);   /* ask for performance cores; otherwise timings can double */
#endif
  CRYPTO_set_mem_functions(m_, r_, f_);
  double minb = atof(argv[1]), warm = atof(argv[3]); int nb = atoi(argv[2]); msglen = (size_t)atoi(argv[4]);
  msg = calloc(1, msglen); ct = malloc(1 << 14); ss = malloc(1 << 10); sig = malloc(1 << 16);
  printf("V,%s\n", OpenSSL_version(OPENSSL_VERSION));
  for (size_t i = 0; i < sizeof algs / sizeof *algs; i++) {
    A = &algs[i]; const char *cl = A->kem ? "KEM" : "SIG";
    if (!(key = gen())) die(A->name);
    measure("keygen", op_keygen, minb, nb, warm);
    if (A->kem) { measure("encaps", op_encaps, minb, nb, warm); measure("decaps", op_decaps, minb, nb, warm);
      printf("S,%s,%s,ciphertext,%zu\nS,%s,%s,shared_secret,%zu\n", cl, A->name, ctl, cl, A->name, ssl_);
    } else { measure("sign", op_sign, minb, nb, warm); measure("verify", op_verify, minb, nb, warm);
      printf("S,%s,%s,signature,%zu\n", cl, A->name, sigl); }
    size_t n = 0; unsigned char *spki = 0; int d;
    if (EVP_PKEY_get_octet_string_param(key, OSSL_PKEY_PARAM_PUB_KEY, 0, 0, &n) > 0 && n) printf("S,%s,%s,public_key,%zu\n", cl, A->name, n);
    n = 0; if (EVP_PKEY_get_octet_string_param(key, OSSL_PKEY_PARAM_PRIV_KEY, 0, 0, &n) > 0 && n) printf("S,%s,%s,private_key,%zu\n", cl, A->name, n);
    if ((d = i2d_PUBKEY(key, &spki)) > 0) printf("S,%s,%s,public_key_spki_der,%d\n", cl, A->name, d);
    ERR_clear_error(); EVP_PKEY_free(key);
  }
  return 0;
}
