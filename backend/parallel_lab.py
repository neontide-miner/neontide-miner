#!/usr/bin/env python3
"""NeonTide Parallel Nonce Lab v1.1. Offline; no RPC, mining, or production file changes."""
import argparse, concurrent.futures, ctypes as C, hashlib, json, os, pathlib, platform, random, shutil, statistics, struct, subprocess, tempfile, time
from datetime import datetime

ORIGINAL = {'node_native.c': '/* v0.9 Bitcoin header scanner: full 256-bit target, no lossy prediction.\n * Numeric Bitcoin hashes and targets are compared as little-endian integers.\n * Complete ranges remain in C. Each worker owns all mutable state.\n */\n#include "sha_core.c"\n\ntypedef struct {\n    State iv, mid;\n    uint32x4_t fixed, zero, pad, len80, len32;\n} NodePrepared;\n\nconst char *node_backend(void) {\n    return HARDWARE ? "ARM SHA2 / exact 256-bit target"\n                    : "PORTABLE EMULATION / correctness only, NOT M4 performance";\n}\n\nstatic inline NodePrepared node_prepare(const unsigned char *prefix) {\n    NodePrepared p;\n    p.iv = initial();\n    p.mid = compress(p.iv, loadbe(prefix), loadbe(prefix + 16),\n                     loadbe(prefix + 32), loadbe(prefix + 48));\n    unsigned char tail[16] = {0};\n    memcpy(tail, prefix + 64, 12);\n    p.fixed = loadbe(tail);\n    p.zero = vdupq_n_u32(0);\n    p.pad = vsetq_lane_u32(0x80000000, p.zero, 0);\n    p.len80 = vsetq_lane_u32(640, p.zero, 3);\n    p.len32 = vsetq_lane_u32(256, p.zero, 3);\n    return p;\n}\n\nstatic inline State node_inner(const NodePrepared *p, uint32_t nonce) {\n    return compress(p->mid,\n        vsetq_lane_u32(__builtin_bswap32(nonce), p->fixed, 3),\n        p->pad, p->zero, p->len80);\n}\n\nstatic inline State node_outer(const NodePrepared *p, State first) {\n    return compress(p->iv, first.a, first.b, p->pad, p->len32);\n}\n\nvoid node_digest(const unsigned char *prefix, uint32_t nonce,\n                 unsigned char *out) {\n    if (!out) return;\n    if (!prefix) { memset(out, 0, 32); return; }\n    NodePrepared p = node_prepare(prefix);\n    digest(node_outer(&p, node_inner(&p, nonce)), out);\n}\n\nstatic int node_scan_full(const NodePrepared *p, uint32_t start, uint32_t count,\n                          const unsigned char *target, uint32_t cutoff,\n                          uint32_t *nonce, unsigned char *out,\n                          uint64_t *scanned) {\n    for (uint32_t i = 0; i < count; ++i) {\n        State final = node_outer(p, node_inner(p, start + i));\n        *scanned = (uint64_t)i + 1;\n        /* Avoid serializing obviously failing digests in the baseline too. */\n        if (__builtin_bswap32(vgetq_lane_u32(final.b, 3)) > cutoff) continue;\n        unsigned char d[32];\n        digest(final, d);\n        if (cmp(d, target) <= 0) {\n            *nonce = start + i;\n            memcpy(out, d, 32);\n            return 1;\n        }\n    }\n    return 0;\n}\n\nstatic int node_scan_exact(const NodePrepared *p, uint32_t start, uint32_t count,\n                           const unsigned char *target, uint32_t cutoff,\n                           uint32_t *nonce, unsigned char *out,\n                           uint64_t *scanned, uint64_t *skipped) {\n    for (uint32_t i = 0; i < count; ++i) {\n        State first = node_inner(p, start + i), final;\n        *scanned = (uint64_t)i + 1;\n        /* Strictly greater high word is the only early rejection. Equality\n         * must finish SHA256d and compare every remaining target bit. */\n        if (!outer_filter(p->iv, first, p->pad, p->len32, cutoff, &final)) {\n            ++*skipped;\n            continue;\n        }\n        unsigned char d[32];\n        digest(final, d);\n        if (cmp(d, target) <= 0) {\n            *nonce = start + i;\n            memcpy(out, d, 32);\n            return 1;\n        }\n    }\n    return 0;\n}\n\n/* Return 1 for a hit, 0 for exhaustion, -1 for invalid arguments.\n * count is nonzero and start+count <= 2^32. A hit is the first in nonce order.\n * Zero target is valid for testing; it normally scans the complete range.\n * No best-digest estimate is returned when the range contains no target hit.\n */\nint node_scan(const unsigned char *prefix, uint32_t start, uint32_t count,\n              const unsigned char *target, int exact, uint32_t *nonce,\n              unsigned char *out, uint64_t *scanned, uint64_t *skipped) {\n    if (nonce) *nonce = 0;\n    if (out) memset(out, 0, 32);\n    if (scanned) *scanned = 0;\n    if (skipped) *skipped = 0;\n    if (!prefix || !target || !nonce || !out || !scanned || !skipped ||\n        !count || (uint64_t)start + count > (UINT64_C(1) << 32) ||\n        (exact != 0 && exact != 1)) return -1;\n    NodePrepared p = node_prepare(prefix);\n    uint32_t cutoff = le(target + 28);\n    if (exact)\n        return node_scan_exact(&p, start, count, target, cutoff,\n                               nonce, out, scanned, skipped);\n    return node_scan_full(&p, start, count, target, cutoff,\n                          nonce, out, scanned);\n}\n', 'sha_core.c': '/* Hybrid research engine: no RPC or block submission. */\n#include <stdint.h>\n#include <string.h>\n#if defined(__aarch64__) && defined(__ARM_FEATURE_SHA2)\n#include <arm_neon.h>\n#define HARDWARE 1\n#else\n#define HARDWARE 0\ntypedef struct {uint32_t v[4];} uint32x4_t;\nstatic inline uint32x4_t vld1q_u32(const uint32_t *p){return (uint32x4_t){{p[0],p[1],p[2],p[3]}};}\nstatic inline uint32x4_t vaddq_u32(uint32x4_t a,uint32x4_t b){for(int i=0;i<4;i++)a.v[i]+=b.v[i];return a;}\nstatic inline uint32x4_t vdupq_n_u32(uint32_t x){return (uint32x4_t){{x,x,x,x}};}\n#define vgetq_lane_u32(a,i) ((a).v[i])\nstatic inline uint32x4_t vsetq_lane_u32(uint32_t x,uint32x4_t a,int i){a.v[i]=x;return a;}\nstatic inline uint32_t rr(uint32_t x,int n){return (x>>n)|(x<<(32-n));}\nstatic inline uint32_t sm0(uint32_t x){return rr(x,7)^rr(x,18)^(x>>3);}\nstatic inline uint32_t sm1(uint32_t x){return rr(x,17)^rr(x,19)^(x>>10);}\nstatic inline uint32x4_t vsha256su0q_u32(uint32x4_t a,uint32x4_t b){uint32x4_t r;for(int i=0;i<4;i++)r.v[i]=a.v[i]+sm0(i==3?b.v[0]:a.v[i+1]);return r;}\nstatic inline uint32x4_t vsha256su1q_u32(uint32x4_t a,uint32x4_t b,uint32x4_t c){for(int i=0;i<4;i++)a.v[i]+=(i==0?b.v[1]:i==1?b.v[2]:i==2?b.v[3]:c.v[0])+sm1(i<2?c.v[i+2]:a.v[i-2]);return a;}\nstatic inline void step4(uint32x4_t *a,uint32x4_t *b,uint32x4_t kw){for(int i=0;i<4;i++){uint32_t A=a->v[0],B=a->v[1],C=a->v[2],D=a->v[3],E=b->v[0],F=b->v[1],G=b->v[2],H=b->v[3];uint32_t t1=H+(rr(E,6)^rr(E,11)^rr(E,25))+(G^(E&(F^G)))+kw.v[i];uint32_t t2=(rr(A,2)^rr(A,13)^rr(A,22))+((A&B)|(C&(A|B)));*a=(uint32x4_t){{t1+t2,A,B,C}};*b=(uint32x4_t){{D+t1,E,F,G}};}}\nstatic inline uint32x4_t vsha256hq_u32(uint32x4_t a,uint32x4_t b,uint32x4_t kw){step4(&a,&b,kw);return a;}\nstatic inline uint32x4_t vsha256h2q_u32(uint32x4_t b,uint32x4_t a,uint32x4_t kw){step4(&a,&b,kw);return b;}\n#endif\nstatic inline uint32_t rot(uint32_t x,int n){return (x>>n)|(x<<(32-n));}\nstatic inline uint32_t be(const unsigned char *p){return ((uint32_t)p[0]<<24)|((uint32_t)p[1]<<16)|((uint32_t)p[2]<<8)|p[3];}\nstatic inline uint32_t le(const unsigned char *p){return __builtin_bswap32(be(p));}\nstatic inline void putbe(unsigned char *p,uint32_t x){for(int i=0;i<4;i++)p[i]=(unsigned char)(x>>(24-8*i));}\nstatic const uint32_t K[64]={\n0x428a2f98,0x71374491,0xb5c0fbcf,0xe9b5dba5,0x3956c25b,0x59f111f1,0x923f82a4,0xab1c5ed5,\n0xd807aa98,0x12835b01,0x243185be,0x550c7dc3,0x72be5d74,0x80deb1fe,0x9bdc06a7,0xc19bf174,\n0xe49b69c1,0xefbe4786,0x0fc19dc6,0x240ca1cc,0x2de92c6f,0x4a7484aa,0x5cb0a9dc,0x76f988da,\n0x983e5152,0xa831c66d,0xb00327c8,0xbf597fc7,0xc6e00bf3,0xd5a79147,0x06ca6351,0x14292967,\n0x27b70a85,0x2e1b2138,0x4d2c6dfc,0x53380d13,0x650a7354,0x766a0abb,0x81c2c92e,0x92722c85,\n0xa2bfe8a1,0xa81a664b,0xc24b8b70,0xc76c51a3,0xd192e819,0xd6990624,0xf40e3585,0x106aa070,\n0x19a4c116,0x1e376c08,0x2748774c,0x34b0bcb5,0x391c0cb3,0x4ed8aa4a,0x5b9cca4f,0x682e6ff3,\n0x748f82ee,0x78a5636f,0x84c87814,0x8cc70208,0x90befffa,0xa4506ceb,0xbef9a3f7,0xc67178f2};\ntypedef struct {uint32x4_t a,b;} State;\nstatic inline State initial(void){const uint32_t iv[8]={0x6a09e667,0xbb67ae85,0x3c6ef372,0xa54ff53a,0x510e527f,0x9b05688c,0x1f83d9ab,0x5be0cd19};return (State){vld1q_u32(iv),vld1q_u32(iv+4)};}\nstatic inline uint32x4_t loadbe(const unsigned char *p){\n#if HARDWARE\n return vreinterpretq_u32_u8(vrev32q_u8(vld1q_u8(p)));\n#else\n uint32_t a[4]={be(p),be(p+4),be(p+8),be(p+12)};return vld1q_u32(a);\n#endif\n}\nstatic inline State compress(State s,uint32x4_t w0,uint32x4_t w1,uint32x4_t w2,uint32x4_t w3){\n uint32x4_t a=s.a,b=s.b,w[4]={w0,w1,w2,w3};\n for(int i=0;i<16;i++){\n  int j=i&3;\n  if(i>=4) w[j]=vsha256su1q_u32(vsha256su0q_u32(w[j],w[(j+1)&3]),w[(j+2)&3],w[(j+3)&3]);\n  uint32x4_t wk=vaddq_u32(w[j],vld1q_u32(K+4*i)),old=a;\n  a=vsha256hq_u32(a,b,wk); b=vsha256h2q_u32(b,old,wk);\n }\n return (State){vaddq_u32(a,s.a),vaddq_u32(b,s.b)};\n}\n\n/* Outer SHA: 60 rounds in hardware; calculate only e61 to get exact final h64.\n   On possible hits or minimum ties, complete the final hardware group. */\nstatic inline int outer_filter(State iv, State first, uint32x4_t pad, uint32x4_t len, uint32_t cutoff, State *out){\n uint32x4_t a=iv.a,b=iv.b,w[4]={first.a,first.b,pad,len};\n for(int i=0;i<15;i++){\n   int j=i&3;\n   if(i>=4)w[j]=vsha256su1q_u32(vsha256su0q_u32(w[j],w[(j+1)&3]),w[(j+2)&3],w[(j+3)&3]);\n   uint32x4_t kw=vaddq_u32(w[j],vld1q_u32(K+4*i)),old=a;\n   a=vsha256hq_u32(a,b,kw);b=vsha256h2q_u32(b,old,kw);\n }\n // W60 only; avoids computing W61..63 on rejected candidates.\n uint32_t w58=vgetq_lane_u32(w[2],2),w53=vgetq_lane_u32(w[1],1),w45=vgetq_lane_u32(w[3],1),w44=vgetq_lane_u32(w[3],0);\n uint32_t w60=(rot(w58,17)^rot(w58,19)^(w58>>10))+w53+(rot(w45,7)^rot(w45,18)^(w45>>3))+w44;\n uint32_t e=vgetq_lane_u32(b,0),f=vgetq_lane_u32(b,1),g=vgetq_lane_u32(b,2),h=vgetq_lane_u32(b,3),d=vgetq_lane_u32(a,3);\n uint32_t e61=d+h+(rot(e,6)^rot(e,11)^rot(e,25))+(g^(e&(f^g)))+K[60]+w60;\n uint32_t hi=__builtin_bswap32(vgetq_lane_u32(iv.b,3)+e61);\n if(hi>cutoff)return 0;\n w[3]=vsha256su1q_u32(vsha256su0q_u32(w[3],w[0]),w[1],w[2]);\n uint32x4_t kw=vaddq_u32(w[3],vld1q_u32(K+60)),old=a;\n a=vsha256hq_u32(a,b,kw);b=vsha256h2q_u32(b,old,kw);\n *out=(State){vaddq_u32(a,iv.a),vaddq_u32(b,iv.b)};return 1;\n}\nstatic inline void digest(State s,unsigned char *d){\n#if HARDWARE\n vst1q_u8(d,vrev32q_u8(vreinterpretq_u8_u32(s.a)));vst1q_u8(d+16,vrev32q_u8(vreinterpretq_u8_u32(s.b)));\n#else\n for(int i=0;i<4;i++){putbe(d+4*i,s.a.v[i]);putbe(d+16+4*i,s.b.v[i]);}\n#endif\n}\nstatic inline int cmp(const unsigned char *a,const unsigned char *b){for(int i=31;i>=0;i--)if(a[i]!=b[i])return a[i]<b[i]?-1:1;return 0;}\nconst char *backend(void){return HARDWARE?"ARM SHA2 + exact high-word filter":"portable four-round emulation (NOT ARM speed)";}\nuint32_t scan_hybrid(const unsigned char *prefix,uint32_t start,uint32_t count,const unsigned char *target,unsigned char *best,uint32_t *bestnonce,uint64_t *skipped){\n State iv=initial(),mid=compress(iv,loadbe(prefix),loadbe(prefix+16),loadbe(prefix+32),loadbe(prefix+48));\n unsigned char tail[16]={0};memcpy(tail,prefix+64,12);uint32x4_t fixed=loadbe(tail),z=vdupq_n_u32(0),pad=vsetq_lane_u32(0x80000000,z,0),len80=vsetq_lane_u32(640,z,3),len32=vsetq_lane_u32(256,z,3);\n uint32_t thi=le(target+28),bhi=UINT32_MAX;*skipped=0;memset(best,255,32);*bestnonce=start;\n for(uint32_t i=0;i<count;i++){\n  uint32_t n=start+i;State first=compress(mid,vsetq_lane_u32(__builtin_bswap32(n),fixed,3),pad,z,len80),final;\n  uint32_t cutoff=thi>bhi?thi:bhi;\n  if(!outer_filter(iv,first,pad,len32,cutoff,&final)){++*skipped;continue;}\n  unsigned char d[32];digest(final,d);\n  if(i==0||cmp(d,best)<0){memcpy(best,d,32);*bestnonce=n;bhi=le(d+28);}\n  if(cmp(d,target)<=0)return i+1;\n }\n return count;\n}\n'}

