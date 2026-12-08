/* v0.9 Bitcoin header scanner: full 256-bit target, no lossy prediction.
 * Numeric Bitcoin hashes and targets are compared as little-endian integers.
 * Complete ranges remain in C. Each worker owns all mutable state.
 */
#include "sha_core.c"

typedef struct {
    State iv, mid;
    uint32x4_t fixed, zero, pad, len80, len32;
} NodePrepared;

const char *node_backend(void) {
    return HARDWARE ? "ARM SHA2 / exact 256-bit target"
                    : "PORTABLE EMULATION / correctness only, NOT M4 performance";
}

static inline NodePrepared node_prepare(const unsigned char *prefix) {
    NodePrepared p;
    p.iv = initial();
    p.mid = compress(p.iv, loadbe(prefix), loadbe(prefix + 16),
                     loadbe(prefix + 32), loadbe(prefix + 48));
    unsigned char tail[16] = {0};
    memcpy(tail, prefix + 64, 12);
    p.fixed = loadbe(tail);
    p.zero = vdupq_n_u32(0);
    p.pad = vsetq_lane_u32(0x80000000, p.zero, 0);
    p.len80 = vsetq_lane_u32(640, p.zero, 3);
    p.len32 = vsetq_lane_u32(256, p.zero, 3);
    return p;
}

static inline State node_inner(const NodePrepared *p, uint32_t nonce) {
    return compress(p->mid,
        vsetq_lane_u32(__builtin_bswap32(nonce), p->fixed, 3),
        p->pad, p->zero, p->len80);
}

static inline State node_outer(const NodePrepared *p, State first) {
    return compress(p->iv, first.a, first.b, p->pad, p->len32);
}

void node_digest(const unsigned char *prefix, uint32_t nonce,
                 unsigned char *out) {
    if (!out) return;
    if (!prefix) { memset(out, 0, 32); return; }
    NodePrepared p = node_prepare(prefix);
    digest(node_outer(&p, node_inner(&p, nonce)), out);
}

static int node_scan_full(const NodePrepared *p, uint32_t start, uint32_t count,
                          const unsigned char *target, uint32_t cutoff,
                          uint32_t *nonce, unsigned char *out,
                          uint64_t *scanned) {
    for (uint32_t i = 0; i < count; ++i) {
        State final = node_outer(p, node_inner(p, start + i));
        *scanned = (uint64_t)i + 1;
        /* Avoid serializing obviously failing digests in the baseline too. */
        if (__builtin_bswap32(vgetq_lane_u32(final.b, 3)) > cutoff) continue;
        unsigned char d[32];
        digest(final, d);
        if (cmp(d, target) <= 0) {
            *nonce = start + i;
            memcpy(out, d, 32);
            return 1;
        }
    }
    return 0;
}

static int node_scan_exact(const NodePrepared *p, uint32_t start, uint32_t count,
                           const unsigned char *target, uint32_t cutoff,
                           uint32_t *nonce, unsigned char *out,
                           uint64_t *scanned, uint64_t *skipped) {
    for (uint32_t i = 0; i < count; ++i) {
        State first = node_inner(p, start + i), final;
        *scanned = (uint64_t)i + 1;
        /* Strictly greater high word is the only early rejection. Equality
         * must finish SHA256d and compare every remaining target bit. */
        if (!outer_filter(p->iv, first, p->pad, p->len32, cutoff, &final)) {
            ++*skipped;
            continue;
        }
        unsigned char d[32];
        digest(final, d);
        if (cmp(d, target) <= 0) {
            *nonce = start + i;
            memcpy(out, d, 32);
            return 1;
        }
    }
    return 0;
}

/* Return 1 for a hit, 0 for exhaustion, -1 for invalid arguments.
 * count is nonzero and start+count <= 2^32. A hit is the first in nonce order.
 * Zero target is valid for testing; it normally scans the complete range.
 * No best-digest estimate is returned when the range contains no target hit.
 */
int node_scan(const unsigned char *prefix, uint32_t start, uint32_t count,
              const unsigned char *target, int exact, uint32_t *nonce,
              unsigned char *out, uint64_t *scanned, uint64_t *skipped) {
    if (nonce) *nonce = 0;
    if (out) memset(out, 0, 32);
    if (scanned) *scanned = 0;
    if (skipped) *skipped = 0;
    if (!prefix || !target || !nonce || !out || !scanned || !skipped ||
        !count || (uint64_t)start + count > (UINT64_C(1) << 32) ||
        (exact != 0 && exact != 1)) return -1;
    NodePrepared p = node_prepare(prefix);
    uint32_t cutoff = le(target + 28);
    if (exact)
        return node_scan_exact(&p, start, count, target, cutoff,
                               nonce, out, scanned, skipped);
    return node_scan_full(&p, start, count, target, cutoff,
                          nonce, out, scanned);
}
