/* Hybrid research engine: no RPC or block submission. */
#include <stdint.h>
#include <string.h>
#if defined(__aarch64__) && defined(__ARM_FEATURE_SHA2)
#include <arm_neon.h>
#define HARDWARE 1
#else
#define HARDWARE 0
typedef struct {uint32_t v[4];} uint32x4_t;
static inline uint32x4_t vld1q_u32(const uint32_t *p){return (uint32x4_t){{p[0],p[1],p[2],p[3]}};}
static inline uint32x4_t vaddq_u32(uint32x4_t a,uint32x4_t b){for(int i=0;i<4;i++)a.v[i]+=b.v[i];return a;}
static inline uint32x4_t vdupq_n_u32(uint32_t x){return (uint32x4_t){{x,x,x,x}};}
#define vgetq_lane_u32(a,i) ((a).v[i])
static inline uint32x4_t vsetq_lane_u32(uint32_t x,uint32x4_t a,int i){a.v[i]=x;return a;}
static inline uint32_t rr(uint32_t x,int n){return (x>>n)|(x<<(32-n));}
static inline uint32_t sm0(uint32_t x){return rr(x,7)^rr(x,18)^(x>>3);}
static inline uint32_t sm1(uint32_t x){return rr(x,17)^rr(x,19)^(x>>10);}
static inline uint32x4_t vsha256su0q_u32(uint32x4_t a,uint32x4_t b){uint32x4_t r;for(int i=0;i<4;i++)r.v[i]=a.v[i]+sm0(i==3?b.v[0]:a.v[i+1]);return r;}
static inline uint32x4_t vsha256su1q_u32(uint32x4_t a,uint32x4_t b,uint32x4_t c){for(int i=0;i<4;i++)a.v[i]+=(i==0?b.v[1]:i==1?b.v[2]:i==2?b.v[3]:c.v[0])+sm1(i<2?c.v[i+2]:a.v[i-2]);return a;}
static inline void step4(uint32x4_t *a,uint32x4_t *b,uint32x4_t kw){for(int i=0;i<4;i++){uint32_t A=a->v[0],B=a->v[1],C=a->v[2],D=a->v[3],E=b->v[0],F=b->v[1],G=b->v[2],H=b->v[3];uint32_t t1=H+(rr(E,6)^rr(E,11)^rr(E,25))+(G^(E&(F^G)))+kw.v[i];uint32_t t2=(rr(A,2)^rr(A,13)^rr(A,22))+((A&B)|(C&(A|B)));*a=(uint32x4_t){{t1+t2,A,B,C}};*b=(uint32x4_t){{D+t1,E,F,G}};}}
static inline uint32x4_t vsha256hq_u32(uint32x4_t a,uint32x4_t b,uint32x4_t kw){step4(&a,&b,kw);return a;}
static inline uint32x4_t vsha256h2q_u32(uint32x4_t b,uint32x4_t a,uint32x4_t kw){step4(&a,&b,kw);return b;}
#endif
static inline uint32_t rot(uint32_t x,int n){return (x>>n)|(x<<(32-n));}
static inline uint32_t be(const unsigned char *p){return ((uint32_t)p[0]<<24)|((uint32_t)p[1]<<16)|((uint32_t)p[2]<<8)|p[3];}
static inline uint32_t le(const unsigned char *p){return __builtin_bswap32(be(p));}
static inline void putbe(unsigned char *p,uint32_t x){for(int i=0;i<4;i++)p[i]=(unsigned char)(x>>(24-8*i));}
static const uint32_t K[64]={
0x428a2f98,0x71374491,0xb5c0fbcf,0xe9b5dba5,0x3956c25b,0x59f111f1,0x923f82a4,0xab1c5ed5,
0xd807aa98,0x12835b01,0x243185be,0x550c7dc3,0x72be5d74,0x80deb1fe,0x9bdc06a7,0xc19bf174,
0xe49b69c1,0xefbe4786,0x0fc19dc6,0x240ca1cc,0x2de92c6f,0x4a7484aa,0x5cb0a9dc,0x76f988da,
0x983e5152,0xa831c66d,0xb00327c8,0xbf597fc7,0xc6e00bf3,0xd5a79147,0x06ca6351,0x14292967,
0x27b70a85,0x2e1b2138,0x4d2c6dfc,0x53380d13,0x650a7354,0x766a0abb,0x81c2c92e,0x92722c85,
0xa2bfe8a1,0xa81a664b,0xc24b8b70,0xc76c51a3,0xd192e819,0xd6990624,0xf40e3585,0x106aa070,
0x19a4c116,0x1e376c08,0x2748774c,0x34b0bcb5,0x391c0cb3,0x4ed8aa4a,0x5b9cca4f,0x682e6ff3,
0x748f82ee,0x78a5636f,0x84c87814,0x8cc70208,0x90befffa,0xa4506ceb,0xbef9a3f7,0xc67178f2};
typedef struct {uint32x4_t a,b;} State;
static inline State initial(void){const uint32_t iv[8]={0x6a09e667,0xbb67ae85,0x3c6ef372,0xa54ff53a,0x510e527f,0x9b05688c,0x1f83d9ab,0x5be0cd19};return (State){vld1q_u32(iv),vld1q_u32(iv+4)};}
static inline uint32x4_t loadbe(const unsigned char *p){
#if HARDWARE
 return vreinterpretq_u32_u8(vrev32q_u8(vld1q_u8(p)));
#else
 uint32_t a[4]={be(p),be(p+4),be(p+8),be(p+12)};return vld1q_u32(a);
#endif
}
static inline State compress(State s,uint32x4_t w0,uint32x4_t w1,uint32x4_t w2,uint32x4_t w3){
 uint32x4_t a=s.a,b=s.b,w[4]={w0,w1,w2,w3};
 for(int i=0;i<16;i++){
  int j=i&3;
  if(i>=4) w[j]=vsha256su1q_u32(vsha256su0q_u32(w[j],w[(j+1)&3]),w[(j+2)&3],w[(j+3)&3]);
  uint32x4_t wk=vaddq_u32(w[j],vld1q_u32(K+4*i)),old=a;
  a=vsha256hq_u32(a,b,wk); b=vsha256h2q_u32(b,old,wk);
 }
 return (State){vaddq_u32(a,s.a),vaddq_u32(b,s.b)};
}