MODES=(1,2,4,8)
MAX=(1<<256)-1
U32=(1<<32)-1
GENESIS=bytes.fromhex('01000000'+'00'*32+'3ba3edfd7a7b12b27ac72c3e67768f617fc81bc3888a51323a9fb8aa4b1e5e4a'+'29ab5f49ffff001d1dac2b7c')

def emit_batch(n,outer):
    name=f'batch_{"outer" if outer else "inner"}{n}'
    sig=(f'static inline unsigned {name}(const NodePrepared *p,const State *first,uint32_t cutoff,State *result)' if outer else f'static inline void {name}(const NodePrepared *p,uint32_t start,State *result)')
    lines=[sig+' {']; state='p->iv' if outer else 'p->mid'
    for i in range(n):
        init=[f'first[{i}].a',f'first[{i}].b','p->pad','p->len32'] if outer else [f'vsetq_lane_u32(__builtin_bswap32(start+{i}u),p->fixed,3)','p->pad','p->zero','p->len80']
        lines.append(f'uint32x4_t a{i}={state}.a,b{i}={state}.b;')
        lines.extend(f'uint32x4_t w{i}_{j}={v};' for j,v in enumerate(init))
    for r in range(15 if outer else 16):
        j=r%4; lines.append('{');lines.append(f'uint32x4_t k=vld1q_u32(K+{4*r});')
        for i in range(n):
            w=lambda x:f'w{i}_{x%4}'
            if r>=4:lines.append(f'{w(j)}=vsha256su1q_u32(vsha256su0q_u32({w(j)},{w(j+1)}),{w(j+2)},{w(j+3)});')
            lines.append(f'uint32x4_t kw{i}=vaddq_u32({w(j)},k),old{i}=a{i};')
        # Explicit interleaving: independent SHA256H instructions then SHA256H2.
        for i in range(n):lines.append(f'a{i}=vsha256hq_u32(a{i},b{i},kw{i});')
        for i in range(n):lines.append(f'b{i}=vsha256h2q_u32(b{i},old{i},kw{i});')
        lines.append('}')
    if outer:
        lines.append('unsigned mask=0;')
        for i in range(n):lines.append(f'if(finish_exact(p->iv,a{i},b{i},w{i}_0,w{i}_1,w{i}_2,w{i}_3,cutoff,&result[{i}]))mask|=1u<<{i};')
        lines.append('return mask;')
    else:
        for i in range(n):lines.append(f'result[{i}]=(State){{vaddq_u32(a{i},p->mid.a),vaddq_u32(b{i},p->mid.b)}};')
    lines.append('}');return '\n'.join(lines)

