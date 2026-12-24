/* tls_bench.c - full TLS 1.3 handshakes in memory (no network, no disk): CPU time of both endpoints and bytes per direction.
 * One self-signed certificate per server; real deployments send a chain, so authentication bytes are a lower bound.
 *   tls_bench <seconds_per_config>   ->  CSV: group,sigalg,handshakes,median_us,p5_us,p95_us,client_bytes,server_bytes,cert_der_bytes */
#include <openssl/err.h>
#include <openssl/evp.h>
#include <openssl/ssl.h>
#include <openssl/x509.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
#ifdef __APPLE__
#include <pthread/qos.h>
#endif
static double now(void) { struct timespec t; clock_gettime(CLOCK_MONOTONIC_RAW, &t); return t.tv_sec + t.tv_nsec * 1e-9; }
static int cmp(const void *a, const void *b) { double x = *(double *)a, y = *(double *)b; return (x > y) - (x < y); }
static void die(const char *m) { fprintf(stderr, "FAIL %s\n", m); ERR_print_errors_fp(stderr); exit(1); }
int main(int argc, char **argv) {
#ifdef __APPLE__
  pthread_set_qos_class_self_np(QOS_CLASS_USER_INTERACTIVE, 0);
#endif
  const char *cfg[][3] = {{"X25519", "EC", "ECDSA P-256"}, {"X25519", "RSA", "RSA-2048"}, {"X25519MLKEM768", "EC", "ECDSA P-256"},
    {"MLKEM768", "ML-DSA-44", "ML-DSA-44"}, {"X25519MLKEM768", "ML-DSA-65", "ML-DSA-65"}, {"MLKEM1024", "ML-DSA-87", "ML-DSA-87"},
    {"X25519MLKEM768", "SLH-DSA-SHA2-128f", "SLH-DSA-SHA2-128f"}};
  double sec = atof(argv[1]);
  for (size_t i = 0; i < sizeof cfg / sizeof *cfg; i++) {
    EVP_PKEY *k = !strcmp(cfg[i][1], "EC") ? EVP_PKEY_Q_keygen(0, 0, "EC", "P-256") : !strcmp(cfg[i][1], "RSA") ? EVP_PKEY_Q_keygen(0, 0, "RSA", (size_t)2048) : EVP_PKEY_Q_keygen(0, 0, cfg[i][1]);
    if (!k) die("key");
    X509 *x = X509_new(); X509_set_version(x, 2); ASN1_INTEGER_set(X509_get_serialNumber(x), 1);
    X509_gmtime_adj(X509_getm_notBefore(x), -60); X509_gmtime_adj(X509_getm_notAfter(x), 86400); X509_set_pubkey(x, k);
    X509_NAME *n = X509_NAME_new(); X509_NAME_add_entry_by_txt(n, "CN", MBSTRING_ASC, (const unsigned char *)"hospital.example", -1, -1, 0);
    X509_set_subject_name(x, n); X509_set_issuer_name(x, n);
    int classical = !strcmp(cfg[i][1], "EC") || !strcmp(cfg[i][1], "RSA");
    if (!X509_sign(x, k, classical ? EVP_sha256() : NULL)) die("sign cert");
    SSL_CTX *s = SSL_CTX_new(TLS_server_method()), *c = SSL_CTX_new(TLS_client_method());
    SSL_CTX_set_min_proto_version(s, TLS1_3_VERSION); SSL_CTX_set_min_proto_version(c, TLS1_3_VERSION); SSL_CTX_set_num_tickets(s, 0);
    if (SSL_CTX_use_certificate(s, x) != 1 || SSL_CTX_use_PrivateKey(s, k) != 1) die("use cert");
    X509_STORE_add_cert(SSL_CTX_get_cert_store(c), x); SSL_CTX_set_verify(c, SSL_VERIFY_PEER, NULL);
    if (SSL_CTX_set1_groups_list(s, cfg[i][0]) != 1 || SSL_CTX_set1_groups_list(c, cfg[i][0]) != 1) die(cfg[i][0]);
    if (!strncmp(cfg[i][1], "SLH", 3)) { if (SSL_CTX_set1_sigalgs_list(s, "slhdsa_sha2_128f") != 1 || SSL_CTX_set1_sigalgs_list(c, "slhdsa_sha2_128f") != 1) { fprintf(stderr, "SKIP %s: not usable for TLS authentication in this build\n", cfg[i][2]); ERR_clear_error(); continue; } }
    double *v = malloc(sizeof(double) * 200000); int m = 0; uint64_t cb = 0, sb = 0; double end = now() + sec;
    while (now() < end && m < 200000) {
      double t = now(); SSL *cl = SSL_new(c), *sv = SSL_new(s); BIO *a, *b; BIO_new_bio_pair(&a, 1 << 17, &b, 1 << 17);
      SSL_set_bio(cl, a, a); SSL_set_bio(sv, b, b); SSL_set_connect_state(cl); SSL_set_accept_state(sv);
      int r = 0; while (!SSL_is_init_finished(cl) || !SSL_is_init_finished(sv)) { SSL_do_handshake(cl); SSL_do_handshake(sv); if (++r > 20) die("handshake"); }
      if (SSL_get_verify_result(cl) != X509_V_OK) die("verify");
      cb = BIO_number_written(a); sb = BIO_number_written(b); SSL_free(cl); SSL_free(sv); v[m++] = (now() - t) * 1e6;
    }
    qsort(v, m, sizeof(double), cmp); unsigned char *d = 0; int dl = i2d_X509(x, &d);
    printf("%s,%s,%d,%.1f,%.1f,%.1f,%llu,%llu,%d\n", cfg[i][0], cfg[i][2], m, v[m / 2], v[m / 20], v[m - 1 - m / 20], (unsigned long long)cb, (unsigned long long)sb, dl); fflush(stdout);
    free(v); SSL_CTX_free(s); SSL_CTX_free(c); X509_free(x); EVP_PKEY_free(k); ERR_clear_error();
  }
  return 0;
}