/* Outer SHA: 60 rounds in hardware; calculate only e61 to get exact final h64.
   On possible hits or minimum ties, complete the final hardware group. */
static inline int outer_filter(State iv, State first, uint32x4_t pad, uint32x4_t len, uint32_t cutoff, State *out){
 uint32x4_t a=iv.a,b=iv.b,w[4]={first.a,first.b,pad,len};
 for(int i=0;i<15;i++){
   int j=i&3;
   if(i>=4)w[j]=vsha256su1q_u32(vsha256su0q_u32(w[j],w[(j+1)&3]),w[(j+2)&3],w[(j+3)&3]);
   uint32x4_t kw=vaddq_u32(w[j],vld1q_u32(K+4*i)),old=a;
   a=vsha256hq_u32(a,b,kw);b=vsha256h2q_u32(b,old,kw);
 }
 // W60 only; avoids computing W61..63 on rejected candidates.
 uint32_t w58=vgetq_lane_u32(w[2],2),w53=vgetq_lane_u32(w[1],1),w45=vgetq_lane_u32(w[3],1),w44=vgetq_lane_u32(w[3],0);
 uint32_t w60=(rot(w58,17)^rot(w58,19)^(w58>>10))+w53+(rot(w45,7)^rot(w45,18)^(w45>>3))+w44;
 uint32_t e=vgetq_lane_u32(b,0),f=vgetq_lane_u32(b,1),g=vgetq_lane_u32(b,2),h=vgetq_lane_u32(b,3),d=vgetq_lane_u32(a,3);
 uint32_t e61=d+h+(rot(e,6)^rot(e,11)^rot(e,25))+(g^(e&(f^g)))+K[60]+w60;
 uint32_t hi=__builtin_bswap32(vgetq_lane_u32(iv.b,3)+e61);
 if(hi>cutoff)return 0;
 w[3]=vsha256su1q_u32(vsha256su0q_u32(w[3],w[0]),w[1],w[2]);
 uint32x4_t kw=vaddq_u32(w[3],vld1q_u32(K+60)),old=a;
 a=vsha256hq_u32(a,b,kw);b=vsha256h2q_u32(b,old,kw);
 *out=(State){vaddq_u32(a,iv.a),vaddq_u32(b,iv.b)};return 1;
}
static inline void digest(State s,unsigned char *d){
#if HARDWARE
 vst1q_u8(d,vrev32q_u8(vreinterpretq_u8_u32(s.a)));vst1q_u8(d+16,vrev32q_u8(vreinterpretq_u8_u32(s.b)));
#else
 for(int i=0;i<4;i++){putbe(d+4*i,s.a.v[i]);putbe(d+16+4*i,s.b.v[i]);}
#endif
}
static inline int cmp(const unsigned char *a,const unsigned char *b){for(int i=31;i>=0;i--)if(a[i]!=b[i])return a[i]<b[i]?-1:1;return 0;}
const char *backend(void){return HARDWARE?"ARM SHA2 + exact high-word filter":"portable four-round emulation (NOT ARM speed)";}
uint32_t scan_hybrid(const unsigned char *prefix,uint32_t start,uint32_t count,const unsigned char *target,unsigned char *best,uint32_t *bestnonce,uint64_t *skipped){
 State iv=initial(),mid=compress(iv,loadbe(prefix),loadbe(prefix+16),loadbe(prefix+32),loadbe(prefix+48));
 unsigned char tail[16]={0};memcpy(tail,prefix+64,12);uint32x4_t fixed=loadbe(tail),z=vdupq_n_u32(0),pad=vsetq_lane_u32(0x80000000,z,0),len80=vsetq_lane_u32(640,z,3),len32=vsetq_lane_u32(256,z,3);
 uint32_t thi=le(target+28),bhi=UINT32_MAX;*skipped=0;memset(best,255,32);*bestnonce=start;
 for(uint32_t i=0;i<count;i++){
  uint32_t n=start+i;State first=compress(mid,vsetq_lane_u32(__builtin_bswap32(n),fixed,3),pad,z,len80),final;
  uint32_t cutoff=thi>bhi?thi:bhi;
  if(!outer_filter(iv,first,pad,len32,cutoff,&final)){++*skipped;continue;}
  unsigned char d[32];digest(final,d);
  if(i==0||cmp(d,best)<0){memcpy(best,d,32);*bestnonce=n;bhi=le(d+28);}
  if(cmp(d,target)<=0)return i+1;
 }
 return count;
}