def emit_c():
    # Reuse the EXACT final-round arithmetic from the user's uploaded implementation.
    code=r'''
#include "node_native.c"
static inline int finish_exact(State iv,uint32x4_t a,uint32x4_t b,uint32x4_t w0,uint32x4_t w1,uint32x4_t w2,uint32x4_t w3,uint32_t cutoff,State *out){
 uint32x4_t w[4]={w0,w1,w2,w3};
'''
    tail=ORIGINAL['sha_core.c'].split(' // W60 only;',1)[1].split('static inline void digest',1)[0]
    # First part of tail is the rest of a comment, so skip to the W58 declaration.
    code+=' uint32_t w58='+tail.split('uint32_t w58=',1)[1]
    for n in MODES[1:]:
        code+='\n'+emit_batch(n,False)+'\n'+emit_batch(n,True)+'\n'
        code+=f'''
static int scan{n}(const NodePrepared *p,uint32_t start,uint32_t count,const unsigned char *target,uint32_t cutoff,uint32_t *nonce,unsigned char *out,uint64_t *scanned,uint64_t *skipped){{
 uint32_t i=0;
 for(;count-i>={n}u;i+={n}u){{
  State first[{n}],final[{n}];batch_inner{n}(p,start+i,first);
  unsigned mask=batch_outer{n}(p,first,cutoff,final);
  if(!mask){{*skipped+={n};*scanned=(uint64_t)i+{n};continue;}}
  for(unsigned j=0;j<{n};j++){{*scanned=(uint64_t)i+j+1;
   if(!(mask&(1u<<j))){{++*skipped;continue;}}
   unsigned char d[32];digest(final[j],d);
   if(cmp(d,target)<=0){{*nonce=start+i+j;memcpy(out,d,32);return 1;}}
  }}
 }}
 for(;i<count;++i){{State first=node_inner(p,start+i),final;*scanned=(uint64_t)i+1;
  if(!outer_filter(p->iv,first,p->pad,p->len32,cutoff,&final)){{++*skipped;continue;}}
  unsigned char d[32];digest(final,d);if(cmp(d,target)<=0){{*nonce=start+i;memcpy(out,d,32);return 1;}}
 }}return 0;
}}
'''
    code+=r'''
int parallel_scan(const unsigned char *prefix,uint32_t start,uint32_t count,const unsigned char *target,int mode,uint32_t *nonce,unsigned char *out,uint64_t *scanned,uint64_t *skipped){
 if(mode==1)return node_scan(prefix,start,count,target,1,nonce,out,scanned,skipped);
 if(nonce)*nonce=0;if(out)memset(out,0,32);if(scanned)*scanned=0;if(skipped)*skipped=0;
 if(!prefix||!target||!nonce||!out||!scanned||!skipped||!count||(uint64_t)start+count>(UINT64_C(1)<<32)||(mode!=2&&mode!=4&&mode!=8))return -1;
 NodePrepared p=node_prepare(prefix);uint32_t cutoff=le(target+28);
 switch(mode){
 case 2:return scan2(&p,start,count,target,cutoff,nonce,out,scanned,skipped);
 case 4:return scan4(&p,start,count,target,cutoff,nonce,out,scanned,skipped);
 case 8:return scan8(&p,start,count,target,cutoff,nonce,out,scanned,skipped);
 default:return -1;}
}
int parallel_digests(const unsigned char *prefix,uint32_t start,int mode,unsigned char *out){
 if(!prefix||!out||(mode!=1&&mode!=2&&mode!=4&&mode!=8)||(uint64_t)start+mode>(UINT64_C(1)<<32))return -1;
 if(mode==1){node_digest(prefix,start,out);return 0;}
 NodePrepared p=node_prepare(prefix);State first[8],final[8];unsigned mask=0;
 switch(mode){
 case 2:batch_inner2(&p,start,first);mask=batch_outer2(&p,first,UINT32_MAX,final);break;
 case 4:batch_inner4(&p,start,first);mask=batch_outer4(&p,first,UINT32_MAX,final);break;
 case 8:batch_inner8(&p,start,first);mask=batch_outer8(&p,first,UINT32_MAX,final);break;}
 if(mask!=((1u<<mode)-1))return -2;
 for(int j=0;j<mode;j++)digest(final[j],out+32*j);return 0;
}
'''
    return code

def compile_lib(directory):
    root=pathlib.Path(directory)
    for n,s in ORIGINAL.items():(root/n).write_text(s)
    (root/'parallel.c').write_text(emit_c())
    cc=shutil.which('clang') or shutil.which('cc')
    if not cc:raise RuntimeError('C compiler missing. On macOS run xcode-select --install.')
    mac=platform.system()=='Darwin';arm=platform.machine().lower() in ('arm64','aarch64')
    lib=root/('parallel.dylib' if mac else 'parallel.so')
    common=[cc,'-O3','-std=c11','-fPIC','-dynamiclib' if mac else '-shared']
    opts=[['-mcpu=apple-m4'],['-mcpu=apple-m1'],['-march=armv8-a+crypto']] if arm and mac else ([['-march=armv8-a+crypto']] if arm else [[]])
    errors=[]
    for opt in opts:
        flags=common+opt; proc=subprocess.run(flags+[str(root/'parallel.c'),'-o',str(lib)],capture_output=True,text=True)
        if proc.returncode==0:return lib,flags
        errors.append(proc.stderr)
    raise RuntimeError('Compilation failed:\n'+'\n'.join(errors)[-6000:])

class Engine:
    def __init__(self,lib):
        self.lib=C.CDLL(str(lib));self.lib.node_backend.restype=C.c_char_p;self.backend=self.lib.node_backend().decode()
        self.lib.parallel_scan.argtypes=[C.c_char_p,C.c_uint32,C.c_uint32,C.c_char_p,C.c_int,C.POINTER(C.c_uint32),C.c_void_p,C.POINTER(C.c_uint64),C.POINTER(C.c_uint64)]
        self.lib.parallel_scan.restype=C.c_int
        self.lib.parallel_digests.argtypes=[C.c_char_p,C.c_uint32,C.c_int,C.c_void_p];self.lib.parallel_digests.restype=C.c_int
    def scan(self,p,s,c,t,m):
        nonce=C.c_uint32();out=C.create_string_buffer(32);scanned=C.c_uint64();skipped=C.c_uint64()
        ret=self.lib.parallel_scan(p,s,c,t.to_bytes(32,'little'),m,C.byref(nonce),out,C.byref(scanned),C.byref(skipped))
        return ret,nonce.value,out.raw,scanned.value,skipped.value
    def digests(self,p,s,m):
        out=C.create_string_buffer(32*m)
        if self.lib.parallel_digests(p,s,m,out)!=0:raise RuntimeError('Batch digest call failed')
        return [out.raw[32*i:32*(i+1)] for i in range(m)]

def ref(p,n):return hashlib.sha256(hashlib.sha256(p+struct.pack('<I',n)).digest()).digest()
def randbytes(rng,n):return bytes(rng.getrandbits(8) for _ in range(n))
def expect(ds,s,t):
    skipped=0
    for i,d in enumerate(ds):
        v=int.from_bytes(d,'little');skipped+=int(v>>224>t>>224)
        if v<=t:return (1,s+i,d,i+1,skipped)
    return (0,0,bytes(32),len(ds),skipped)

def selftest(e):
    rng=random.Random(1101701);dig={m:0 for m in MODES};scans={m:0 for m in MODES}
    gn=int.from_bytes(GENESIS[-4:],'little')
    assert ref(GENESIS[:76],gn)[::-1].hex()=='000000000019d6689c085ae165831e934ff763ae46a2a6c172b3f1b60a8ce26f'
    for m in MODES:
        cases=[(GENESIS[:76],gn),(GENESIS[:76],0),(GENESIS[:76],U32-m+1)]
        cases += [(randbytes(rng,76),rng.randrange(0,2**32-m+1)) for _ in range(1024//m)]
        for p,s in cases:
            if e.digests(p,s,m)!=[ref(p,s+j) for j in range(m)]:raise RuntimeError(f'Digest mismatch width={m} start={s}')
            dig[m]+=m
    cases=[(GENESIS[:76],gn-3,17),(GENESIS[:76],0,1),(GENESIS[:76],U32,1),(GENESIS[:76],U32-17,18)]
    cases += [(randbytes(rng,76),rng.randrange(0,2**32-80),rng.randrange(1,80)) for _ in range(100)]
    for p,s,c in cases:
        ds=[ref(p,s+j) for j in range(c)];v=min(int.from_bytes(d,'little') for d in ds)
        targets={0,MAX,v,max(0,v-1),min(MAX,v+1),v&~((1<<224)-1),MAX>>4,MAX>>8}
        if p==GENESIS[:76]:targets.add(0xffff<<208)
        for t in targets:
            exp=expect(ds,s,t)
            for m in MODES:
                if e.scan(p,s,c,t,m)!=exp:raise RuntimeError(f'Scan mismatch width={m} start={s} count={c} target={t:x}')
                scans[m]+=1
    lane_cases=0
    for m in MODES[1:]:
        for lane in range(m):
            for _ in range(1000):
                p=randbytes(rng,76);s=rng.randrange(0,2**32-m+1);ds=[ref(p,s+j) for j in range(m)];vs=[int.from_bytes(d,'little') for d in ds]
                if all(vs[j]>vs[lane] for j in range(lane)):
                    for c in {m,lane+1}:
                        if e.scan(p,s,c,vs[lane],m)!=expect(ds[:c],s,vs[lane]):raise RuntimeError('Lane or tail mismatch')
                        scans[m]+=1;lane_cases+=1
                    break
            else:raise RuntimeError('Could not create lane test')
    for m in MODES:
        for s,c in [(0,0),(U32,2)]:
            if e.scan(GENESIS[:76],s,c,0,m)!=(-1,0,bytes(32),0,0):raise RuntimeError('Invalid range not rejected')
    jobs=[(randbytes(rng,76),rng.randrange(0,2**32-512),rng.randrange(31,512),rng.choice(MODES)) for _ in range(32)]
    def check(job):
        p,s,c,m=job;ds=[ref(p,s+j) for j in range(c)];t=MAX>>7
        return e.scan(p,s,c,t,m)==expect(ds,s,t)
    with concurrent.futures.ThreadPoolExecutor(max_workers=8) as ex:
        if not all(ex.map(check,jobs)):raise RuntimeError('Concurrent scan mismatch')
    return {'digest_vectors_per_mode':dig,'scan_cases_per_mode':scans,'explicit_lane_tail_cases':lane_cases,'concurrent_cases':len(jobs),'invalid_range_cases':2*len(MODES)}

def timed(e,ex,jobs,m):
    def worker(job):
        p,s,c=job;got=e.scan(p,s,c,0,m)
        if got[0]!=0 or got[3]!=c:raise RuntimeError('Unexpected hit or incomplete timed scan')
        return got[3]
    start=time.perf_counter();n=sum(ex.map(worker,jobs));dt=time.perf_counter()-start
    return {'hashes':n,'seconds':dt,'hashes_per_second':n/dt}

def benchmark(e,threads,count,rounds,seed):
    rng=random.Random(seed+threads);results=[]
    with concurrent.futures.ThreadPoolExecutor(max_workers=threads) as ex:
        warm=[(randbytes(rng,76),0,min(count,32768)) for _ in range(threads)]
        for m in MODES:timed(e,ex,warm,m)
        order=list(MODES);rng.shuffle(order)
        for r in range(rounds):
            jobs=[(randbytes(rng,76),rng.randrange(0,2**32-count+1),count) for _ in range(threads)]
            seq=order[r%4:]+order[:r%4];values={}
            for m in seq:values[str(m)]=timed(e,ex,jobs,m)
            base=values['1']['hashes_per_second']
            for v in values.values():v['ratio_to_v09']=v['hashes_per_second']/base
            results.append({'round':r+1,'order':seq,'modes':values})
            print(f'  Round {r+1}: '+' | '.join(f'{m}-wide {values[str(m)]["hashes_per_second"]/1e6:.3f} MH/s ({values[str(m)]["ratio_to_v09"]:.4f}x)' for m in MODES),flush=True)
    summaries={str(m):{'median_hashes_per_second':statistics.median(r['modes'][str(m)]['hashes_per_second'] for r in results),'median_paired_ratio':statistics.median(r['modes'][str(m)]['ratio_to_v09'] for r in results),'min_paired_ratio':min(r['modes'][str(m)]['ratio_to_v09'] for r in results),'max_paired_ratio':max(r['modes'][str(m)]['ratio_to_v09'] for r in results)} for m in MODES}
    print('  Median paired: '+' | '.join(f'{m}-wide: {summaries[str(m)]["median_paired_ratio"]:.4f}x' for m in MODES),flush=True)
    return {'threads':threads,'count_per_worker':count,'rounds':results,'unique_timed_candidates':threads*count*rounds,'timed_hash_evaluations_including_replays':threads*count*rounds*len(MODES),'summary':summaries}

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--threads',nargs='+',type=int,default=[1,10]);ap.add_argument('--count',type=int,default=8388608);ap.add_argument('--rounds',type=int,default=4);ap.add_argument('--seed',type=int,default=1101702)
    ap.add_argument('--selftest-only',action='store_true');ap.add_argument('--allow-portable-bench',action='store_true');ap.add_argument('--output-dir',type=pathlib.Path,default=pathlib.Path.home()/'Downloads');args=ap.parse_args()
    if not 1<=args.count<=U32 or not 1<=args.rounds<=64 or not args.threads or any(not 1<=t<=64 for t in args.threads):ap.error('count, rounds or threads out of range')
    print('NeonTide Parallel Nonce Laboratory v1.1 | OFFLINE | no RPC or production changes',flush=True)
    print('Compiling uploaded v0.9 baseline and experimental batch paths...',flush=True)
    with tempfile.TemporaryDirectory(prefix='neontide-parallel-') as tmp:
        lib,flags=compile_lib(tmp);e=Engine(lib)
        print('Backend:',e.backend,flush=True);print('Compiler:', ' '.join(flags),flush=True)
        checks=selftest(e);print('PASS: '+json.dumps(checks),flush=True)
        benches=[];hw=e.backend.startswith('ARM SHA2')
        if not args.selftest_only and (hw or args.allow_portable_bench):
            for t in args.threads:
                print(f'Benchmark: {t} worker(s), {args.count:,} candidates each, {args.rounds} paired rounds',flush=True);benches.append(benchmark(e,t,args.count,args.rounds,args.seed))
        elif not args.selftest_only:print('Portable emulation only: no ARM speed benchmark. Run natively on Apple Silicon.',flush=True)
        report={'version':'1.1','backend':e.backend,'hardware_sha2':hw,'machine':platform.machine(),'os':platform.platform(),'compiler_flags':flags,'source_sha256':{n:hashlib.sha256(s.encode()).hexdigest() for n,s in ORIGINAL.items()},'selftest':checks,'seed':args.seed,'benchmarks':benches,'limitations':['Offline benchmark. No RPC, mining or ASIC changes.','Original uploaded v0.9 exact scan is the width-1 baseline; new widths use the same exact early rejection and complete potential hits.','Timed rounds use fresh prefixes across rounds, but compare modes on identical inputs; replays are not independent hash samples.','No-hit timing measures actual complete candidate counts; a batch may evaluate extra lanes before returning the first hit in nonce order.','Portable emulation cannot establish M4 performance. Native timings vary with concurrent processes, temperature and compiler.','No probability-per-hash advantage or ASIC improvement is established.']}
        args.output_dir.mkdir(parents=True,exist_ok=True);path=args.output_dir/f'neontide-parallel-{datetime.now().strftime("%Y%m%d-%H%M%S")}-{os.getpid()}.json';path.write_text(json.dumps(report,indent=2)+'\n');print('Report:',path,flush=True)

if __name__=='__main__':main()
