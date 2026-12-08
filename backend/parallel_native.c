
#include "node_native.c"
static inline int finish_exact(State iv,uint32x4_t a,uint32x4_t b,uint32x4_t w0,uint32x4_t w1,uint32x4_t w2,uint32x4_t w3,uint32_t cutoff,State *out){
 uint32x4_t w[4]={w0,w1,w2,w3};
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

static inline void batch_inner2(const NodePrepared *p,uint32_t start,State *result) {
uint32x4_t a0=p->mid.a,b0=p->mid.b;
uint32x4_t w0_0=vsetq_lane_u32(__builtin_bswap32(start+0u),p->fixed,3);
uint32x4_t w0_1=p->pad;
uint32x4_t w0_2=p->zero;
uint32x4_t w0_3=p->len80;
uint32x4_t a1=p->mid.a,b1=p->mid.b;
uint32x4_t w1_0=vsetq_lane_u32(__builtin_bswap32(start+1u),p->fixed,3);
uint32x4_t w1_1=p->pad;
uint32x4_t w1_2=p->zero;
uint32x4_t w1_3=p->len80;
{
uint32x4_t k=vld1q_u32(K+0);
uint32x4_t kw0=vaddq_u32(w0_0,k),old0=a0;
uint32x4_t kw1=vaddq_u32(w1_0,k),old1=a1;
a0=vsha256hq_u32(a0,b0,kw0);
a1=vsha256hq_u32(a1,b1,kw1);
b0=vsha256h2q_u32(b0,old0,kw0);
b1=vsha256h2q_u32(b1,old1,kw1);
}
{
uint32x4_t k=vld1q_u32(K+4);
uint32x4_t kw0=vaddq_u32(w0_1,k),old0=a0;
uint32x4_t kw1=vaddq_u32(w1_1,k),old1=a1;
a0=vsha256hq_u32(a0,b0,kw0);
a1=vsha256hq_u32(a1,b1,kw1);
b0=vsha256h2q_u32(b0,old0,kw0);
b1=vsha256h2q_u32(b1,old1,kw1);
}
{
uint32x4_t k=vld1q_u32(K+8);
uint32x4_t kw0=vaddq_u32(w0_2,k),old0=a0;
uint32x4_t kw1=vaddq_u32(w1_2,k),old1=a1;
a0=vsha256hq_u32(a0,b0,kw0);
a1=vsha256hq_u32(a1,b1,kw1);
b0=vsha256h2q_u32(b0,old0,kw0);
b1=vsha256h2q_u32(b1,old1,kw1);
}
{
uint32x4_t k=vld1q_u32(K+12);
uint32x4_t kw0=vaddq_u32(w0_3,k),old0=a0;
uint32x4_t kw1=vaddq_u32(w1_3,k),old1=a1;
a0=vsha256hq_u32(a0,b0,kw0);
a1=vsha256hq_u32(a1,b1,kw1);
b0=vsha256h2q_u32(b0,old0,kw0);
b1=vsha256h2q_u32(b1,old1,kw1);
}
{
uint32x4_t k=vld1q_u32(K+16);
w0_0=vsha256su1q_u32(vsha256su0q_u32(w0_0,w0_1),w0_2,w0_3);
uint32x4_t kw0=vaddq_u32(w0_0,k),old0=a0;
w1_0=vsha256su1q_u32(vsha256su0q_u32(w1_0,w1_1),w1_2,w1_3);
uint32x4_t kw1=vaddq_u32(w1_0,k),old1=a1;
a0=vsha256hq_u32(a0,b0,kw0);
a1=vsha256hq_u32(a1,b1,kw1);
b0=vsha256h2q_u32(b0,old0,kw0);
b1=vsha256h2q_u32(b1,old1,kw1);
}
{
uint32x4_t k=vld1q_u32(K+20);
w0_1=vsha256su1q_u32(vsha256su0q_u32(w0_1,w0_2),w0_3,w0_0);
uint32x4_t kw0=vaddq_u32(w0_1,k),old0=a0;
w1_1=vsha256su1q_u32(vsha256su0q_u32(w1_1,w1_2),w1_3,w1_0);
uint32x4_t kw1=vaddq_u32(w1_1,k),old1=a1;
a0=vsha256hq_u32(a0,b0,kw0);
a1=vsha256hq_u32(a1,b1,kw1);
b0=vsha256h2q_u32(b0,old0,kw0);
b1=vsha256h2q_u32(b1,old1,kw1);
}
{
uint32x4_t k=vld1q_u32(K+24);
w0_2=vsha256su1q_u32(vsha256su0q_u32(w0_2,w0_3),w0_0,w0_1);
uint32x4_t kw0=vaddq_u32(w0_2,k),old0=a0;
w1_2=vsha256su1q_u32(vsha256su0q_u32(w1_2,w1_3),w1_0,w1_1);
uint32x4_t kw1=vaddq_u32(w1_2,k),old1=a1;
a0=vsha256hq_u32(a0,b0,kw0);
a1=vsha256hq_u32(a1,b1,kw1);
b0=vsha256h2q_u32(b0,old0,kw0);
b1=vsha256h2q_u32(b1,old1,kw1);
}
{
uint32x4_t k=vld1q_u32(K+28);
w0_3=vsha256su1q_u32(vsha256su0q_u32(w0_3,w0_0),w0_1,w0_2);
uint32x4_t kw0=vaddq_u32(w0_3,k),old0=a0;
w1_3=vsha256su1q_u32(vsha256su0q_u32(w1_3,w1_0),w1_1,w1_2);
uint32x4_t kw1=vaddq_u32(w1_3,k),old1=a1;
a0=vsha256hq_u32(a0,b0,kw0);
a1=vsha256hq_u32(a1,b1,kw1);
b0=vsha256h2q_u32(b0,old0,kw0);
b1=vsha256h2q_u32(b1,old1,kw1);
}
{
uint32x4_t k=vld1q_u32(K+32);
w0_0=vsha256su1q_u32(vsha256su0q_u32(w0_0,w0_1),w0_2,w0_3);
uint32x4_t kw0=vaddq_u32(w0_0,k),old0=a0;
w1_0=vsha256su1q_u32(vsha256su0q_u32(w1_0,w1_1),w1_2,w1_3);
uint32x4_t kw1=vaddq_u32(w1_0,k),old1=a1;
a0=vsha256hq_u32(a0,b0,kw0);
a1=vsha256hq_u32(a1,b1,kw1);
b0=vsha256h2q_u32(b0,old0,kw0);
b1=vsha256h2q_u32(b1,old1,kw1);
}
{
uint32x4_t k=vld1q_u32(K+36);
w0_1=vsha256su1q_u32(vsha256su0q_u32(w0_1,w0_2),w0_3,w0_0);
uint32x4_t kw0=vaddq_u32(w0_1,k),old0=a0;
w1_1=vsha256su1q_u32(vsha256su0q_u32(w1_1,w1_2),w1_3,w1_0);
uint32x4_t kw1=vaddq_u32(w1_1,k),old1=a1;
a0=vsha256hq_u32(a0,b0,kw0);
a1=vsha256hq_u32(a1,b1,kw1);
b0=vsha256h2q_u32(b0,old0,kw0);
b1=vsha256h2q_u32(b1,old1,kw1);
}
{
uint32x4_t k=vld1q_u32(K+40);
w0_2=vsha256su1q_u32(vsha256su0q_u32(w0_2,w0_3),w0_0,w0_1);
uint32x4_t kw0=vaddq_u32(w0_2,k),old0=a0;
w1_2=vsha256su1q_u32(vsha256su0q_u32(w1_2,w1_3),w1_0,w1_1);
uint32x4_t kw1=vaddq_u32(w1_2,k),old1=a1;
a0=vsha256hq_u32(a0,b0,kw0);
a1=vsha256hq_u32(a1,b1,kw1);
b0=vsha256h2q_u32(b0,old0,kw0);
b1=vsha256h2q_u32(b1,old1,kw1);
}
{
uint32x4_t k=vld1q_u32(K+44);
w0_3=vsha256su1q_u32(vsha256su0q_u32(w0_3,w0_0),w0_1,w0_2);
uint32x4_t kw0=vaddq_u32(w0_3,k),old0=a0;
w1_3=vsha256su1q_u32(vsha256su0q_u32(w1_3,w1_0),w1_1,w1_2);
uint32x4_t kw1=vaddq_u32(w1_3,k),old1=a1;
a0=vsha256hq_u32(a0,b0,kw0);
a1=vsha256hq_u32(a1,b1,kw1);
b0=vsha256h2q_u32(b0,old0,kw0);
b1=vsha256h2q_u32(b1,old1,kw1);
}
{
uint32x4_t k=vld1q_u32(K+48);
w0_0=vsha256su1q_u32(vsha256su0q_u32(w0_0,w0_1),w0_2,w0_3);
uint32x4_t kw0=vaddq_u32(w0_0,k),old0=a0;
w1_0=vsha256su1q_u32(vsha256su0q_u32(w1_0,w1_1),w1_2,w1_3);
uint32x4_t kw1=vaddq_u32(w1_0,k),old1=a1;
a0=vsha256hq_u32(a0,b0,kw0);
a1=vsha256hq_u32(a1,b1,kw1);
b0=vsha256h2q_u32(b0,old0,kw0);
b1=vsha256h2q_u32(b1,old1,kw1);
}
{
uint32x4_t k=vld1q_u32(K+52);
w0_1=vsha256su1q_u32(vsha256su0q_u32(w0_1,w0_2),w0_3,w0_0);
uint32x4_t kw0=vaddq_u32(w0_1,k),old0=a0;
w1_1=vsha256su1q_u32(vsha256su0q_u32(w1_1,w1_2),w1_3,w1_0);
uint32x4_t kw1=vaddq_u32(w1_1,k),old1=a1;
a0=vsha256hq_u32(a0,b0,kw0);
a1=vsha256hq_u32(a1,b1,kw1);
b0=vsha256h2q_u32(b0,old0,kw0);
b1=vsha256h2q_u32(b1,old1,kw1);
}
{
uint32x4_t k=vld1q_u32(K+56);
w0_2=vsha256su1q_u32(vsha256su0q_u32(w0_2,w0_3),w0_0,w0_1);
uint32x4_t kw0=vaddq_u32(w0_2,k),old0=a0;
w1_2=vsha256su1q_u32(vsha256su0q_u32(w1_2,w1_3),w1_0,w1_1);
uint32x4_t kw1=vaddq_u32(w1_2,k),old1=a1;
a0=vsha256hq_u32(a0,b0,kw0);
a1=vsha256hq_u32(a1,b1,kw1);
b0=vsha256h2q_u32(b0,old0,kw0);
b1=vsha256h2q_u32(b1,old1,kw1);
}
{
uint32x4_t k=vld1q_u32(K+60);
w0_3=vsha256su1q_u32(vsha256su0q_u32(w0_3,w0_0),w0_1,w0_2);
uint32x4_t kw0=vaddq_u32(w0_3,k),old0=a0;
w1_3=vsha256su1q_u32(vsha256su0q_u32(w1_3,w1_0),w1_1,w1_2);
uint32x4_t kw1=vaddq_u32(w1_3,k),old1=a1;
a0=vsha256hq_u32(a0,b0,kw0);
a1=vsha256hq_u32(a1,b1,kw1);
b0=vsha256h2q_u32(b0,old0,kw0);
b1=vsha256h2q_u32(b1,old1,kw1);
}
result[0]=(State){vaddq_u32(a0,p->mid.a),vaddq_u32(b0,p->mid.b)};
result[1]=(State){vaddq_u32(a1,p->mid.a),vaddq_u32(b1,p->mid.b)};
}
static inline unsigned batch_outer2(const NodePrepared *p,const State *first,uint32_t cutoff,State *result) {
uint32x4_t a0=p->iv.a,b0=p->iv.b;
uint32x4_t w0_0=first[0].a;
uint32x4_t w0_1=first[0].b;
uint32x4_t w0_2=p->pad;
uint32x4_t w0_3=p->len32;
uint32x4_t a1=p->iv.a,b1=p->iv.b;
uint32x4_t w1_0=first[1].a;
uint32x4_t w1_1=first[1].b;
uint32x4_t w1_2=p->pad;
uint32x4_t w1_3=p->len32;
{
uint32x4_t k=vld1q_u32(K+0);
uint32x4_t kw0=vaddq_u32(w0_0,k),old0=a0;
uint32x4_t kw1=vaddq_u32(w1_0,k),old1=a1;
a0=vsha256hq_u32(a0,b0,kw0);
a1=vsha256hq_u32(a1,b1,kw1);
b0=vsha256h2q_u32(b0,old0,kw0);
b1=vsha256h2q_u32(b1,old1,kw1);
}
{
uint32x4_t k=vld1q_u32(K+4);
uint32x4_t kw0=vaddq_u32(w0_1,k),old0=a0;
uint32x4_t kw1=vaddq_u32(w1_1,k),old1=a1;
a0=vsha256hq_u32(a0,b0,kw0);
a1=vsha256hq_u32(a1,b1,kw1);
b0=vsha256h2q_u32(b0,old0,kw0);
b1=vsha256h2q_u32(b1,old1,kw1);
}
{
uint32x4_t k=vld1q_u32(K+8);
uint32x4_t kw0=vaddq_u32(w0_2,k),old0=a0;
uint32x4_t kw1=vaddq_u32(w1_2,k),old1=a1;
a0=vsha256hq_u32(a0,b0,kw0);
a1=vsha256hq_u32(a1,b1,kw1);
b0=vsha256h2q_u32(b0,old0,kw0);
b1=vsha256h2q_u32(b1,old1,kw1);
}
{
uint32x4_t k=vld1q_u32(K+12);
uint32x4_t kw0=vaddq_u32(w0_3,k),old0=a0;
uint32x4_t kw1=vaddq_u32(w1_3,k),old1=a1;
a0=vsha256hq_u32(a0,b0,kw0);
a1=vsha256hq_u32(a1,b1,kw1);
b0=vsha256h2q_u32(b0,old0,kw0);
b1=vsha256h2q_u32(b1,old1,kw1);
}
{
uint32x4_t k=vld1q_u32(K+16);
w0_0=vsha256su1q_u32(vsha256su0q_u32(w0_0,w0_1),w0_2,w0_3);
uint32x4_t kw0=vaddq_u32(w0_0,k),old0=a0;
w1_0=vsha256su1q_u32(vsha256su0q_u32(w1_0,w1_1),w1_2,w1_3);
uint32x4_t kw1=vaddq_u32(w1_0,k),old1=a1;
a0=vsha256hq_u32(a0,b0,kw0);
a1=vsha256hq_u32(a1,b1,kw1);
b0=vsha256h2q_u32(b0,old0,kw0);
b1=vsha256h2q_u32(b1,old1,kw1);
}
{
uint32x4_t k=vld1q_u32(K+20);
w0_1=vsha256su1q_u32(vsha256su0q_u32(w0_1,w0_2),w0_3,w0_0);
uint32x4_t kw0=vaddq_u32(w0_1,k),old0=a0;
w1_1=vsha256su1q_u32(vsha256su0q_u32(w1_1,w1_2),w1_3,w1_0);
uint32x4_t kw1=vaddq_u32(w1_1,k),old1=a1;
a0=vsha256hq_u32(a0,b0,kw0);
a1=vsha256hq_u32(a1,b1,kw1);
b0=vsha256h2q_u32(b0,old0,kw0);
b1=vsha256h2q_u32(b1,old1,kw1);
}
{
uint32x4_t k=vld1q_u32(K+24);
w0_2=vsha256su1q_u32(vsha256su0q_u32(w0_2,w0_3),w0_0,w0_1);
uint32x4_t kw0=vaddq_u32(w0_2,k),old0=a0;
w1_2=vsha256su1q_u32(vsha256su0q_u32(w1_2,w1_3),w1_0,w1_1);
uint32x4_t kw1=vaddq_u32(w1_2,k),old1=a1;
a0=vsha256hq_u32(a0,b0,kw0);
a1=vsha256hq_u32(a1,b1,kw1);
b0=vsha256h2q_u32(b0,old0,kw0);
b1=vsha256h2q_u32(b1,old1,kw1);
}
{
uint32x4_t k=vld1q_u32(K+28);
w0_3=vsha256su1q_u32(vsha256su0q_u32(w0_3,w0_0),w0_1,w0_2);
uint32x4_t kw0=vaddq_u32(w0_3,k),old0=a0;
w1_3=vsha256su1q_u32(vsha256su0q_u32(w1_3,w1_0),w1_1,w1_2);
uint32x4_t kw1=vaddq_u32(w1_3,k),old1=a1;
a0=vsha256hq_u32(a0,b0,kw0);
a1=vsha256hq_u32(a1,b1,kw1);
b0=vsha256h2q_u32(b0,old0,kw0);
b1=vsha256h2q_u32(b1,old1,kw1);
}
{
uint32x4_t k=vld1q_u32(K+32);
w0_0=vsha256su1q_u32(vsha256su0q_u32(w0_0,w0_1),w0_2,w0_3);
uint32x4_t kw0=vaddq_u32(w0_0,k),old0=a0;
w1_0=vsha256su1q_u32(vsha256su0q_u32(w1_0,w1_1),w1_2,w1_3);
uint32x4_t kw1=vaddq_u32(w1_0,k),old1=a1;
a0=vsha256hq_u32(a0,b0,kw0);
a1=vsha256hq_u32(a1,b1,kw1);
b0=vsha256h2q_u32(b0,old0,kw0);
b1=vsha256h2q_u32(b1,old1,kw1);
}
{
uint32x4_t k=vld1q_u32(K+36);
w0_1=vsha256su1q_u32(vsha256su0q_u32(w0_1,w0_2),w0_3,w0_0);
uint32x4_t kw0=vaddq_u32(w0_1,k),old0=a0;
w1_1=vsha256su1q_u32(vsha256su0q_u32(w1_1,w1_2),w1_3,w1_0);
uint32x4_t kw1=vaddq_u32(w1_1,k),old1=a1;
a0=vsha256hq_u32(a0,b0,kw0);
a1=vsha256hq_u32(a1,b1,kw1);
b0=vsha256h2q_u32(b0,old0,kw0);
b1=vsha256h2q_u32(b1,old1,kw1);
}
{
uint32x4_t k=vld1q_u32(K+40);
w0_2=vsha256su1q_u32(vsha256su0q_u32(w0_2,w0_3),w0_0,w0_1);
uint32x4_t kw0=vaddq_u32(w0_2,k),old0=a0;
w1_2=vsha256su1q_u32(vsha256su0q_u32(w1_2,w1_3),w1_0,w1_1);
uint32x4_t kw1=vaddq_u32(w1_2,k),old1=a1;
a0=vsha256hq_u32(a0,b0,kw0);
a1=vsha256hq_u32(a1,b1,kw1);
b0=vsha256h2q_u32(b0,old0,kw0);
b1=vsha256h2q_u32(b1,old1,kw1);
}
{
uint32x4_t k=vld1q_u32(K+44);
w0_3=vsha256su1q_u32(vsha256su0q_u32(w0_3,w0_0),w0_1,w0_2);
uint32x4_t kw0=vaddq_u32(w0_3,k),old0=a0;
w1_3=vsha256su1q_u32(vsha256su0q_u32(w1_3,w1_0),w1_1,w1_2);
uint32x4_t kw1=vaddq_u32(w1_3,k),old1=a1;
a0=vsha256hq_u32(a0,b0,kw0);
a1=vsha256hq_u32(a1,b1,kw1);
b0=vsha256h2q_u32(b0,old0,kw0);
b1=vsha256h2q_u32(b1,old1,kw1);
}
{
uint32x4_t k=vld1q_u32(K+48);
w0_0=vsha256su1q_u32(vsha256su0q_u32(w0_0,w0_1),w0_2,w0_3);
uint32x4_t kw0=vaddq_u32(w0_0,k),old0=a0;
w1_0=vsha256su1q_u32(vsha256su0q_u32(w1_0,w1_1),w1_2,w1_3);
uint32x4_t kw1=vaddq_u32(w1_0,k),old1=a1;
a0=vsha256hq_u32(a0,b0,kw0);
a1=vsha256hq_u32(a1,b1,kw1);
b0=vsha256h2q_u32(b0,old0,kw0);
b1=vsha256h2q_u32(b1,old1,kw1);
}
{
uint32x4_t k=vld1q_u32(K+52);
w0_1=vsha256su1q_u32(vsha256su0q_u32(w0_1,w0_2),w0_3,w0_0);
uint32x4_t kw0=vaddq_u32(w0_1,k),old0=a0;
w1_1=vsha256su1q_u32(vsha256su0q_u32(w1_1,w1_2),w1_3,w1_0);
uint32x4_t kw1=vaddq_u32(w1_1,k),old1=a1;
a0=vsha256hq_u32(a0,b0,kw0);
a1=vsha256hq_u32(a1,b1,kw1);
b0=vsha256h2q_u32(b0,old0,kw0);
b1=vsha256h2q_u32(b1,old1,kw1);
}
{
uint32x4_t k=vld1q_u32(K+56);
w0_2=vsha256su1q_u32(vsha256su0q_u32(w0_2,w0_3),w0_0,w0_1);
uint32x4_t kw0=vaddq_u32(w0_2,k),old0=a0;
w1_2=vsha256su1q_u32(vsha256su0q_u32(w1_2,w1_3),w1_0,w1_1);
uint32x4_t kw1=vaddq_u32(w1_2,k),old1=a1;
a0=vsha256hq_u32(a0,b0,kw0);
a1=vsha256hq_u32(a1,b1,kw1);
b0=vsha256h2q_u32(b0,old0,kw0);
b1=vsha256h2q_u32(b1,old1,kw1);
}
unsigned mask=0;
if(finish_exact(p->iv,a0,b0,w0_0,w0_1,w0_2,w0_3,cutoff,&result[0]))mask|=1u<<0;
if(finish_exact(p->iv,a1,b1,w1_0,w1_1,w1_2,w1_3,cutoff,&result[1]))mask|=1u<<1;
return mask;
}

static int scan2(const NodePrepared *p,uint32_t start,uint32_t count,const unsigned char *target,uint32_t cutoff,uint32_t *nonce,unsigned char *out,uint64_t *scanned,uint64_t *skipped){
 uint32_t i=0;
 for(;count-i>=2u;i+=2u){
  State first[2],final[2];batch_inner2(p,start+i,first);
  unsigned mask=batch_outer2(p,first,cutoff,final);
  if(!mask){*skipped+=2;*scanned=(uint64_t)i+2;continue;}
  for(unsigned j=0;j<2;j++){*scanned=(uint64_t)i+j+1;
   if(!(mask&(1u<<j))){++*skipped;continue;}
   unsigned char d[32];digest(final[j],d);
   if(cmp(d,target)<=0){*nonce=start+i+j;memcpy(out,d,32);return 1;}
  }
 }
 for(;i<count;++i){State first=node_inner(p,start+i),final;*scanned=(uint64_t)i+1;
  if(!outer_filter(p->iv,first,p->pad,p->len32,cutoff,&final)){++*skipped;continue;}
  unsigned char d[32];digest(final,d);if(cmp(d,target)<=0){*nonce=start+i;memcpy(out,d,32);return 1;}
 }return 0;
}

static inline void batch_inner4(const NodePrepared *p,uint32_t start,State *result) {
uint32x4_t a0=p->mid.a,b0=p->mid.b;
uint32x4_t w0_0=vsetq_lane_u32(__builtin_bswap32(start+0u),p->fixed,3);
uint32x4_t w0_1=p->pad;
uint32x4_t w0_2=p->zero;
uint32x4_t w0_3=p->len80;
uint32x4_t a1=p->mid.a,b1=p->mid.b;
uint32x4_t w1_0=vsetq_lane_u32(__builtin_bswap32(start+1u),p->fixed,3);
uint32x4_t w1_1=p->pad;
uint32x4_t w1_2=p->zero;
uint32x4_t w1_3=p->len80;
uint32x4_t a2=p->mid.a,b2=p->mid.b;
uint32x4_t w2_0=vsetq_lane_u32(__builtin_bswap32(start+2u),p->fixed,3);
uint32x4_t w2_1=p->pad;
uint32x4_t w2_2=p->zero;
uint32x4_t w2_3=p->len80;
uint32x4_t a3=p->mid.a,b3=p->mid.b;
uint32x4_t w3_0=vsetq_lane_u32(__builtin_bswap32(start+3u),p->fixed,3);
uint32x4_t w3_1=p->pad;
uint32x4_t w3_2=p->zero;
uint32x4_t w3_3=p->len80;
{
uint32x4_t k=vld1q_u32(K+0);
uint32x4_t kw0=vaddq_u32(w0_0,k),old0=a0;
uint32x4_t kw1=vaddq_u32(w1_0,k),old1=a1;
uint32x4_t kw2=vaddq_u32(w2_0,k),old2=a2;
uint32x4_t kw3=vaddq_u32(w3_0,k),old3=a3;
a0=vsha256hq_u32(a0,b0,kw0);
a1=vsha256hq_u32(a1,b1,kw1);
a2=vsha256hq_u32(a2,b2,kw2);
a3=vsha256hq_u32(a3,b3,kw3);
b0=vsha256h2q_u32(b0,old0,kw0);
b1=vsha256h2q_u32(b1,old1,kw1);
b2=vsha256h2q_u32(b2,old2,kw2);
b3=vsha256h2q_u32(b3,old3,kw3);
}
{
uint32x4_t k=vld1q_u32(K+4);
uint32x4_t kw0=vaddq_u32(w0_1,k),old0=a0;
uint32x4_t kw1=vaddq_u32(w1_1,k),old1=a1;
uint32x4_t kw2=vaddq_u32(w2_1,k),old2=a2;
uint32x4_t kw3=vaddq_u32(w3_1,k),old3=a3;
a0=vsha256hq_u32(a0,b0,kw0);
a1=vsha256hq_u32(a1,b1,kw1);
a2=vsha256hq_u32(a2,b2,kw2);
a3=vsha256hq_u32(a3,b3,kw3);
b0=vsha256h2q_u32(b0,old0,kw0);
b1=vsha256h2q_u32(b1,old1,kw1);
b2=vsha256h2q_u32(b2,old2,kw2);
b3=vsha256h2q_u32(b3,old3,kw3);
}
{
uint32x4_t k=vld1q_u32(K+8);
uint32x4_t kw0=vaddq_u32(w0_2,k),old0=a0;
uint32x4_t kw1=vaddq_u32(w1_2,k),old1=a1;
uint32x4_t kw2=vaddq_u32(w2_2,k),old2=a2;
uint32x4_t kw3=vaddq_u32(w3_2,k),old3=a3;
a0=vsha256hq_u32(a0,b0,kw0);
a1=vsha256hq_u32(a1,b1,kw1);
a2=vsha256hq_u32(a2,b2,kw2);
a3=vsha256hq_u32(a3,b3,kw3);
b0=vsha256h2q_u32(b0,old0,kw0);
b1=vsha256h2q_u32(b1,old1,kw1);
b2=vsha256h2q_u32(b2,old2,kw2);
b3=vsha256h2q_u32(b3,old3,kw3);
}
{
uint32x4_t k=vld1q_u32(K+12);
uint32x4_t kw0=vaddq_u32(w0_3,k),old0=a0;
uint32x4_t kw1=vaddq_u32(w1_3,k),old1=a1;
uint32x4_t kw2=vaddq_u32(w2_3,k),old2=a2;
uint32x4_t kw3=vaddq_u32(w3_3,k),old3=a3;
a0=vsha256hq_u32(a0,b0,kw0);
a1=vsha256hq_u32(a1,b1,kw1);
a2=vsha256hq_u32(a2,b2,kw2);
a3=vsha256hq_u32(a3,b3,kw3);
b0=vsha256h2q_u32(b0,old0,kw0);
b1=vsha256h2q_u32(b1,old1,kw1);
b2=vsha256h2q_u32(b2,old2,kw2);
b3=vsha256h2q_u32(b3,old3,kw3);
}
{
uint32x4_t k=vld1q_u32(K+16);
w0_0=vsha256su1q_u32(vsha256su0q_u32(w0_0,w0_1),w0_2,w0_3);
uint32x4_t kw0=vaddq_u32(w0_0,k),old0=a0;
w1_0=vsha256su1q_u32(vsha256su0q_u32(w1_0,w1_1),w1_2,w1_3);
uint32x4_t kw1=vaddq_u32(w1_0,k),old1=a1;
w2_0=vsha256su1q_u32(vsha256su0q_u32(w2_0,w2_1),w2_2,w2_3);
uint32x4_t kw2=vaddq_u32(w2_0,k),old2=a2;
w3_0=vsha256su1q_u32(vsha256su0q_u32(w3_0,w3_1),w3_2,w3_3);
uint32x4_t kw3=vaddq_u32(w3_0,k),old3=a3;
a0=vsha256hq_u32(a0,b0,kw0);
a1=vsha256hq_u32(a1,b1,kw1);
a2=vsha256hq_u32(a2,b2,kw2);
a3=vsha256hq_u32(a3,b3,kw3);
b0=vsha256h2q_u32(b0,old0,kw0);
b1=vsha256h2q_u32(b1,old1,kw1);
b2=vsha256h2q_u32(b2,old2,kw2);
b3=vsha256h2q_u32(b3,old3,kw3);
}
{
uint32x4_t k=vld1q_u32(K+20);
w0_1=vsha256su1q_u32(vsha256su0q_u32(w0_1,w0_2),w0_3,w0_0);
uint32x4_t kw0=vaddq_u32(w0_1,k),old0=a0;
w1_1=vsha256su1q_u32(vsha256su0q_u32(w1_1,w1_2),w1_3,w1_0);
uint32x4_t kw1=vaddq_u32(w1_1,k),old1=a1;
w2_1=vsha256su1q_u32(vsha256su0q_u32(w2_1,w2_2),w2_3,w2_0);
uint32x4_t kw2=vaddq_u32(w2_1,k),old2=a2;
w3_1=vsha256su1q_u32(vsha256su0q_u32(w3_1,w3_2),w3_3,w3_0);
uint32x4_t kw3=vaddq_u32(w3_1,k),old3=a3;
a0=vsha256hq_u32(a0,b0,kw0);
a1=vsha256hq_u32(a1,b1,kw1);
a2=vsha256hq_u32(a2,b2,kw2);
a3=vsha256hq_u32(a3,b3,kw3);
b0=vsha256h2q_u32(b0,old0,kw0);
b1=vsha256h2q_u32(b1,old1,kw1);
b2=vsha256h2q_u32(b2,old2,kw2);
b3=vsha256h2q_u32(b3,old3,kw3);
}
{
uint32x4_t k=vld1q_u32(K+24);
w0_2=vsha256su1q_u32(vsha256su0q_u32(w0_2,w0_3),w0_0,w0_1);
uint32x4_t kw0=vaddq_u32(w0_2,k),old0=a0;
w1_2=vsha256su1q_u32(vsha256su0q_u32(w1_2,w1_3),w1_0,w1_1);
uint32x4_t kw1=vaddq_u32(w1_2,k),old1=a1;
w2_2=vsha256su1q_u32(vsha256su0q_u32(w2_2,w2_3),w2_0,w2_1);
uint32x4_t kw2=vaddq_u32(w2_2,k),old2=a2;
w3_2=vsha256su1q_u32(vsha256su0q_u32(w3_2,w3_3),w3_0,w3_1);
uint32x4_t kw3=vaddq_u32(w3_2,k),old3=a3;
a0=vsha256hq_u32(a0,b0,kw0);
a1=vsha256hq_u32(a1,b1,kw1);
a2=vsha256hq_u32(a2,b2,kw2);
a3=vsha256hq_u32(a3,b3,kw3);
b0=vsha256h2q_u32(b0,old0,kw0);
b1=vsha256h2q_u32(b1,old1,kw1);
b2=vsha256h2q_u32(b2,old2,kw2);
b3=vsha256h2q_u32(b3,old3,kw3);
}
{
uint32x4_t k=vld1q_u32(K+28);
w0_3=vsha256su1q_u32(vsha256su0q_u32(w0_3,w0_0),w0_1,w0_2);
uint32x4_t kw0=vaddq_u32(w0_3,k),old0=a0;
w1_3=vsha256su1q_u32(vsha256su0q_u32(w1_3,w1_0),w1_1,w1_2);
uint32x4_t kw1=vaddq_u32(w1_3,k),old1=a1;
w2_3=vsha256su1q_u32(vsha256su0q_u32(w2_3,w2_0),w2_1,w2_2);
uint32x4_t kw2=vaddq_u32(w2_3,k),old2=a2;
w3_3=vsha256su1q_u32(vsha256su0q_u32(w3_3,w3_0),w3_1,w3_2);
uint32x4_t kw3=vaddq_u32(w3_3,k),old3=a3;
a0=vsha256hq_u32(a0,b0,kw0);
a1=vsha256hq_u32(a1,b1,kw1);
a2=vsha256hq_u32(a2,b2,kw2);
a3=vsha256hq_u32(a3,b3,kw3);
b0=vsha256h2q_u32(b0,old0,kw0);
b1=vsha256h2q_u32(b1,old1,kw1);
b2=vsha256h2q_u32(b2,old2,kw2);
b3=vsha256h2q_u32(b3,old3,kw3);
}
{
uint32x4_t k=vld1q_u32(K+32);
w0_0=vsha256su1q_u32(vsha256su0q_u32(w0_0,w0_1),w0_2,w0_3);
uint32x4_t kw0=vaddq_u32(w0_0,k),old0=a0;
w1_0=vsha256su1q_u32(vsha256su0q_u32(w1_0,w1_1),w1_2,w1_3);
uint32x4_t kw1=vaddq_u32(w1_0,k),old1=a1;
w2_0=vsha256su1q_u32(vsha256su0q_u32(w2_0,w2_1),w2_2,w2_3);
uint32x4_t kw2=vaddq_u32(w2_0,k),old2=a2;
w3_0=vsha256su1q_u32(vsha256su0q_u32(w3_0,w3_1),w3_2,w3_3);
uint32x4_t kw3=vaddq_u32(w3_0,k),old3=a3;
a0=vsha256hq_u32(a0,b0,kw0);
a1=vsha256hq_u32(a1,b1,kw1);
a2=vsha256hq_u32(a2,b2,kw2);
a3=vsha256hq_u32(a3,b3,kw3);
b0=vsha256h2q_u32(b0,old0,kw0);
b1=vsha256h2q_u32(b1,old1,kw1);
b2=vsha256h2q_u32(b2,old2,kw2);
b3=vsha256h2q_u32(b3,old3,kw3);
}
{
uint32x4_t k=vld1q_u32(K+36);
w0_1=vsha256su1q_u32(vsha256su0q_u32(w0_1,w0_2),w0_3,w0_0);
uint32x4_t kw0=vaddq_u32(w0_1,k),old0=a0;
w1_1=vsha256su1q_u32(vsha256su0q_u32(w1_1,w1_2),w1_3,w1_0);
uint32x4_t kw1=vaddq_u32(w1_1,k),old1=a1;
w2_1=vsha256su1q_u32(vsha256su0q_u32(w2_1,w2_2),w2_3,w2_0);
uint32x4_t kw2=vaddq_u32(w2_1,k),old2=a2;
w3_1=vsha256su1q_u32(vsha256su0q_u32(w3_1,w3_2),w3_3,w3_0);
uint32x4_t kw3=vaddq_u32(w3_1,k),old3=a3;
a0=vsha256hq_u32(a0,b0,kw0);
a1=vsha256hq_u32(a1,b1,kw1);
a2=vsha256hq_u32(a2,b2,kw2);
a3=vsha256hq_u32(a3,b3,kw3);
b0=vsha256h2q_u32(b0,old0,kw0);
b1=vsha256h2q_u32(b1,old1,kw1);
b2=vsha256h2q_u32(b2,old2,kw2);
b3=vsha256h2q_u32(b3,old3,kw3);
}
{
uint32x4_t k=vld1q_u32(K+40);
w0_2=vsha256su1q_u32(vsha256su0q_u32(w0_2,w0_3),w0_0,w0_1);
uint32x4_t kw0=vaddq_u32(w0_2,k),old0=a0;
w1_2=vsha256su1q_u32(vsha256su0q_u32(w1_2,w1_3),w1_0,w1_1);
uint32x4_t kw1=vaddq_u32(w1_2,k),old1=a1;
w2_2=vsha256su1q_u32(vsha256su0q_u32(w2_2,w2_3),w2_0,w2_1);
uint32x4_t kw2=vaddq_u32(w2_2,k),old2=a2;
w3_2=vsha256su1q_u32(vsha256su0q_u32(w3_2,w3_3),w3_0,w3_1);
uint32x4_t kw3=vaddq_u32(w3_2,k),old3=a3;
a0=vsha256hq_u32(a0,b0,kw0);
a1=vsha256hq_u32(a1,b1,kw1);
a2=vsha256hq_u32(a2,b2,kw2);
a3=vsha256hq_u32(a3,b3,kw3);
b0=vsha256h2q_u32(b0,old0,kw0);
b1=vsha256h2q_u32(b1,old1,kw1);
b2=vsha256h2q_u32(b2,old2,kw2);
b3=vsha256h2q_u32(b3,old3,kw3);
}
{
uint32x4_t k=vld1q_u32(K+44);
w0_3=vsha256su1q_u32(vsha256su0q_u32(w0_3,w0_0),w0_1,w0_2);
uint32x4_t kw0=vaddq_u32(w0_3,k),old0=a0;
w1_3=vsha256su1q_u32(vsha256su0q_u32(w1_3,w1_0),w1_1,w1_2);
uint32x4_t kw1=vaddq_u32(w1_3,k),old1=a1;
w2_3=vsha256su1q_u32(vsha256su0q_u32(w2_3,w2_0),w2_1,w2_2);
uint32x4_t kw2=vaddq_u32(w2_3,k),old2=a2;
w3_3=vsha256su1q_u32(vsha256su0q_u32(w3_3,w3_0),w3_1,w3_2);
uint32x4_t kw3=vaddq_u32(w3_3,k),old3=a3;
a0=vsha256hq_u32(a0,b0,kw0);
a1=vsha256hq_u32(a1,b1,kw1);
a2=vsha256hq_u32(a2,b2,kw2);
a3=vsha256hq_u32(a3,b3,kw3);
b0=vsha256h2q_u32(b0,old0,kw0);
b1=vsha256h2q_u32(b1,old1,kw1);
b2=vsha256h2q_u32(b2,old2,kw2);
b3=vsha256h2q_u32(b3,old3,kw3);
}
{
uint32x4_t k=vld1q_u32(K+48);
w0_0=vsha256su1q_u32(vsha256su0q_u32(w0_0,w0_1),w0_2,w0_3);
uint32x4_t kw0=vaddq_u32(w0_0,k),old0=a0;
w1_0=vsha256su1q_u32(vsha256su0q_u32(w1_0,w1_1),w1_2,w1_3);
uint32x4_t kw1=vaddq_u32(w1_0,k),old1=a1;
w2_0=vsha256su1q_u32(vsha256su0q_u32(w2_0,w2_1),w2_2,w2_3);
uint32x4_t kw2=vaddq_u32(w2_0,k),old2=a2;
w3_0=vsha256su1q_u32(vsha256su0q_u32(w3_0,w3_1),w3_2,w3_3);
uint32x4_t kw3=vaddq_u32(w3_0,k),old3=a3;
a0=vsha256hq_u32(a0,b0,kw0);
a1=vsha256hq_u32(a1,b1,kw1);
a2=vsha256hq_u32(a2,b2,kw2);
a3=vsha256hq_u32(a3,b3,kw3);
b0=vsha256h2q_u32(b0,old0,kw0);
b1=vsha256h2q_u32(b1,old1,kw1);
b2=vsha256h2q_u32(b2,old2,kw2);
b3=vsha256h2q_u32(b3,old3,kw3);
}
{
uint32x4_t k=vld1q_u32(K+52);
w0_1=vsha256su1q_u32(vsha256su0q_u32(w0_1,w0_2),w0_3,w0_0);
uint32x4_t kw0=vaddq_u32(w0_1,k),old0=a0;
w1_1=vsha256su1q_u32(vsha256su0q_u32(w1_1,w1_2),w1_3,w1_0);
uint32x4_t kw1=vaddq_u32(w1_1,k),old1=a1;
w2_1=vsha256su1q_u32(vsha256su0q_u32(w2_1,w2_2),w2_3,w2_0);
uint32x4_t kw2=vaddq_u32(w2_1,k),old2=a2;
w3_1=vsha256su1q_u32(vsha256su0q_u32(w3_1,w3_2),w3_3,w3_0);
uint32x4_t kw3=vaddq_u32(w3_1,k),old3=a3;
a0=vsha256hq_u32(a0,b0,kw0);
a1=vsha256hq_u32(a1,b1,kw1);
a2=vsha256hq_u32(a2,b2,kw2);
a3=vsha256hq_u32(a3,b3,kw3);
b0=vsha256h2q_u32(b0,old0,kw0);
b1=vsha256h2q_u32(b1,old1,kw1);
b2=vsha256h2q_u32(b2,old2,kw2);
b3=vsha256h2q_u32(b3,old3,kw3);
}
{
uint32x4_t k=vld1q_u32(K+56);
w0_2=vsha256su1q_u32(vsha256su0q_u32(w0_2,w0_3),w0_0,w0_1);
uint32x4_t kw0=vaddq_u32(w0_2,k),old0=a0;
w1_2=vsha256su1q_u32(vsha256su0q_u32(w1_2,w1_3),w1_0,w1_1);
uint32x4_t kw1=vaddq_u32(w1_2,k),old1=a1;
w2_2=vsha256su1q_u32(vsha256su0q_u32(w2_2,w2_3),w2_0,w2_1);
uint32x4_t kw2=vaddq_u32(w2_2,k),old2=a2;
w3_2=vsha256su1q_u32(vsha256su0q_u32(w3_2,w3_3),w3_0,w3_1);
uint32x4_t kw3=vaddq_u32(w3_2,k),old3=a3;
a0=vsha256hq_u32(a0,b0,kw0);
a1=vsha256hq_u32(a1,b1,kw1);
a2=vsha256hq_u32(a2,b2,kw2);
a3=vsha256hq_u32(a3,b3,kw3);
b0=vsha256h2q_u32(b0,old0,kw0);
b1=vsha256h2q_u32(b1,old1,kw1);
b2=vsha256h2q_u32(b2,old2,kw2);
b3=vsha256h2q_u32(b3,old3,kw3);
}
{
uint32x4_t k=vld1q_u32(K+60);
w0_3=vsha256su1q_u32(vsha256su0q_u32(w0_3,w0_0),w0_1,w0_2);
uint32x4_t kw0=vaddq_u32(w0_3,k),old0=a0;
w1_3=vsha256su1q_u32(vsha256su0q_u32(w1_3,w1_0),w1_1,w1_2);
uint32x4_t kw1=vaddq_u32(w1_3,k),old1=a1;
w2_3=vsha256su1q_u32(vsha256su0q_u32(w2_3,w2_0),w2_1,w2_2);
uint32x4_t kw2=vaddq_u32(w2_3,k),old2=a2;
w3_3=vsha256su1q_u32(vsha256su0q_u32(w3_3,w3_0),w3_1,w3_2);
uint32x4_t kw3=vaddq_u32(w3_3,k),old3=a3;
a0=vsha256hq_u32(a0,b0,kw0);
a1=vsha256hq_u32(a1,b1,kw1);
a2=vsha256hq_u32(a2,b2,kw2);
a3=vsha256hq_u32(a3,b3,kw3);
b0=vsha256h2q_u32(b0,old0,kw0);
b1=vsha256h2q_u32(b1,old1,kw1);
b2=vsha256h2q_u32(b2,old2,kw2);
b3=vsha256h2q_u32(b3,old3,kw3);
}
result[0]=(State){vaddq_u32(a0,p->mid.a),vaddq_u32(b0,p->mid.b)};
result[1]=(State){vaddq_u32(a1,p->mid.a),vaddq_u32(b1,p->mid.b)};
result[2]=(State){vaddq_u32(a2,p->mid.a),vaddq_u32(b2,p->mid.b)};
result[3]=(State){vaddq_u32(a3,p->mid.a),vaddq_u32(b3,p->mid.b)};
}
static inline unsigned batch_outer4(const NodePrepared *p,const State *first,uint32_t cutoff,State *result) {
uint32x4_t a0=p->iv.a,b0=p->iv.b;
uint32x4_t w0_0=first[0].a;
uint32x4_t w0_1=first[0].b;
uint32x4_t w0_2=p->pad;
uint32x4_t w0_3=p->len32;
uint32x4_t a1=p->iv.a,b1=p->iv.b;
uint32x4_t w1_0=first[1].a;
uint32x4_t w1_1=first[1].b;
uint32x4_t w1_2=p->pad;
uint32x4_t w1_3=p->len32;
uint32x4_t a2=p->iv.a,b2=p->iv.b;
uint32x4_t w2_0=first[2].a;
uint32x4_t w2_1=first[2].b;
uint32x4_t w2_2=p->pad;
uint32x4_t w2_3=p->len32;
uint32x4_t a3=p->iv.a,b3=p->iv.b;
uint32x4_t w3_0=first[3].a;
uint32x4_t w3_1=first[3].b;
uint32x4_t w3_2=p->pad;
uint32x4_t w3_3=p->len32;
{
uint32x4_t k=vld1q_u32(K+0);
uint32x4_t kw0=vaddq_u32(w0_0,k),old0=a0;
uint32x4_t kw1=vaddq_u32(w1_0,k),old1=a1;
uint32x4_t kw2=vaddq_u32(w2_0,k),old2=a2;
uint32x4_t kw3=vaddq_u32(w3_0,k),old3=a3;
a0=vsha256hq_u32(a0,b0,kw0);
a1=vsha256hq_u32(a1,b1,kw1);
a2=vsha256hq_u32(a2,b2,kw2);
a3=vsha256hq_u32(a3,b3,kw3);
b0=vsha256h2q_u32(b0,old0,kw0);
b1=vsha256h2q_u32(b1,old1,kw1);
b2=vsha256h2q_u32(b2,old2,kw2);
b3=vsha256h2q_u32(b3,old3,kw3);
}
{
uint32x4_t k=vld1q_u32(K+4);
uint32x4_t kw0=vaddq_u32(w0_1,k),old0=a0;
uint32x4_t kw1=vaddq_u32(w1_1,k),old1=a1;
uint32x4_t kw2=vaddq_u32(w2_1,k),old2=a2;
uint32x4_t kw3=vaddq_u32(w3_1,k),old3=a3;
a0=vsha256hq_u32(a0,b0,kw0);
a1=vsha256hq_u32(a1,b1,kw1);
a2=vsha256hq_u32(a2,b2,kw2);
a3=vsha256hq_u32(a3,b3,kw3);
b0=vsha256h2q_u32(b0,old0,kw0);
b1=vsha256h2q_u32(b1,old1,kw1);
b2=vsha256h2q_u32(b2,old2,kw2);
b3=vsha256h2q_u32(b3,old3,kw3);
}
{
uint32x4_t k=vld1q_u32(K+8);
uint32x4_t kw0=vaddq_u32(w0_2,k),old0=a0;
uint32x4_t kw1=vaddq_u32(w1_2,k),old1=a1;
uint32x4_t kw2=vaddq_u32(w2_2,k),old2=a2;
uint32x4_t kw3=vaddq_u32(w3_2,k),old3=a3;
a0=vsha256hq_u32(a0,b0,kw0);
a1=vsha256hq_u32(a1,b1,kw1);
a2=vsha256hq_u32(a2,b2,kw2);
a3=vsha256hq_u32(a3,b3,kw3);
b0=vsha256h2q_u32(b0,old0,kw0);
b1=vsha256h2q_u32(b1,old1,kw1);
b2=vsha256h2q_u32(b2,old2,kw2);
b3=vsha256h2q_u32(b3,old3,kw3);
}
{
uint32x4_t k=vld1q_u32(K+12);
uint32x4_t kw0=vaddq_u32(w0_3,k),old0=a0;
uint32x4_t kw1=vaddq_u32(w1_3,k),old1=a1;
uint32x4_t kw2=vaddq_u32(w2_3,k),old2=a2;
uint32x4_t kw3=vaddq_u32(w3_3,k),old3=a3;
a0=vsha256hq_u32(a0,b0,kw0);
a1=vsha256hq_u32(a1,b1,kw1);
a2=vsha256hq_u32(a2,b2,kw2);
a3=vsha256hq_u32(a3,b3,kw3);
b0=vsha256h2q_u32(b0,old0,kw0);
b1=vsha256h2q_u32(b1,old1,kw1);
b2=vsha256h2q_u32(b2,old2,kw2);
b3=vsha256h2q_u32(b3,old3,kw3);
}
{
uint32x4_t k=vld1q_u32(K+16);
w0_0=vsha256su1q_u32(vsha256su0q_u32(w0_0,w0_1),w0_2,w0_3);
uint32x4_t kw0=vaddq_u32(w0_0,k),old0=a0;
w1_0=vsha256su1q_u32(vsha256su0q_u32(w1_0,w1_1),w1_2,w1_3);
uint32x4_t kw1=vaddq_u32(w1_0,k),old1=a1;
w2_0=vsha256su1q_u32(vsha256su0q_u32(w2_0,w2_1),w2_2,w2_3);
uint32x4_t kw2=vaddq_u32(w2_0,k),old2=a2;
w3_0=vsha256su1q_u32(vsha256su0q_u32(w3_0,w3_1),w3_2,w3_3);
uint32x4_t kw3=vaddq_u32(w3_0,k),old3=a3;
a0=vsha256hq_u32(a0,b0,kw0);
a1=vsha256hq_u32(a1,b1,kw1);
a2=vsha256hq_u32(a2,b2,kw2);
a3=vsha256hq_u32(a3,b3,kw3);
b0=vsha256h2q_u32(b0,old0,kw0);
b1=vsha256h2q_u32(b1,old1,kw1);
b2=vsha256h2q_u32(b2,old2,kw2);
b3=vsha256h2q_u32(b3,old3,kw3);
}
{
uint32x4_t k=vld1q_u32(K+20);
w0_1=vsha256su1q_u32(vsha256su0q_u32(w0_1,w0_2),w0_3,w0_0);
uint32x4_t kw0=vaddq_u32(w0_1,k),old0=a0;
w1_1=vsha256su1q_u32(vsha256su0q_u32(w1_1,w1_2),w1_3,w1_0);
uint32x4_t kw1=vaddq_u32(w1_1,k),old1=a1;
w2_1=vsha256su1q_u32(vsha256su0q_u32(w2_1,w2_2),w2_3,w2_0);
uint32x4_t kw2=vaddq_u32(w2_1,k),old2=a2;
w3_1=vsha256su1q_u32(vsha256su0q_u32(w3_1,w3_2),w3_3,w3_0);
uint32x4_t kw3=vaddq_u32(w3_1,k),old3=a3;
a0=vsha256hq_u32(a0,b0,kw0);
a1=vsha256hq_u32(a1,b1,kw1);
a2=vsha256hq_u32(a2,b2,kw2);
a3=vsha256hq_u32(a3,b3,kw3);
b0=vsha256h2q_u32(b0,old0,kw0);
b1=vsha256h2q_u32(b1,old1,kw1);
b2=vsha256h2q_u32(b2,old2,kw2);
b3=vsha256h2q_u32(b3,old3,kw3);
}
{
uint32x4_t k=vld1q_u32(K+24);
w0_2=vsha256su1q_u32(vsha256su0q_u32(w0_2,w0_3),w0_0,w0_1);
uint32x4_t kw0=vaddq_u32(w0_2,k),old0=a0;
w1_2=vsha256su1q_u32(vsha256su0q_u32(w1_2,w1_3),w1_0,w1_1);
uint32x4_t kw1=vaddq_u32(w1_2,k),old1=a1;
w2_2=vsha256su1q_u32(vsha256su0q_u32(w2_2,w2_3),w2_0,w2_1);
uint32x4_t kw2=vaddq_u32(w2_2,k),old2=a2;
w3_2=vsha256su1q_u32(vsha256su0q_u32(w3_2,w3_3),w3_0,w3_1);
uint32x4_t kw3=vaddq_u32(w3_2,k),old3=a3;
a0=vsha256hq_u32(a0,b0,kw0);
a1=vsha256hq_u32(a1,b1,kw1);
a2=vsha256hq_u32(a2,b2,kw2);
a3=vsha256hq_u32(a3,b3,kw3);
b0=vsha256h2q_u32(b0,old0,kw0);
b1=vsha256h2q_u32(b1,old1,kw1);
b2=vsha256h2q_u32(b2,old2,kw2);
b3=vsha256h2q_u32(b3,old3,kw3);
}
{
uint32x4_t k=vld1q_u32(K+28);
w0_3=vsha256su1q_u32(vsha256su0q_u32(w0_3,w0_0),w0_1,w0_2);
uint32x4_t kw0=vaddq_u32(w0_3,k),old0=a0;
w1_3=vsha256su1q_u32(vsha256su0q_u32(w1_3,w1_0),w1_1,w1_2);
uint32x4_t kw1=vaddq_u32(w1_3,k),old1=a1;
w2_3=vsha256su1q_u32(vsha256su0q_u32(w2_3,w2_0),w2_1,w2_2);
uint32x4_t kw2=vaddq_u32(w2_3,k),old2=a2;
w3_3=vsha256su1q_u32(vsha256su0q_u32(w3_3,w3_0),w3_1,w3_2);
uint32x4_t kw3=vaddq_u32(w3_3,k),old3=a3;
a0=vsha256hq_u32(a0,b0,kw0);
a1=vsha256hq_u32(a1,b1,kw1);
a2=vsha256hq_u32(a2,b2,kw2);
a3=vsha256hq_u32(a3,b3,kw3);
b0=vsha256h2q_u32(b0,old0,kw0);
b1=vsha256h2q_u32(b1,old1,kw1);
b2=vsha256h2q_u32(b2,old2,kw2);
b3=vsha256h2q_u32(b3,old3,kw3);
}
{
uint32x4_t k=vld1q_u32(K+32);
w0_0=vsha256su1q_u32(vsha256su0q_u32(w0_0,w0_1),w0_2,w0_3);
uint32x4_t kw0=vaddq_u32(w0_0,k),old0=a0;
w1_0=vsha256su1q_u32(vsha256su0q_u32(w1_0,w1_1),w1_2,w1_3);
uint32x4_t kw1=vaddq_u32(w1_0,k),old1=a1;
w2_0=vsha256su1q_u32(vsha256su0q_u32(w2_0,w2_1),w2_2,w2_3);
uint32x4_t kw2=vaddq_u32(w2_0,k),old2=a2;
w3_0=vsha256su1q_u32(vsha256su0q_u32(w3_0,w3_1),w3_2,w3_3);
uint32x4_t kw3=vaddq_u32(w3_0,k),old3=a3;
a0=vsha256hq_u32(a0,b0,kw0);
a1=vsha256hq_u32(a1,b1,kw1);
a2=vsha256hq_u32(a2,b2,kw2);
a3=vsha256hq_u32(a3,b3,kw3);
b0=vsha256h2q_u32(b0,old0,kw0);
b1=vsha256h2q_u32(b1,old1,kw1);
b2=vsha256h2q_u32(b2,old2,kw2);
b3=vsha256h2q_u32(b3,old3,kw3);
}
{
uint32x4_t k=vld1q_u32(K+36);
w0_1=vsha256su1q_u32(vsha256su0q_u32(w0_1,w0_2),w0_3,w0_0);
uint32x4_t kw0=vaddq_u32(w0_1,k),old0=a0;
w1_1=vsha256su1q_u32(vsha256su0q_u32(w1_1,w1_2),w1_3,w1_0);
uint32x4_t kw1=vaddq_u32(w1_1,k),old1=a1;
w2_1=vsha256su1q_u32(vsha256su0q_u32(w2_1,w2_2),w2_3,w2_0);
uint32x4_t kw2=vaddq_u32(w2_1,k),old2=a2;
w3_1=vsha256su1q_u32(vsha256su0q_u32(w3_1,w3_2),w3_3,w3_0);
uint32x4_t kw3=vaddq_u32(w3_1,k),old3=a3;
a0=vsha256hq_u32(a0,b0,kw0);
a1=vsha256hq_u32(a1,b1,kw1);
a2=vsha256hq_u32(a2,b2,kw2);
a3=vsha256hq_u32(a3,b3,kw3);
b0=vsha256h2q_u32(b0,old0,kw0);
b1=vsha256h2q_u32(b1,old1,kw1);
b2=vsha256h2q_u32(b2,old2,kw2);
b3=vsha256h2q_u32(b3,old3,kw3);
}
{
uint32x4_t k=vld1q_u32(K+40);
w0_2=vsha256su1q_u32(vsha256su0q_u32(w0_2,w0_3),w0_0,w0_1);
uint32x4_t kw0=vaddq_u32(w0_2,k),old0=a0;
w1_2=vsha256su1q_u32(vsha256su0q_u32(w1_2,w1_3),w1_0,w1_1);
uint32x4_t kw1=vaddq_u32(w1_2,k),old1=a1;
w2_2=vsha256su1q_u32(vsha256su0q_u32(w2_2,w2_3),w2_0,w2_1);
uint32x4_t kw2=vaddq_u32(w2_2,k),old2=a2;
w3_2=vsha256su1q_u32(vsha256su0q_u32(w3_2,w3_3),w3_0,w3_1);
uint32x4_t kw3=vaddq_u32(w3_2,k),old3=a3;
a0=vsha256hq_u32(a0,b0,kw0);
a1=vsha256hq_u32(a1,b1,kw1);
a2=vsha256hq_u32(a2,b2,kw2);
a3=vsha256hq_u32(a3,b3,kw3);
b0=vsha256h2q_u32(b0,old0,kw0);
b1=vsha256h2q_u32(b1,old1,kw1);
b2=vsha256h2q_u32(b2,old2,kw2);
b3=vsha256h2q_u32(b3,old3,kw3);
}
{
uint32x4_t k=vld1q_u32(K+44);
w0_3=vsha256su1q_u32(vsha256su0q_u32(w0_3,w0_0),w0_1,w0_2);
uint32x4_t kw0=vaddq_u32(w0_3,k),old0=a0;
w1_3=vsha256su1q_u32(vsha256su0q_u32(w1_3,w1_0),w1_1,w1_2);
uint32x4_t kw1=vaddq_u32(w1_3,k),old1=a1;
w2_3=vsha256su1q_u32(vsha256su0q_u32(w2_3,w2_0),w2_1,w2_2);
uint32x4_t kw2=vaddq_u32(w2_3,k),old2=a2;
w3_3=vsha256su1q_u32(vsha256su0q_u32(w3_3,w3_0),w3_1,w3_2);
uint32x4_t kw3=vaddq_u32(w3_3,k),old3=a3;
a0=vsha256hq_u32(a0,b0,kw0);
a1=vsha256hq_u32(a1,b1,kw1);
a2=vsha256hq_u32(a2,b2,kw2);
a3=vsha256hq_u32(a3,b3,kw3);
b0=vsha256h2q_u32(b0,old0,kw0);
b1=vsha256h2q_u32(b1,old1,kw1);
b2=vsha256h2q_u32(b2,old2,kw2);
b3=vsha256h2q_u32(b3,old3,kw3);
}
{
uint32x4_t k=vld1q_u32(K+48);
w0_0=vsha256su1q_u32(vsha256su0q_u32(w0_0,w0_1),w0_2,w0_3);
uint32x4_t kw0=vaddq_u32(w0_0,k),old0=a0;
w1_0=vsha256su1q_u32(vsha256su0q_u32(w1_0,w1_1),w1_2,w1_3);
uint32x4_t kw1=vaddq_u32(w1_0,k),old1=a1;
w2_0=vsha256su1q_u32(vsha256su0q_u32(w2_0,w2_1),w2_2,w2_3);
uint32x4_t kw2=vaddq_u32(w2_0,k),old2=a2;
w3_0=vsha256su1q_u32(vsha256su0q_u32(w3_0,w3_1),w3_2,w3_3);
uint32x4_t kw3=vaddq_u32(w3_0,k),old3=a3;
a0=vsha256hq_u32(a0,b0,kw0);
a1=vsha256hq_u32(a1,b1,kw1);
a2=vsha256hq_u32(a2,b2,kw2);
a3=vsha256hq_u32(a3,b3,kw3);
b0=vsha256h2q_u32(b0,old0,kw0);
b1=vsha256h2q_u32(b1,old1,kw1);
b2=vsha256h2q_u32(b2,old2,kw2);
b3=vsha256h2q_u32(b3,old3,kw3);
}
{
uint32x4_t k=vld1q_u32(K+52);
w0_1=vsha256su1q_u32(vsha256su0q_u32(w0_1,w0_2),w0_3,w0_0);
uint32x4_t kw0=vaddq_u32(w0_1,k),old0=a0;
w1_1=vsha256su1q_u32(vsha256su0q_u32(w1_1,w1_2),w1_3,w1_0);
uint32x4_t kw1=vaddq_u32(w1_1,k),old1=a1;
w2_1=vsha256su1q_u32(vsha256su0q_u32(w2_1,w2_2),w2_3,w2_0);
uint32x4_t kw2=vaddq_u32(w2_1,k),old2=a2;
w3_1=vsha256su1q_u32(vsha256su0q_u32(w3_1,w3_2),w3_3,w3_0);
uint32x4_t kw3=vaddq_u32(w3_1,k),old3=a3;
a0=vsha256hq_u32(a0,b0,kw0);
a1=vsha256hq_u32(a1,b1,kw1);
a2=vsha256hq_u32(a2,b2,kw2);
a3=vsha256hq_u32(a3,b3,kw3);
b0=vsha256h2q_u32(b0,old0,kw0);
b1=vsha256h2q_u32(b1,old1,kw1);
b2=vsha256h2q_u32(b2,old2,kw2);
b3=vsha256h2q_u32(b3,old3,kw3);
}
{
uint32x4_t k=vld1q_u32(K+56);
w0_2=vsha256su1q_u32(vsha256su0q_u32(w0_2,w0_3),w0_0,w0_1);
uint32x4_t kw0=vaddq_u32(w0_2,k),old0=a0;
w1_2=vsha256su1q_u32(vsha256su0q_u32(w1_2,w1_3),w1_0,w1_1);
uint32x4_t kw1=vaddq_u32(w1_2,k),old1=a1;
w2_2=vsha256su1q_u32(vsha256su0q_u32(w2_2,w2_3),w2_0,w2_1);
uint32x4_t kw2=vaddq_u32(w2_2,k),old2=a2;
w3_2=vsha256su1q_u32(vsha256su0q_u32(w3_2,w3_3),w3_0,w3_1);
uint32x4_t kw3=vaddq_u32(w3_2,k),old3=a3;
a0=vsha256hq_u32(a0,b0,kw0);
a1=vsha256hq_u32(a1,b1,kw1);
a2=vsha256hq_u32(a2,b2,kw2);
a3=vsha256hq_u32(a3,b3,kw3);
b0=vsha256h2q_u32(b0,old0,kw0);
b1=vsha256h2q_u32(b1,old1,kw1);
b2=vsha256h2q_u32(b2,old2,kw2);
b3=vsha256h2q_u32(b3,old3,kw3);
}
unsigned mask=0;
if(finish_exact(p->iv,a0,b0,w0_0,w0_1,w0_2,w0_3,cutoff,&result[0]))mask|=1u<<0;
if(finish_exact(p->iv,a1,b1,w1_0,w1_1,w1_2,w1_3,cutoff,&result[1]))mask|=1u<<1;
if(finish_exact(p->iv,a2,b2,w2_0,w2_1,w2_2,w2_3,cutoff,&result[2]))mask|=1u<<2;
if(finish_exact(p->iv,a3,b3,w3_0,w3_1,w3_2,w3_3,cutoff,&result[3]))mask|=1u<<3;
return mask;
}

static int scan4(const NodePrepared *p,uint32_t start,uint32_t count,const unsigned char *target,uint32_t cutoff,uint32_t *nonce,unsigned char *out,uint64_t *scanned,uint64_t *skipped){
 uint32_t i=0;
 for(;count-i>=4u;i+=4u){
  State first[4],final[4];batch_inner4(p,start+i,first);
  unsigned mask=batch_outer4(p,first,cutoff,final);
  if(!mask){*skipped+=4;*scanned=(uint64_t)i+4;continue;}
  for(unsigned j=0;j<4;j++){*scanned=(uint64_t)i+j+1;
   if(!(mask&(1u<<j))){++*skipped;continue;}
   unsigned char d[32];digest(final[j],d);
   if(cmp(d,target)<=0){*nonce=start+i+j;memcpy(out,d,32);return 1;}
  }
 }
 for(;i<count;++i){State first=node_inner(p,start+i),final;*scanned=(uint64_t)i+1;
  if(!outer_filter(p->iv,first,p->pad,p->len32,cutoff,&final)){++*skipped;continue;}
  unsigned char d[32];digest(final,d);if(cmp(d,target)<=0){*nonce=start+i;memcpy(out,d,32);return 1;}
 }return 0;
}

static inline void batch_inner8(const NodePrepared *p,uint32_t start,State *result) {
uint32x4_t a0=p->mid.a,b0=p->mid.b;
uint32x4_t w0_0=vsetq_lane_u32(__builtin_bswap32(start+0u),p->fixed,3);
uint32x4_t w0_1=p->pad;
uint32x4_t w0_2=p->zero;
uint32x4_t w0_3=p->len80;
uint32x4_t a1=p->mid.a,b1=p->mid.b;
uint32x4_t w1_0=vsetq_lane_u32(__builtin_bswap32(start+1u),p->fixed,3);
uint32x4_t w1_1=p->pad;
uint32x4_t w1_2=p->zero;
uint32x4_t w1_3=p->len80;
uint32x4_t a2=p->mid.a,b2=p->mid.b;
uint32x4_t w2_0=vsetq_lane_u32(__builtin_bswap32(start+2u),p->fixed,3);
uint32x4_t w2_1=p->pad;
uint32x4_t w2_2=p->zero;
uint32x4_t w2_3=p->len80;
uint32x4_t a3=p->mid.a,b3=p->mid.b;
uint32x4_t w3_0=vsetq_lane_u32(__builtin_bswap32(start+3u),p->fixed,3);
uint32x4_t w3_1=p->pad;
uint32x4_t w3_2=p->zero;
uint32x4_t w3_3=p->len80;
uint32x4_t a4=p->mid.a,b4=p->mid.b;
uint32x4_t w4_0=vsetq_lane_u32(__builtin_bswap32(start+4u),p->fixed,3);
uint32x4_t w4_1=p->pad;
uint32x4_t w4_2=p->zero;
uint32x4_t w4_3=p->len80;
uint32x4_t a5=p->mid.a,b5=p->mid.b;
uint32x4_t w5_0=vsetq_lane_u32(__builtin_bswap32(start+5u),p->fixed,3);
uint32x4_t w5_1=p->pad;
uint32x4_t w5_2=p->zero;
uint32x4_t w5_3=p->len80;
uint32x4_t a6=p->mid.a,b6=p->mid.b;
uint32x4_t w6_0=vsetq_lane_u32(__builtin_bswap32(start+6u),p->fixed,3);
uint32x4_t w6_1=p->pad;
uint32x4_t w6_2=p->zero;
uint32x4_t w6_3=p->len80;
uint32x4_t a7=p->mid.a,b7=p->mid.b;
uint32x4_t w7_0=vsetq_lane_u32(__builtin_bswap32(start+7u),p->fixed,3);
uint32x4_t w7_1=p->pad;
uint32x4_t w7_2=p->zero;
uint32x4_t w7_3=p->len80;
{
uint32x4_t k=vld1q_u32(K+0);
uint32x4_t kw0=vaddq_u32(w0_0,k),old0=a0;
uint32x4_t kw1=vaddq_u32(w1_0,k),old1=a1;
uint32x4_t kw2=vaddq_u32(w2_0,k),old2=a2;
uint32x4_t kw3=vaddq_u32(w3_0,k),old3=a3;
uint32x4_t kw4=vaddq_u32(w4_0,k),old4=a4;
uint32x4_t kw5=vaddq_u32(w5_0,k),old5=a5;
uint32x4_t kw6=vaddq_u32(w6_0,k),old6=a6;
uint32x4_t kw7=vaddq_u32(w7_0,k),old7=a7;
a0=vsha256hq_u32(a0,b0,kw0);
a1=vsha256hq_u32(a1,b1,kw1);
a2=vsha256hq_u32(a2,b2,kw2);
a3=vsha256hq_u32(a3,b3,kw3);
a4=vsha256hq_u32(a4,b4,kw4);
a5=vsha256hq_u32(a5,b5,kw5);
a6=vsha256hq_u32(a6,b6,kw6);
a7=vsha256hq_u32(a7,b7,kw7);
b0=vsha256h2q_u32(b0,old0,kw0);
b1=vsha256h2q_u32(b1,old1,kw1);
b2=vsha256h2q_u32(b2,old2,kw2);
b3=vsha256h2q_u32(b3,old3,kw3);
b4=vsha256h2q_u32(b4,old4,kw4);
b5=vsha256h2q_u32(b5,old5,kw5);
b6=vsha256h2q_u32(b6,old6,kw6);
b7=vsha256h2q_u32(b7,old7,kw7);
}
{
uint32x4_t k=vld1q_u32(K+4);
uint32x4_t kw0=vaddq_u32(w0_1,k),old0=a0;
uint32x4_t kw1=vaddq_u32(w1_1,k),old1=a1;
uint32x4_t kw2=vaddq_u32(w2_1,k),old2=a2;
uint32x4_t kw3=vaddq_u32(w3_1,k),old3=a3;
uint32x4_t kw4=vaddq_u32(w4_1,k),old4=a4;
uint32x4_t kw5=vaddq_u32(w5_1,k),old5=a5;
uint32x4_t kw6=vaddq_u32(w6_1,k),old6=a6;
uint32x4_t kw7=vaddq_u32(w7_1,k),old7=a7;
a0=vsha256hq_u32(a0,b0,kw0);
a1=vsha256hq_u32(a1,b1,kw1);
a2=vsha256hq_u32(a2,b2,kw2);
a3=vsha256hq_u32(a3,b3,kw3);
a4=vsha256hq_u32(a4,b4,kw4);
a5=vsha256hq_u32(a5,b5,kw5);
a6=vsha256hq_u32(a6,b6,kw6);
a7=vsha256hq_u32(a7,b7,kw7);
b0=vsha256h2q_u32(b0,old0,kw0);
b1=vsha256h2q_u32(b1,old1,kw1);
b2=vsha256h2q_u32(b2,old2,kw2);
b3=vsha256h2q_u32(b3,old3,kw3);
b4=vsha256h2q_u32(b4,old4,kw4);
b5=vsha256h2q_u32(b5,old5,kw5);
b6=vsha256h2q_u32(b6,old6,kw6);
b7=vsha256h2q_u32(b7,old7,kw7);
}
{
uint32x4_t k=vld1q_u32(K+8);
uint32x4_t kw0=vaddq_u32(w0_2,k),old0=a0;
uint32x4_t kw1=vaddq_u32(w1_2,k),old1=a1;
uint32x4_t kw2=vaddq_u32(w2_2,k),old2=a2;
uint32x4_t kw3=vaddq_u32(w3_2,k),old3=a3;
uint32x4_t kw4=vaddq_u32(w4_2,k),old4=a4;
uint32x4_t kw5=vaddq_u32(w5_2,k),old5=a5;
uint32x4_t kw6=vaddq_u32(w6_2,k),old6=a6;
uint32x4_t kw7=vaddq_u32(w7_2,k),old7=a7;
a0=vsha256hq_u32(a0,b0,kw0);
a1=vsha256hq_u32(a1,b1,kw1);
a2=vsha256hq_u32(a2,b2,kw2);
a3=vsha256hq_u32(a3,b3,kw3);
a4=vsha256hq_u32(a4,b4,kw4);
a5=vsha256hq_u32(a5,b5,kw5);
a6=vsha256hq_u32(a6,b6,kw6);
a7=vsha256hq_u32(a7,b7,kw7);
b0=vsha256h2q_u32(b0,old0,kw0);
b1=vsha256h2q_u32(b1,old1,kw1);
b2=vsha256h2q_u32(b2,old2,kw2);
b3=vsha256h2q_u32(b3,old3,kw3);
b4=vsha256h2q_u32(b4,old4,kw4);
b5=vsha256h2q_u32(b5,old5,kw5);
b6=vsha256h2q_u32(b6,old6,kw6);
b7=vsha256h2q_u32(b7,old7,kw7);
}
{
uint32x4_t k=vld1q_u32(K+12);
uint32x4_t kw0=vaddq_u32(w0_3,k),old0=a0;
uint32x4_t kw1=vaddq_u32(w1_3,k),old1=a1;
uint32x4_t kw2=vaddq_u32(w2_3,k),old2=a2;
uint32x4_t kw3=vaddq_u32(w3_3,k),old3=a3;
uint32x4_t kw4=vaddq_u32(w4_3,k),old4=a4;
uint32x4_t kw5=vaddq_u32(w5_3,k),old5=a5;
uint32x4_t kw6=vaddq_u32(w6_3,k),old6=a6;
uint32x4_t kw7=vaddq_u32(w7_3,k),old7=a7;
a0=vsha256hq_u32(a0,b0,kw0);
a1=vsha256hq_u32(a1,b1,kw1);
a2=vsha256hq_u32(a2,b2,kw2);
a3=vsha256hq_u32(a3,b3,kw3);
a4=vsha256hq_u32(a4,b4,kw4);
a5=vsha256hq_u32(a5,b5,kw5);
a6=vsha256hq_u32(a6,b6,kw6);
a7=vsha256hq_u32(a7,b7,kw7);
b0=vsha256h2q_u32(b0,old0,kw0);
b1=vsha256h2q_u32(b1,old1,kw1);
b2=vsha256h2q_u32(b2,old2,kw2);
b3=vsha256h2q_u32(b3,old3,kw3);
b4=vsha256h2q_u32(b4,old4,kw4);
b5=vsha256h2q_u32(b5,old5,kw5);
b6=vsha256h2q_u32(b6,old6,kw6);
b7=vsha256h2q_u32(b7,old7,kw7);
}
{
uint32x4_t k=vld1q_u32(K+16);
w0_0=vsha256su1q_u32(vsha256su0q_u32(w0_0,w0_1),w0_2,w0_3);
uint32x4_t kw0=vaddq_u32(w0_0,k),old0=a0;
w1_0=vsha256su1q_u32(vsha256su0q_u32(w1_0,w1_1),w1_2,w1_3);
uint32x4_t kw1=vaddq_u32(w1_0,k),old1=a1;
w2_0=vsha256su1q_u32(vsha256su0q_u32(w2_0,w2_1),w2_2,w2_3);
uint32x4_t kw2=vaddq_u32(w2_0,k),old2=a2;
w3_0=vsha256su1q_u32(vsha256su0q_u32(w3_0,w3_1),w3_2,w3_3);
uint32x4_t kw3=vaddq_u32(w3_0,k),old3=a3;
w4_0=vsha256su1q_u32(vsha256su0q_u32(w4_0,w4_1),w4_2,w4_3);
uint32x4_t kw4=vaddq_u32(w4_0,k),old4=a4;
w5_0=vsha256su1q_u32(vsha256su0q_u32(w5_0,w5_1),w5_2,w5_3);
uint32x4_t kw5=vaddq_u32(w5_0,k),old5=a5;
w6_0=vsha256su1q_u32(vsha256su0q_u32(w6_0,w6_1),w6_2,w6_3);
uint32x4_t kw6=vaddq_u32(w6_0,k),old6=a6;
w7_0=vsha256su1q_u32(vsha256su0q_u32(w7_0,w7_1),w7_2,w7_3);
uint32x4_t kw7=vaddq_u32(w7_0,k),old7=a7;
a0=vsha256hq_u32(a0,b0,kw0);
a1=vsha256hq_u32(a1,b1,kw1);
a2=vsha256hq_u32(a2,b2,kw2);
a3=vsha256hq_u32(a3,b3,kw3);
a4=vsha256hq_u32(a4,b4,kw4);
a5=vsha256hq_u32(a5,b5,kw5);
a6=vsha256hq_u32(a6,b6,kw6);
a7=vsha256hq_u32(a7,b7,kw7);
b0=vsha256h2q_u32(b0,old0,kw0);
b1=vsha256h2q_u32(b1,old1,kw1);
b2=vsha256h2q_u32(b2,old2,kw2);
b3=vsha256h2q_u32(b3,old3,kw3);
b4=vsha256h2q_u32(b4,old4,kw4);
b5=vsha256h2q_u32(b5,old5,kw5);
b6=vsha256h2q_u32(b6,old6,kw6);
b7=vsha256h2q_u32(b7,old7,kw7);
}
{
uint32x4_t k=vld1q_u32(K+20);
w0_1=vsha256su1q_u32(vsha256su0q_u32(w0_1,w0_2),w0_3,w0_0);
uint32x4_t kw0=vaddq_u32(w0_1,k),old0=a0;
w1_1=vsha256su1q_u32(vsha256su0q_u32(w1_1,w1_2),w1_3,w1_0);
uint32x4_t kw1=vaddq_u32(w1_1,k),old1=a1;
w2_1=vsha256su1q_u32(vsha256su0q_u32(w2_1,w2_2),w2_3,w2_0);
uint32x4_t kw2=vaddq_u32(w2_1,k),old2=a2;
w3_1=vsha256su1q_u32(vsha256su0q_u32(w3_1,w3_2),w3_3,w3_0);
uint32x4_t kw3=vaddq_u32(w3_1,k),old3=a3;
w4_1=vsha256su1q_u32(vsha256su0q_u32(w4_1,w4_2),w4_3,w4_0);
uint32x4_t kw4=vaddq_u32(w4_1,k),old4=a4;
w5_1=vsha256su1q_u32(vsha256su0q_u32(w5_1,w5_2),w5_3,w5_0);
uint32x4_t kw5=vaddq_u32(w5_1,k),old5=a5;
w6_1=vsha256su1q_u32(vsha256su0q_u32(w6_1,w6_2),w6_3,w6_0);
uint32x4_t kw6=vaddq_u32(w6_1,k),old6=a6;
w7_1=vsha256su1q_u32(vsha256su0q_u32(w7_1,w7_2),w7_3,w7_0);
uint32x4_t kw7=vaddq_u32(w7_1,k),old7=a7;
a0=vsha256hq_u32(a0,b0,kw0);
a1=vsha256hq_u32(a1,b1,kw1);
a2=vsha256hq_u32(a2,b2,kw2);
a3=vsha256hq_u32(a3,b3,kw3);
a4=vsha256hq_u32(a4,b4,kw4);
a5=vsha256hq_u32(a5,b5,kw5);
a6=vsha256hq_u32(a6,b6,kw6);
a7=vsha256hq_u32(a7,b7,kw7);
b0=vsha256h2q_u32(b0,old0,kw0);
b1=vsha256h2q_u32(b1,old1,kw1);
b2=vsha256h2q_u32(b2,old2,kw2);
b3=vsha256h2q_u32(b3,old3,kw3);
b4=vsha256h2q_u32(b4,old4,kw4);
b5=vsha256h2q_u32(b5,old5,kw5);
b6=vsha256h2q_u32(b6,old6,kw6);
b7=vsha256h2q_u32(b7,old7,kw7);
}
{
uint32x4_t k=vld1q_u32(K+24);
w0_2=vsha256su1q_u32(vsha256su0q_u32(w0_2,w0_3),w0_0,w0_1);
uint32x4_t kw0=vaddq_u32(w0_2,k),old0=a0;
w1_2=vsha256su1q_u32(vsha256su0q_u32(w1_2,w1_3),w1_0,w1_1);
uint32x4_t kw1=vaddq_u32(w1_2,k),old1=a1;
w2_2=vsha256su1q_u32(vsha256su0q_u32(w2_2,w2_3),w2_0,w2_1);
uint32x4_t kw2=vaddq_u32(w2_2,k),old2=a2;
w3_2=vsha256su1q_u32(vsha256su0q_u32(w3_2,w3_3),w3_0,w3_1);
uint32x4_t kw3=vaddq_u32(w3_2,k),old3=a3;
w4_2=vsha256su1q_u32(vsha256su0q_u32(w4_2,w4_3),w4_0,w4_1);
uint32x4_t kw4=vaddq_u32(w4_2,k),old4=a4;
w5_2=vsha256su1q_u32(vsha256su0q_u32(w5_2,w5_3),w5_0,w5_1);
uint32x4_t kw5=vaddq_u32(w5_2,k),old5=a5;
w6_2=vsha256su1q_u32(vsha256su0q_u32(w6_2,w6_3),w6_0,w6_1);
uint32x4_t kw6=vaddq_u32(w6_2,k),old6=a6;
w7_2=vsha256su1q_u32(vsha256su0q_u32(w7_2,w7_3),w7_0,w7_1);
uint32x4_t kw7=vaddq_u32(w7_2,k),old7=a7;
a0=vsha256hq_u32(a0,b0,kw0);
a1=vsha256hq_u32(a1,b1,kw1);
a2=vsha256hq_u32(a2,b2,kw2);
a3=vsha256hq_u32(a3,b3,kw3);
a4=vsha256hq_u32(a4,b4,kw4);
a5=vsha256hq_u32(a5,b5,kw5);
a6=vsha256hq_u32(a6,b6,kw6);
a7=vsha256hq_u32(a7,b7,kw7);
b0=vsha256h2q_u32(b0,old0,kw0);
b1=vsha256h2q_u32(b1,old1,kw1);
b2=vsha256h2q_u32(b2,old2,kw2);
b3=vsha256h2q_u32(b3,old3,kw3);
b4=vsha256h2q_u32(b4,old4,kw4);
b5=vsha256h2q_u32(b5,old5,kw5);
b6=vsha256h2q_u32(b6,old6,kw6);
b7=vsha256h2q_u32(b7,old7,kw7);
}
{
uint32x4_t k=vld1q_u32(K+28);
w0_3=vsha256su1q_u32(vsha256su0q_u32(w0_3,w0_0),w0_1,w0_2);
uint32x4_t kw0=vaddq_u32(w0_3,k),old0=a0;
w1_3=vsha256su1q_u32(vsha256su0q_u32(w1_3,w1_0),w1_1,w1_2);
uint32x4_t kw1=vaddq_u32(w1_3,k),old1=a1;
w2_3=vsha256su1q_u32(vsha256su0q_u32(w2_3,w2_0),w2_1,w2_2);
uint32x4_t kw2=vaddq_u32(w2_3,k),old2=a2;
w3_3=vsha256su1q_u32(vsha256su0q_u32(w3_3,w3_0),w3_1,w3_2);
uint32x4_t kw3=vaddq_u32(w3_3,k),old3=a3;
w4_3=vsha256su1q_u32(vsha256su0q_u32(w4_3,w4_0),w4_1,w4_2);
uint32x4_t kw4=vaddq_u32(w4_3,k),old4=a4;
w5_3=vsha256su1q_u32(vsha256su0q_u32(w5_3,w5_0),w5_1,w5_2);
uint32x4_t kw5=vaddq_u32(w5_3,k),old5=a5;
w6_3=vsha256su1q_u32(vsha256su0q_u32(w6_3,w6_0),w6_1,w6_2);
uint32x4_t kw6=vaddq_u32(w6_3,k),old6=a6;
w7_3=vsha256su1q_u32(vsha256su0q_u32(w7_3,w7_0),w7_1,w7_2);
uint32x4_t kw7=vaddq_u32(w7_3,k),old7=a7;
a0=vsha256hq_u32(a0,b0,kw0);
a1=vsha256hq_u32(a1,b1,kw1);
a2=vsha256hq_u32(a2,b2,kw2);
a3=vsha256hq_u32(a3,b3,kw3);
a4=vsha256hq_u32(a4,b4,kw4);
a5=vsha256hq_u32(a5,b5,kw5);
a6=vsha256hq_u32(a6,b6,kw6);
a7=vsha256hq_u32(a7,b7,kw7);
b0=vsha256h2q_u32(b0,old0,kw0);
b1=vsha256h2q_u32(b1,old1,kw1);
b2=vsha256h2q_u32(b2,old2,kw2);
b3=vsha256h2q_u32(b3,old3,kw3);
b4=vsha256h2q_u32(b4,old4,kw4);
b5=vsha256h2q_u32(b5,old5,kw5);
b6=vsha256h2q_u32(b6,old6,kw6);
b7=vsha256h2q_u32(b7,old7,kw7);
}
{
uint32x4_t k=vld1q_u32(K+32);
w0_0=vsha256su1q_u32(vsha256su0q_u32(w0_0,w0_1),w0_2,w0_3);
uint32x4_t kw0=vaddq_u32(w0_0,k),old0=a0;
w1_0=vsha256su1q_u32(vsha256su0q_u32(w1_0,w1_1),w1_2,w1_3);
uint32x4_t kw1=vaddq_u32(w1_0,k),old1=a1;
w2_0=vsha256su1q_u32(vsha256su0q_u32(w2_0,w2_1),w2_2,w2_3);
uint32x4_t kw2=vaddq_u32(w2_0,k),old2=a2;
w3_0=vsha256su1q_u32(vsha256su0q_u32(w3_0,w3_1),w3_2,w3_3);
uint32x4_t kw3=vaddq_u32(w3_0,k),old3=a3;
w4_0=vsha256su1q_u32(vsha256su0q_u32(w4_0,w4_1),w4_2,w4_3);
uint32x4_t kw4=vaddq_u32(w4_0,k),old4=a4;
w5_0=vsha256su1q_u32(vsha256su0q_u32(w5_0,w5_1),w5_2,w5_3);
uint32x4_t kw5=vaddq_u32(w5_0,k),old5=a5;
w6_0=vsha256su1q_u32(vsha256su0q_u32(w6_0,w6_1),w6_2,w6_3);
uint32x4_t kw6=vaddq_u32(w6_0,k),old6=a6;
w7_0=vsha256su1q_u32(vsha256su0q_u32(w7_0,w7_1),w7_2,w7_3);
uint32x4_t kw7=vaddq_u32(w7_0,k),old7=a7;
a0=vsha256hq_u32(a0,b0,kw0);
a1=vsha256hq_u32(a1,b1,kw1);
a2=vsha256hq_u32(a2,b2,kw2);
a3=vsha256hq_u32(a3,b3,kw3);
a4=vsha256hq_u32(a4,b4,kw4);
a5=vsha256hq_u32(a5,b5,kw5);
a6=vsha256hq_u32(a6,b6,kw6);
a7=vsha256hq_u32(a7,b7,kw7);
b0=vsha256h2q_u32(b0,old0,kw0);
b1=vsha256h2q_u32(b1,old1,kw1);
b2=vsha256h2q_u32(b2,old2,kw2);
b3=vsha256h2q_u32(b3,old3,kw3);
b4=vsha256h2q_u32(b4,old4,kw4);
b5=vsha256h2q_u32(b5,old5,kw5);
b6=vsha256h2q_u32(b6,old6,kw6);
b7=vsha256h2q_u32(b7,old7,kw7);
}
{
uint32x4_t k=vld1q_u32(K+36);
w0_1=vsha256su1q_u32(vsha256su0q_u32(w0_1,w0_2),w0_3,w0_0);
uint32x4_t kw0=vaddq_u32(w0_1,k),old0=a0;
w1_1=vsha256su1q_u32(vsha256su0q_u32(w1_1,w1_2),w1_3,w1_0);
uint32x4_t kw1=vaddq_u32(w1_1,k),old1=a1;
w2_1=vsha256su1q_u32(vsha256su0q_u32(w2_1,w2_2),w2_3,w2_0);
uint32x4_t kw2=vaddq_u32(w2_1,k),old2=a2;
w3_1=vsha256su1q_u32(vsha256su0q_u32(w3_1,w3_2),w3_3,w3_0);
uint32x4_t kw3=vaddq_u32(w3_1,k),old3=a3;
w4_1=vsha256su1q_u32(vsha256su0q_u32(w4_1,w4_2),w4_3,w4_0);
uint32x4_t kw4=vaddq_u32(w4_1,k),old4=a4;
w5_1=vsha256su1q_u32(vsha256su0q_u32(w5_1,w5_2),w5_3,w5_0);
uint32x4_t kw5=vaddq_u32(w5_1,k),old5=a5;
w6_1=vsha256su1q_u32(vsha256su0q_u32(w6_1,w6_2),w6_3,w6_0);
uint32x4_t kw6=vaddq_u32(w6_1,k),old6=a6;
w7_1=vsha256su1q_u32(vsha256su0q_u32(w7_1,w7_2),w7_3,w7_0);
uint32x4_t kw7=vaddq_u32(w7_1,k),old7=a7;
a0=vsha256hq_u32(a0,b0,kw0);
a1=vsha256hq_u32(a1,b1,kw1);
a2=vsha256hq_u32(a2,b2,kw2);
a3=vsha256hq_u32(a3,b3,kw3);
a4=vsha256hq_u32(a4,b4,kw4);
a5=vsha256hq_u32(a5,b5,kw5);
a6=vsha256hq_u32(a6,b6,kw6);
a7=vsha256hq_u32(a7,b7,kw7);
b0=vsha256h2q_u32(b0,old0,kw0);
b1=vsha256h2q_u32(b1,old1,kw1);
b2=vsha256h2q_u32(b2,old2,kw2);
b3=vsha256h2q_u32(b3,old3,kw3);
b4=vsha256h2q_u32(b4,old4,kw4);
b5=vsha256h2q_u32(b5,old5,kw5);
b6=vsha256h2q_u32(b6,old6,kw6);
b7=vsha256h2q_u32(b7,old7,kw7);
}
{
uint32x4_t k=vld1q_u32(K+40);
w0_2=vsha256su1q_u32(vsha256su0q_u32(w0_2,w0_3),w0_0,w0_1);
uint32x4_t kw0=vaddq_u32(w0_2,k),old0=a0;
w1_2=vsha256su1q_u32(vsha256su0q_u32(w1_2,w1_3),w1_0,w1_1);
uint32x4_t kw1=vaddq_u32(w1_2,k),old1=a1;
w2_2=vsha256su1q_u32(vsha256su0q_u32(w2_2,w2_3),w2_0,w2_1);
uint32x4_t kw2=vaddq_u32(w2_2,k),old2=a2;
w3_2=vsha256su1q_u32(vsha256su0q_u32(w3_2,w3_3),w3_0,w3_1);
uint32x4_t kw3=vaddq_u32(w3_2,k),old3=a3;
w4_2=vsha256su1q_u32(vsha256su0q_u32(w4_2,w4_3),w4_0,w4_1);
uint32x4_t kw4=vaddq_u32(w4_2,k),old4=a4;
w5_2=vsha256su1q_u32(vsha256su0q_u32(w5_2,w5_3),w5_0,w5_1);
uint32x4_t kw5=vaddq_u32(w5_2,k),old5=a5;
w6_2=vsha256su1q_u32(vsha256su0q_u32(w6_2,w6_3),w6_0,w6_1);
uint32x4_t kw6=vaddq_u32(w6_2,k),old6=a6;
w7_2=vsha256su1q_u32(vsha256su0q_u32(w7_2,w7_3),w7_0,w7_1);
uint32x4_t kw7=vaddq_u32(w7_2,k),old7=a7;
a0=vsha256hq_u32(a0,b0,kw0);
a1=vsha256hq_u32(a1,b1,kw1);
a2=vsha256hq_u32(a2,b2,kw2);
a3=vsha256hq_u32(a3,b3,kw3);
a4=vsha256hq_u32(a4,b4,kw4);
a5=vsha256hq_u32(a5,b5,kw5);
a6=vsha256hq_u32(a6,b6,kw6);
a7=vsha256hq_u32(a7,b7,kw7);
b0=vsha256h2q_u32(b0,old0,kw0);
b1=vsha256h2q_u32(b1,old1,kw1);
b2=vsha256h2q_u32(b2,old2,kw2);
b3=vsha256h2q_u32(b3,old3,kw3);
b4=vsha256h2q_u32(b4,old4,kw4);
b5=vsha256h2q_u32(b5,old5,kw5);
b6=vsha256h2q_u32(b6,old6,kw6);
b7=vsha256h2q_u32(b7,old7,kw7);
}
{
uint32x4_t k=vld1q_u32(K+44);
w0_3=vsha256su1q_u32(vsha256su0q_u32(w0_3,w0_0),w0_1,w0_2);
uint32x4_t kw0=vaddq_u32(w0_3,k),old0=a0;
w1_3=vsha256su1q_u32(vsha256su0q_u32(w1_3,w1_0),w1_1,w1_2);
uint32x4_t kw1=vaddq_u32(w1_3,k),old1=a1;
w2_3=vsha256su1q_u32(vsha256su0q_u32(w2_3,w2_0),w2_1,w2_2);
uint32x4_t kw2=vaddq_u32(w2_3,k),old2=a2;
w3_3=vsha256su1q_u32(vsha256su0q_u32(w3_3,w3_0),w3_1,w3_2);
uint32x4_t kw3=vaddq_u32(w3_3,k),old3=a3;
w4_3=vsha256su1q_u32(vsha256su0q_u32(w4_3,w4_0),w4_1,w4_2);
uint32x4_t kw4=vaddq_u32(w4_3,k),old4=a4;
w5_3=vsha256su1q_u32(vsha256su0q_u32(w5_3,w5_0),w5_1,w5_2);
uint32x4_t kw5=vaddq_u32(w5_3,k),old5=a5;
w6_3=vsha256su1q_u32(vsha256su0q_u32(w6_3,w6_0),w6_1,w6_2);
uint32x4_t kw6=vaddq_u32(w6_3,k),old6=a6;
w7_3=vsha256su1q_u32(vsha256su0q_u32(w7_3,w7_0),w7_1,w7_2);
uint32x4_t kw7=vaddq_u32(w7_3,k),old7=a7;
a0=vsha256hq_u32(a0,b0,kw0);
a1=vsha256hq_u32(a1,b1,kw1);
a2=vsha256hq_u32(a2,b2,kw2);
a3=vsha256hq_u32(a3,b3,kw3);
a4=vsha256hq_u32(a4,b4,kw4);
a5=vsha256hq_u32(a5,b5,kw5);
a6=vsha256hq_u32(a6,b6,kw6);
a7=vsha256hq_u32(a7,b7,kw7);
b0=vsha256h2q_u32(b0,old0,kw0);
b1=vsha256h2q_u32(b1,old1,kw1);
b2=vsha256h2q_u32(b2,old2,kw2);
b3=vsha256h2q_u32(b3,old3,kw3);
b4=vsha256h2q_u32(b4,old4,kw4);
b5=vsha256h2q_u32(b5,old5,kw5);
b6=vsha256h2q_u32(b6,old6,kw6);
b7=vsha256h2q_u32(b7,old7,kw7);
}
{
uint32x4_t k=vld1q_u32(K+48);
w0_0=vsha256su1q_u32(vsha256su0q_u32(w0_0,w0_1),w0_2,w0_3);
uint32x4_t kw0=vaddq_u32(w0_0,k),old0=a0;
w1_0=vsha256su1q_u32(vsha256su0q_u32(w1_0,w1_1),w1_2,w1_3);
uint32x4_t kw1=vaddq_u32(w1_0,k),old1=a1;
w2_0=vsha256su1q_u32(vsha256su0q_u32(w2_0,w2_1),w2_2,w2_3);
uint32x4_t kw2=vaddq_u32(w2_0,k),old2=a2;
w3_0=vsha256su1q_u32(vsha256su0q_u32(w3_0,w3_1),w3_2,w3_3);
uint32x4_t kw3=vaddq_u32(w3_0,k),old3=a3;
w4_0=vsha256su1q_u32(vsha256su0q_u32(w4_0,w4_1),w4_2,w4_3);
uint32x4_t kw4=vaddq_u32(w4_0,k),old4=a4;
w5_0=vsha256su1q_u32(vsha256su0q_u32(w5_0,w5_1),w5_2,w5_3);
uint32x4_t kw5=vaddq_u32(w5_0,k),old5=a5;
w6_0=vsha256su1q_u32(vsha256su0q_u32(w6_0,w6_1),w6_2,w6_3);
uint32x4_t kw6=vaddq_u32(w6_0,k),old6=a6;
w7_0=vsha256su1q_u32(vsha256su0q_u32(w7_0,w7_1),w7_2,w7_3);
uint32x4_t kw7=vaddq_u32(w7_0,k),old7=a7;
a0=vsha256hq_u32(a0,b0,kw0);
a1=vsha256hq_u32(a1,b1,kw1);
a2=vsha256hq_u32(a2,b2,kw2);
a3=vsha256hq_u32(a3,b3,kw3);
a4=vsha256hq_u32(a4,b4,kw4);
a5=vsha256hq_u32(a5,b5,kw5);
a6=vsha256hq_u32(a6,b6,kw6);
a7=vsha256hq_u32(a7,b7,kw7);
b0=vsha256h2q_u32(b0,old0,kw0);
b1=vsha256h2q_u32(b1,old1,kw1);
b2=vsha256h2q_u32(b2,old2,kw2);
b3=vsha256h2q_u32(b3,old3,kw3);
b4=vsha256h2q_u32(b4,old4,kw4);
b5=vsha256h2q_u32(b5,old5,kw5);
b6=vsha256h2q_u32(b6,old6,kw6);
b7=vsha256h2q_u32(b7,old7,kw7);
}
{
uint32x4_t k=vld1q_u32(K+52);
w0_1=vsha256su1q_u32(vsha256su0q_u32(w0_1,w0_2),w0_3,w0_0);
uint32x4_t kw0=vaddq_u32(w0_1,k),old0=a0;
w1_1=vsha256su1q_u32(vsha256su0q_u32(w1_1,w1_2),w1_3,w1_0);
uint32x4_t kw1=vaddq_u32(w1_1,k),old1=a1;
w2_1=vsha256su1q_u32(vsha256su0q_u32(w2_1,w2_2),w2_3,w2_0);
uint32x4_t kw2=vaddq_u32(w2_1,k),old2=a2;
w3_1=vsha256su1q_u32(vsha256su0q_u32(w3_1,w3_2),w3_3,w3_0);
uint32x4_t kw3=vaddq_u32(w3_1,k),old3=a3;
w4_1=vsha256su1q_u32(vsha256su0q_u32(w4_1,w4_2),w4_3,w4_0);
uint32x4_t kw4=vaddq_u32(w4_1,k),old4=a4;
w5_1=vsha256su1q_u32(vsha256su0q_u32(w5_1,w5_2),w5_3,w5_0);
uint32x4_t kw5=vaddq_u32(w5_1,k),old5=a5;
w6_1=vsha256su1q_u32(vsha256su0q_u32(w6_1,w6_2),w6_3,w6_0);
uint32x4_t kw6=vaddq_u32(w6_1,k),old6=a6;
w7_1=vsha256su1q_u32(vsha256su0q_u32(w7_1,w7_2),w7_3,w7_0);
uint32x4_t kw7=vaddq_u32(w7_1,k),old7=a7;
a0=vsha256hq_u32(a0,b0,kw0);
a1=vsha256hq_u32(a1,b1,kw1);
a2=vsha256hq_u32(a2,b2,kw2);
a3=vsha256hq_u32(a3,b3,kw3);
a4=vsha256hq_u32(a4,b4,kw4);
a5=vsha256hq_u32(a5,b5,kw5);
a6=vsha256hq_u32(a6,b6,kw6);
a7=vsha256hq_u32(a7,b7,kw7);
b0=vsha256h2q_u32(b0,old0,kw0);
b1=vsha256h2q_u32(b1,old1,kw1);
b2=vsha256h2q_u32(b2,old2,kw2);
b3=vsha256h2q_u32(b3,old3,kw3);
b4=vsha256h2q_u32(b4,old4,kw4);
b5=vsha256h2q_u32(b5,old5,kw5);
b6=vsha256h2q_u32(b6,old6,kw6);
b7=vsha256h2q_u32(b7,old7,kw7);
}
{
uint32x4_t k=vld1q_u32(K+56);
w0_2=vsha256su1q_u32(vsha256su0q_u32(w0_2,w0_3),w0_0,w0_1);
uint32x4_t kw0=vaddq_u32(w0_2,k),old0=a0;
w1_2=vsha256su1q_u32(vsha256su0q_u32(w1_2,w1_3),w1_0,w1_1);
uint32x4_t kw1=vaddq_u32(w1_2,k),old1=a1;
w2_2=vsha256su1q_u32(vsha256su0q_u32(w2_2,w2_3),w2_0,w2_1);
uint32x4_t kw2=vaddq_u32(w2_2,k),old2=a2;
w3_2=vsha256su1q_u32(vsha256su0q_u32(w3_2,w3_3),w3_0,w3_1);
uint32x4_t kw3=vaddq_u32(w3_2,k),old3=a3;
w4_2=vsha256su1q_u32(vsha256su0q_u32(w4_2,w4_3),w4_0,w4_1);
uint32x4_t kw4=vaddq_u32(w4_2,k),old4=a4;
w5_2=vsha256su1q_u32(vsha256su0q_u32(w5_2,w5_3),w5_0,w5_1);
uint32x4_t kw5=vaddq_u32(w5_2,k),old5=a5;
w6_2=vsha256su1q_u32(vsha256su0q_u32(w6_2,w6_3),w6_0,w6_1);
uint32x4_t kw6=vaddq_u32(w6_2,k),old6=a6;
w7_2=vsha256su1q_u32(vsha256su0q_u32(w7_2,w7_3),w7_0,w7_1);
uint32x4_t kw7=vaddq_u32(w7_2,k),old7=a7;
a0=vsha256hq_u32(a0,b0,kw0);
a1=vsha256hq_u32(a1,b1,kw1);
a2=vsha256hq_u32(a2,b2,kw2);
a3=vsha256hq_u32(a3,b3,kw3);
a4=vsha256hq_u32(a4,b4,kw4);
a5=vsha256hq_u32(a5,b5,kw5);
a6=vsha256hq_u32(a6,b6,kw6);
a7=vsha256hq_u32(a7,b7,kw7);
b0=vsha256h2q_u32(b0,old0,kw0);
b1=vsha256h2q_u32(b1,old1,kw1);
b2=vsha256h2q_u32(b2,old2,kw2);
b3=vsha256h2q_u32(b3,old3,kw3);
b4=vsha256h2q_u32(b4,old4,kw4);
b5=vsha256h2q_u32(b5,old5,kw5);
b6=vsha256h2q_u32(b6,old6,kw6);
b7=vsha256h2q_u32(b7,old7,kw7);
}
{
uint32x4_t k=vld1q_u32(K+60);
w0_3=vsha256su1q_u32(vsha256su0q_u32(w0_3,w0_0),w0_1,w0_2);
uint32x4_t kw0=vaddq_u32(w0_3,k),old0=a0;
w1_3=vsha256su1q_u32(vsha256su0q_u32(w1_3,w1_0),w1_1,w1_2);
uint32x4_t kw1=vaddq_u32(w1_3,k),old1=a1;
w2_3=vsha256su1q_u32(vsha256su0q_u32(w2_3,w2_0),w2_1,w2_2);
uint32x4_t kw2=vaddq_u32(w2_3,k),old2=a2;
w3_3=vsha256su1q_u32(vsha256su0q_u32(w3_3,w3_0),w3_1,w3_2);
uint32x4_t kw3=vaddq_u32(w3_3,k),old3=a3;
w4_3=vsha256su1q_u32(vsha256su0q_u32(w4_3,w4_0),w4_1,w4_2);
uint32x4_t kw4=vaddq_u32(w4_3,k),old4=a4;
w5_3=vsha256su1q_u32(vsha256su0q_u32(w5_3,w5_0),w5_1,w5_2);
uint32x4_t kw5=vaddq_u32(w5_3,k),old5=a5;
w6_3=vsha256su1q_u32(vsha256su0q_u32(w6_3,w6_0),w6_1,w6_2);
uint32x4_t kw6=vaddq_u32(w6_3,k),old6=a6;
w7_3=vsha256su1q_u32(vsha256su0q_u32(w7_3,w7_0),w7_1,w7_2);
uint32x4_t kw7=vaddq_u32(w7_3,k),old7=a7;
a0=vsha256hq_u32(a0,b0,kw0);
a1=vsha256hq_u32(a1,b1,kw1);
a2=vsha256hq_u32(a2,b2,kw2);
a3=vsha256hq_u32(a3,b3,kw3);
a4=vsha256hq_u32(a4,b4,kw4);
a5=vsha256hq_u32(a5,b5,kw5);
a6=vsha256hq_u32(a6,b6,kw6);
a7=vsha256hq_u32(a7,b7,kw7);
b0=vsha256h2q_u32(b0,old0,kw0);
b1=vsha256h2q_u32(b1,old1,kw1);
b2=vsha256h2q_u32(b2,old2,kw2);
b3=vsha256h2q_u32(b3,old3,kw3);
b4=vsha256h2q_u32(b4,old4,kw4);
b5=vsha256h2q_u32(b5,old5,kw5);
b6=vsha256h2q_u32(b6,old6,kw6);
b7=vsha256h2q_u32(b7,old7,kw7);
}
result[0]=(State){vaddq_u32(a0,p->mid.a),vaddq_u32(b0,p->mid.b)};
result[1]=(State){vaddq_u32(a1,p->mid.a),vaddq_u32(b1,p->mid.b)};
result[2]=(State){vaddq_u32(a2,p->mid.a),vaddq_u32(b2,p->mid.b)};
result[3]=(State){vaddq_u32(a3,p->mid.a),vaddq_u32(b3,p->mid.b)};
result[4]=(State){vaddq_u32(a4,p->mid.a),vaddq_u32(b4,p->mid.b)};
result[5]=(State){vaddq_u32(a5,p->mid.a),vaddq_u32(b5,p->mid.b)};
result[6]=(State){vaddq_u32(a6,p->mid.a),vaddq_u32(b6,p->mid.b)};
result[7]=(State){vaddq_u32(a7,p->mid.a),vaddq_u32(b7,p->mid.b)};
}
static inline unsigned batch_outer8(const NodePrepared *p,const State *first,uint32_t cutoff,State *result) {
uint32x4_t a0=p->iv.a,b0=p->iv.b;
uint32x4_t w0_0=first[0].a;
uint32x4_t w0_1=first[0].b;
uint32x4_t w0_2=p->pad;
uint32x4_t w0_3=p->len32;
uint32x4_t a1=p->iv.a,b1=p->iv.b;
uint32x4_t w1_0=first[1].a;
uint32x4_t w1_1=first[1].b;
uint32x4_t w1_2=p->pad;
uint32x4_t w1_3=p->len32;
uint32x4_t a2=p->iv.a,b2=p->iv.b;
uint32x4_t w2_0=first[2].a;
uint32x4_t w2_1=first[2].b;
uint32x4_t w2_2=p->pad;
uint32x4_t w2_3=p->len32;
uint32x4_t a3=p->iv.a,b3=p->iv.b;
uint32x4_t w3_0=first[3].a;
uint32x4_t w3_1=first[3].b;
uint32x4_t w3_2=p->pad;
uint32x4_t w3_3=p->len32;
uint32x4_t a4=p->iv.a,b4=p->iv.b;
uint32x4_t w4_0=first[4].a;
uint32x4_t w4_1=first[4].b;
uint32x4_t w4_2=p->pad;
uint32x4_t w4_3=p->len32;
uint32x4_t a5=p->iv.a,b5=p->iv.b;
uint32x4_t w5_0=first[5].a;
uint32x4_t w5_1=first[5].b;
uint32x4_t w5_2=p->pad;
uint32x4_t w5_3=p->len32;
uint32x4_t a6=p->iv.a,b6=p->iv.b;
uint32x4_t w6_0=first[6].a;
uint32x4_t w6_1=first[6].b;
uint32x4_t w6_2=p->pad;
uint32x4_t w6_3=p->len32;
uint32x4_t a7=p->iv.a,b7=p->iv.b;
uint32x4_t w7_0=first[7].a;
uint32x4_t w7_1=first[7].b;
uint32x4_t w7_2=p->pad;
uint32x4_t w7_3=p->len32;
{
uint32x4_t k=vld1q_u32(K+0);
uint32x4_t kw0=vaddq_u32(w0_0,k),old0=a0;
uint32x4_t kw1=vaddq_u32(w1_0,k),old1=a1;
uint32x4_t kw2=vaddq_u32(w2_0,k),old2=a2;
uint32x4_t kw3=vaddq_u32(w3_0,k),old3=a3;
uint32x4_t kw4=vaddq_u32(w4_0,k),old4=a4;
uint32x4_t kw5=vaddq_u32(w5_0,k),old5=a5;
uint32x4_t kw6=vaddq_u32(w6_0,k),old6=a6;
uint32x4_t kw7=vaddq_u32(w7_0,k),old7=a7;
a0=vsha256hq_u32(a0,b0,kw0);
a1=vsha256hq_u32(a1,b1,kw1);
a2=vsha256hq_u32(a2,b2,kw2);
a3=vsha256hq_u32(a3,b3,kw3);
a4=vsha256hq_u32(a4,b4,kw4);
a5=vsha256hq_u32(a5,b5,kw5);
a6=vsha256hq_u32(a6,b6,kw6);
a7=vsha256hq_u32(a7,b7,kw7);
b0=vsha256h2q_u32(b0,old0,kw0);
b1=vsha256h2q_u32(b1,old1,kw1);
b2=vsha256h2q_u32(b2,old2,kw2);
b3=vsha256h2q_u32(b3,old3,kw3);
b4=vsha256h2q_u32(b4,old4,kw4);
b5=vsha256h2q_u32(b5,old5,kw5);
b6=vsha256h2q_u32(b6,old6,kw6);
b7=vsha256h2q_u32(b7,old7,kw7);
}
{
uint32x4_t k=vld1q_u32(K+4);
uint32x4_t kw0=vaddq_u32(w0_1,k),old0=a0;
uint32x4_t kw1=vaddq_u32(w1_1,k),old1=a1;
uint32x4_t kw2=vaddq_u32(w2_1,k),old2=a2;
uint32x4_t kw3=vaddq_u32(w3_1,k),old3=a3;
uint32x4_t kw4=vaddq_u32(w4_1,k),old4=a4;
uint32x4_t kw5=vaddq_u32(w5_1,k),old5=a5;
uint32x4_t kw6=vaddq_u32(w6_1,k),old6=a6;
uint32x4_t kw7=vaddq_u32(w7_1,k),old7=a7;
a0=vsha256hq_u32(a0,b0,kw0);
a1=vsha256hq_u32(a1,b1,kw1);
a2=vsha256hq_u32(a2,b2,kw2);
a3=vsha256hq_u32(a3,b3,kw3);
a4=vsha256hq_u32(a4,b4,kw4);
a5=vsha256hq_u32(a5,b5,kw5);
a6=vsha256hq_u32(a6,b6,kw6);
a7=vsha256hq_u32(a7,b7,kw7);
b0=vsha256h2q_u32(b0,old0,kw0);
b1=vsha256h2q_u32(b1,old1,kw1);
b2=vsha256h2q_u32(b2,old2,kw2);
b3=vsha256h2q_u32(b3,old3,kw3);
b4=vsha256h2q_u32(b4,old4,kw4);
b5=vsha256h2q_u32(b5,old5,kw5);
b6=vsha256h2q_u32(b6,old6,kw6);
b7=vsha256h2q_u32(b7,old7,kw7);
}
{
uint32x4_t k=vld1q_u32(K+8);
uint32x4_t kw0=vaddq_u32(w0_2,k),old0=a0;
uint32x4_t kw1=vaddq_u32(w1_2,k),old1=a1;
uint32x4_t kw2=vaddq_u32(w2_2,k),old2=a2;
uint32x4_t kw3=vaddq_u32(w3_2,k),old3=a3;
uint32x4_t kw4=vaddq_u32(w4_2,k),old4=a4;
uint32x4_t kw5=vaddq_u32(w5_2,k),old5=a5;
uint32x4_t kw6=vaddq_u32(w6_2,k),old6=a6;
uint32x4_t kw7=vaddq_u32(w7_2,k),old7=a7;
a0=vsha256hq_u32(a0,b0,kw0);
a1=vsha256hq_u32(a1,b1,kw1);
a2=vsha256hq_u32(a2,b2,kw2);
a3=vsha256hq_u32(a3,b3,kw3);
a4=vsha256hq_u32(a4,b4,kw4);
a5=vsha256hq_u32(a5,b5,kw5);
a6=vsha256hq_u32(a6,b6,kw6);
a7=vsha256hq_u32(a7,b7,kw7);
b0=vsha256h2q_u32(b0,old0,kw0);
b1=vsha256h2q_u32(b1,old1,kw1);
b2=vsha256h2q_u32(b2,old2,kw2);
b3=vsha256h2q_u32(b3,old3,kw3);
b4=vsha256h2q_u32(b4,old4,kw4);
b5=vsha256h2q_u32(b5,old5,kw5);
b6=vsha256h2q_u32(b6,old6,kw6);
b7=vsha256h2q_u32(b7,old7,kw7);
}
{
uint32x4_t k=vld1q_u32(K+12);
uint32x4_t kw0=vaddq_u32(w0_3,k),old0=a0;
uint32x4_t kw1=vaddq_u32(w1_3,k),old1=a1;
uint32x4_t kw2=vaddq_u32(w2_3,k),old2=a2;
uint32x4_t kw3=vaddq_u32(w3_3,k),old3=a3;
uint32x4_t kw4=vaddq_u32(w4_3,k),old4=a4;
uint32x4_t kw5=vaddq_u32(w5_3,k),old5=a5;
uint32x4_t kw6=vaddq_u32(w6_3,k),old6=a6;
uint32x4_t kw7=vaddq_u32(w7_3,k),old7=a7;
a0=vsha256hq_u32(a0,b0,kw0);
a1=vsha256hq_u32(a1,b1,kw1);
a2=vsha256hq_u32(a2,b2,kw2);
a3=vsha256hq_u32(a3,b3,kw3);
a4=vsha256hq_u32(a4,b4,kw4);
a5=vsha256hq_u32(a5,b5,kw5);
a6=vsha256hq_u32(a6,b6,kw6);
a7=vsha256hq_u32(a7,b7,kw7);
b0=vsha256h2q_u32(b0,old0,kw0);
b1=vsha256h2q_u32(b1,old1,kw1);
b2=vsha256h2q_u32(b2,old2,kw2);
b3=vsha256h2q_u32(b3,old3,kw3);
b4=vsha256h2q_u32(b4,old4,kw4);
b5=vsha256h2q_u32(b5,old5,kw5);
b6=vsha256h2q_u32(b6,old6,kw6);
b7=vsha256h2q_u32(b7,old7,kw7);
}
{
uint32x4_t k=vld1q_u32(K+16);
w0_0=vsha256su1q_u32(vsha256su0q_u32(w0_0,w0_1),w0_2,w0_3);
uint32x4_t kw0=vaddq_u32(w0_0,k),old0=a0;
w1_0=vsha256su1q_u32(vsha256su0q_u32(w1_0,w1_1),w1_2,w1_3);
uint32x4_t kw1=vaddq_u32(w1_0,k),old1=a1;
w2_0=vsha256su1q_u32(vsha256su0q_u32(w2_0,w2_1),w2_2,w2_3);
uint32x4_t kw2=vaddq_u32(w2_0,k),old2=a2;
w3_0=vsha256su1q_u32(vsha256su0q_u32(w3_0,w3_1),w3_2,w3_3);
uint32x4_t kw3=vaddq_u32(w3_0,k),old3=a3;
w4_0=vsha256su1q_u32(vsha256su0q_u32(w4_0,w4_1),w4_2,w4_3);
uint32x4_t kw4=vaddq_u32(w4_0,k),old4=a4;
w5_0=vsha256su1q_u32(vsha256su0q_u32(w5_0,w5_1),w5_2,w5_3);
uint32x4_t kw5=vaddq_u32(w5_0,k),old5=a5;
w6_0=vsha256su1q_u32(vsha256su0q_u32(w6_0,w6_1),w6_2,w6_3);
uint32x4_t kw6=vaddq_u32(w6_0,k),old6=a6;
w7_0=vsha256su1q_u32(vsha256su0q_u32(w7_0,w7_1),w7_2,w7_3);
uint32x4_t kw7=vaddq_u32(w7_0,k),old7=a7;
a0=vsha256hq_u32(a0,b0,kw0);
a1=vsha256hq_u32(a1,b1,kw1);
a2=vsha256hq_u32(a2,b2,kw2);
a3=vsha256hq_u32(a3,b3,kw3);
a4=vsha256hq_u32(a4,b4,kw4);
a5=vsha256hq_u32(a5,b5,kw5);
a6=vsha256hq_u32(a6,b6,kw6);
a7=vsha256hq_u32(a7,b7,kw7);
b0=vsha256h2q_u32(b0,old0,kw0);
b1=vsha256h2q_u32(b1,old1,kw1);
b2=vsha256h2q_u32(b2,old2,kw2);
b3=vsha256h2q_u32(b3,old3,kw3);
b4=vsha256h2q_u32(b4,old4,kw4);
b5=vsha256h2q_u32(b5,old5,kw5);
b6=vsha256h2q_u32(b6,old6,kw6);
b7=vsha256h2q_u32(b7,old7,kw7);
}
{
uint32x4_t k=vld1q_u32(K+20);
w0_1=vsha256su1q_u32(vsha256su0q_u32(w0_1,w0_2),w0_3,w0_0);
uint32x4_t kw0=vaddq_u32(w0_1,k),old0=a0;
w1_1=vsha256su1q_u32(vsha256su0q_u32(w1_1,w1_2),w1_3,w1_0);
uint32x4_t kw1=vaddq_u32(w1_1,k),old1=a1;
w2_1=vsha256su1q_u32(vsha256su0q_u32(w2_1,w2_2),w2_3,w2_0);
uint32x4_t kw2=vaddq_u32(w2_1,k),old2=a2;
w3_1=vsha256su1q_u32(vsha256su0q_u32(w3_1,w3_2),w3_3,w3_0);
uint32x4_t kw3=vaddq_u32(w3_1,k),old3=a3;
w4_1=vsha256su1q_u32(vsha256su0q_u32(w4_1,w4_2),w4_3,w4_0);
uint32x4_t kw4=vaddq_u32(w4_1,k),old4=a4;
w5_1=vsha256su1q_u32(vsha256su0q_u32(w5_1,w5_2),w5_3,w5_0);
uint32x4_t kw5=vaddq_u32(w5_1,k),old5=a5;
w6_1=vsha256su1q_u32(vsha256su0q_u32(w6_1,w6_2),w6_3,w6_0);
uint32x4_t kw6=vaddq_u32(w6_1,k),old6=a6;
w7_1=vsha256su1q_u32(vsha256su0q_u32(w7_1,w7_2),w7_3,w7_0);
uint32x4_t kw7=vaddq_u32(w7_1,k),old7=a7;
a0=vsha256hq_u32(a0,b0,kw0);
a1=vsha256hq_u32(a1,b1,kw1);
a2=vsha256hq_u32(a2,b2,kw2);
a3=vsha256hq_u32(a3,b3,kw3);
a4=vsha256hq_u32(a4,b4,kw4);
a5=vsha256hq_u32(a5,b5,kw5);
a6=vsha256hq_u32(a6,b6,kw6);
a7=vsha256hq_u32(a7,b7,kw7);
b0=vsha256h2q_u32(b0,old0,kw0);
b1=vsha256h2q_u32(b1,old1,kw1);
b2=vsha256h2q_u32(b2,old2,kw2);
b3=vsha256h2q_u32(b3,old3,kw3);
b4=vsha256h2q_u32(b4,old4,kw4);
b5=vsha256h2q_u32(b5,old5,kw5);
b6=vsha256h2q_u32(b6,old6,kw6);
b7=vsha256h2q_u32(b7,old7,kw7);
}
{
uint32x4_t k=vld1q_u32(K+24);
w0_2=vsha256su1q_u32(vsha256su0q_u32(w0_2,w0_3),w0_0,w0_1);
uint32x4_t kw0=vaddq_u32(w0_2,k),old0=a0;
w1_2=vsha256su1q_u32(vsha256su0q_u32(w1_2,w1_3),w1_0,w1_1);
uint32x4_t kw1=vaddq_u32(w1_2,k),old1=a1;
w2_2=vsha256su1q_u32(vsha256su0q_u32(w2_2,w2_3),w2_0,w2_1);
uint32x4_t kw2=vaddq_u32(w2_2,k),old2=a2;
w3_2=vsha256su1q_u32(vsha256su0q_u32(w3_2,w3_3),w3_0,w3_1);
uint32x4_t kw3=vaddq_u32(w3_2,k),old3=a3;
w4_2=vsha256su1q_u32(vsha256su0q_u32(w4_2,w4_3),w4_0,w4_1);
uint32x4_t kw4=vaddq_u32(w4_2,k),old4=a4;
w5_2=vsha256su1q_u32(vsha256su0q_u32(w5_2,w5_3),w5_0,w5_1);
uint32x4_t kw5=vaddq_u32(w5_2,k),old5=a5;
w6_2=vsha256su1q_u32(vsha256su0q_u32(w6_2,w6_3),w6_0,w6_1);
uint32x4_t kw6=vaddq_u32(w6_2,k),old6=a6;
w7_2=vsha256su1q_u32(vsha256su0q_u32(w7_2,w7_3),w7_0,w7_1);
uint32x4_t kw7=vaddq_u32(w7_2,k),old7=a7;
a0=vsha256hq_u32(a0,b0,kw0);
a1=vsha256hq_u32(a1,b1,kw1);
a2=vsha256hq_u32(a2,b2,kw2);
a3=vsha256hq_u32(a3,b3,kw3);
a4=vsha256hq_u32(a4,b4,kw4);
a5=vsha256hq_u32(a5,b5,kw5);
a6=vsha256hq_u32(a6,b6,kw6);
a7=vsha256hq_u32(a7,b7,kw7);
b0=vsha256h2q_u32(b0,old0,kw0);
b1=vsha256h2q_u32(b1,old1,kw1);
b2=vsha256h2q_u32(b2,old2,kw2);
b3=vsha256h2q_u32(b3,old3,kw3);
b4=vsha256h2q_u32(b4,old4,kw4);
b5=vsha256h2q_u32(b5,old5,kw5);
b6=vsha256h2q_u32(b6,old6,kw6);
b7=vsha256h2q_u32(b7,old7,kw7);
}
{
uint32x4_t k=vld1q_u32(K+28);
w0_3=vsha256su1q_u32(vsha256su0q_u32(w0_3,w0_0),w0_1,w0_2);
uint32x4_t kw0=vaddq_u32(w0_3,k),old0=a0;
w1_3=vsha256su1q_u32(vsha256su0q_u32(w1_3,w1_0),w1_1,w1_2);
uint32x4_t kw1=vaddq_u32(w1_3,k),old1=a1;
w2_3=vsha256su1q_u32(vsha256su0q_u32(w2_3,w2_0),w2_1,w2_2);
uint32x4_t kw2=vaddq_u32(w2_3,k),old2=a2;
w3_3=vsha256su1q_u32(vsha256su0q_u32(w3_3,w3_0),w3_1,w3_2);
uint32x4_t kw3=vaddq_u32(w3_3,k),old3=a3;
w4_3=vsha256su1q_u32(vsha256su0q_u32(w4_3,w4_0),w4_1,w4_2);
uint32x4_t kw4=vaddq_u32(w4_3,k),old4=a4;
w5_3=vsha256su1q_u32(vsha256su0q_u32(w5_3,w5_0),w5_1,w5_2);
uint32x4_t kw5=vaddq_u32(w5_3,k),old5=a5;
w6_3=vsha256su1q_u32(vsha256su0q_u32(w6_3,w6_0),w6_1,w6_2);
uint32x4_t kw6=vaddq_u32(w6_3,k),old6=a6;
w7_3=vsha256su1q_u32(vsha256su0q_u32(w7_3,w7_0),w7_1,w7_2);
uint32x4_t kw7=vaddq_u32(w7_3,k),old7=a7;
a0=vsha256hq_u32(a0,b0,kw0);
a1=vsha256hq_u32(a1,b1,kw1);
a2=vsha256hq_u32(a2,b2,kw2);
a3=vsha256hq_u32(a3,b3,kw3);
a4=vsha256hq_u32(a4,b4,kw4);
a5=vsha256hq_u32(a5,b5,kw5);
a6=vsha256hq_u32(a6,b6,kw6);
a7=vsha256hq_u32(a7,b7,kw7);
b0=vsha256h2q_u32(b0,old0,kw0);
b1=vsha256h2q_u32(b1,old1,kw1);
b2=vsha256h2q_u32(b2,old2,kw2);
b3=vsha256h2q_u32(b3,old3,kw3);
b4=vsha256h2q_u32(b4,old4,kw4);
b5=vsha256h2q_u32(b5,old5,kw5);
b6=vsha256h2q_u32(b6,old6,kw6);
b7=vsha256h2q_u32(b7,old7,kw7);
}
{
uint32x4_t k=vld1q_u32(K+32);
w0_0=vsha256su1q_u32(vsha256su0q_u32(w0_0,w0_1),w0_2,w0_3);
uint32x4_t kw0=vaddq_u32(w0_0,k),old0=a0;
w1_0=vsha256su1q_u32(vsha256su0q_u32(w1_0,w1_1),w1_2,w1_3);
uint32x4_t kw1=vaddq_u32(w1_0,k),old1=a1;
w2_0=vsha256su1q_u32(vsha256su0q_u32(w2_0,w2_1),w2_2,w2_3);
uint32x4_t kw2=vaddq_u32(w2_0,k),old2=a2;
w3_0=vsha256su1q_u32(vsha256su0q_u32(w3_0,w3_1),w3_2,w3_3);
uint32x4_t kw3=vaddq_u32(w3_0,k),old3=a3;
w4_0=vsha256su1q_u32(vsha256su0q_u32(w4_0,w4_1),w4_2,w4_3);
uint32x4_t kw4=vaddq_u32(w4_0,k),old4=a4;
w5_0=vsha256su1q_u32(vsha256su0q_u32(w5_0,w5_1),w5_2,w5_3);
uint32x4_t kw5=vaddq_u32(w5_0,k),old5=a5;
w6_0=vsha256su1q_u32(vsha256su0q_u32(w6_0,w6_1),w6_2,w6_3);
uint32x4_t kw6=vaddq_u32(w6_0,k),old6=a6;
w7_0=vsha256su1q_u32(vsha256su0q_u32(w7_0,w7_1),w7_2,w7_3);
uint32x4_t kw7=vaddq_u32(w7_0,k),old7=a7;
a0=vsha256hq_u32(a0,b0,kw0);
a1=vsha256hq_u32(a1,b1,kw1);
a2=vsha256hq_u32(a2,b2,kw2);
a3=vsha256hq_u32(a3,b3,kw3);
a4=vsha256hq_u32(a4,b4,kw4);
a5=vsha256hq_u32(a5,b5,kw5);
a6=vsha256hq_u32(a6,b6,kw6);
a7=vsha256hq_u32(a7,b7,kw7);
b0=vsha256h2q_u32(b0,old0,kw0);
b1=vsha256h2q_u32(b1,old1,kw1);
b2=vsha256h2q_u32(b2,old2,kw2);
b3=vsha256h2q_u32(b3,old3,kw3);
b4=vsha256h2q_u32(b4,old4,kw4);
b5=vsha256h2q_u32(b5,old5,kw5);
b6=vsha256h2q_u32(b6,old6,kw6);
b7=vsha256h2q_u32(b7,old7,kw7);
}
{
uint32x4_t k=vld1q_u32(K+36);
w0_1=vsha256su1q_u32(vsha256su0q_u32(w0_1,w0_2),w0_3,w0_0);
uint32x4_t kw0=vaddq_u32(w0_1,k),old0=a0;
w1_1=vsha256su1q_u32(vsha256su0q_u32(w1_1,w1_2),w1_3,w1_0);
uint32x4_t kw1=vaddq_u32(w1_1,k),old1=a1;
w2_1=vsha256su1q_u32(vsha256su0q_u32(w2_1,w2_2),w2_3,w2_0);
uint32x4_t kw2=vaddq_u32(w2_1,k),old2=a2;
w3_1=vsha256su1q_u32(vsha256su0q_u32(w3_1,w3_2),w3_3,w3_0);
uint32x4_t kw3=vaddq_u32(w3_1,k),old3=a3;
w4_1=vsha256su1q_u32(vsha256su0q_u32(w4_1,w4_2),w4_3,w4_0);
uint32x4_t kw4=vaddq_u32(w4_1,k),old4=a4;
w5_1=vsha256su1q_u32(vsha256su0q_u32(w5_1,w5_2),w5_3,w5_0);
uint32x4_t kw5=vaddq_u32(w5_1,k),old5=a5;
w6_1=vsha256su1q_u32(vsha256su0q_u32(w6_1,w6_2),w6_3,w6_0);
uint32x4_t kw6=vaddq_u32(w6_1,k),old6=a6;
w7_1=vsha256su1q_u32(vsha256su0q_u32(w7_1,w7_2),w7_3,w7_0);
uint32x4_t kw7=vaddq_u32(w7_1,k),old7=a7;
a0=vsha256hq_u32(a0,b0,kw0);
a1=vsha256hq_u32(a1,b1,kw1);
a2=vsha256hq_u32(a2,b2,kw2);
a3=vsha256hq_u32(a3,b3,kw3);
a4=vsha256hq_u32(a4,b4,kw4);
a5=vsha256hq_u32(a5,b5,kw5);
a6=vsha256hq_u32(a6,b6,kw6);
a7=vsha256hq_u32(a7,b7,kw7);
b0=vsha256h2q_u32(b0,old0,kw0);
b1=vsha256h2q_u32(b1,old1,kw1);
b2=vsha256h2q_u32(b2,old2,kw2);
b3=vsha256h2q_u32(b3,old3,kw3);
b4=vsha256h2q_u32(b4,old4,kw4);
b5=vsha256h2q_u32(b5,old5,kw5);
b6=vsha256h2q_u32(b6,old6,kw6);
b7=vsha256h2q_u32(b7,old7,kw7);
}
{
uint32x4_t k=vld1q_u32(K+40);
w0_2=vsha256su1q_u32(vsha256su0q_u32(w0_2,w0_3),w0_0,w0_1);
uint32x4_t kw0=vaddq_u32(w0_2,k),old0=a0;
w1_2=vsha256su1q_u32(vsha256su0q_u32(w1_2,w1_3),w1_0,w1_1);
uint32x4_t kw1=vaddq_u32(w1_2,k),old1=a1;
w2_2=vsha256su1q_u32(vsha256su0q_u32(w2_2,w2_3),w2_0,w2_1);
uint32x4_t kw2=vaddq_u32(w2_2,k),old2=a2;
w3_2=vsha256su1q_u32(vsha256su0q_u32(w3_2,w3_3),w3_0,w3_1);
uint32x4_t kw3=vaddq_u32(w3_2,k),old3=a3;
w4_2=vsha256su1q_u32(vsha256su0q_u32(w4_2,w4_3),w4_0,w4_1);
uint32x4_t kw4=vaddq_u32(w4_2,k),old4=a4;
w5_2=vsha256su1q_u32(vsha256su0q_u32(w5_2,w5_3),w5_0,w5_1);
uint32x4_t kw5=vaddq_u32(w5_2,k),old5=a5;
w6_2=vsha256su1q_u32(vsha256su0q_u32(w6_2,w6_3),w6_0,w6_1);
uint32x4_t kw6=vaddq_u32(w6_2,k),old6=a6;
w7_2=vsha256su1q_u32(vsha256su0q_u32(w7_2,w7_3),w7_0,w7_1);
uint32x4_t kw7=vaddq_u32(w7_2,k),old7=a7;
a0=vsha256hq_u32(a0,b0,kw0);
a1=vsha256hq_u32(a1,b1,kw1);
a2=vsha256hq_u32(a2,b2,kw2);
a3=vsha256hq_u32(a3,b3,kw3);
a4=vsha256hq_u32(a4,b4,kw4);
a5=vsha256hq_u32(a5,b5,kw5);
a6=vsha256hq_u32(a6,b6,kw6);
a7=vsha256hq_u32(a7,b7,kw7);
b0=vsha256h2q_u32(b0,old0,kw0);
b1=vsha256h2q_u32(b1,old1,kw1);
b2=vsha256h2q_u32(b2,old2,kw2);
b3=vsha256h2q_u32(b3,old3,kw3);
b4=vsha256h2q_u32(b4,old4,kw4);
b5=vsha256h2q_u32(b5,old5,kw5);
b6=vsha256h2q_u32(b6,old6,kw6);
b7=vsha256h2q_u32(b7,old7,kw7);
}
{
uint32x4_t k=vld1q_u32(K+44);
w0_3=vsha256su1q_u32(vsha256su0q_u32(w0_3,w0_0),w0_1,w0_2);
uint32x4_t kw0=vaddq_u32(w0_3,k),old0=a0;
w1_3=vsha256su1q_u32(vsha256su0q_u32(w1_3,w1_0),w1_1,w1_2);
uint32x4_t kw1=vaddq_u32(w1_3,k),old1=a1;
w2_3=vsha256su1q_u32(vsha256su0q_u32(w2_3,w2_0),w2_1,w2_2);
uint32x4_t kw2=vaddq_u32(w2_3,k),old2=a2;
w3_3=vsha256su1q_u32(vsha256su0q_u32(w3_3,w3_0),w3_1,w3_2);
uint32x4_t kw3=vaddq_u32(w3_3,k),old3=a3;
w4_3=vsha256su1q_u32(vsha256su0q_u32(w4_3,w4_0),w4_1,w4_2);
uint32x4_t kw4=vaddq_u32(w4_3,k),old4=a4;
w5_3=vsha256su1q_u32(vsha256su0q_u32(w5_3,w5_0),w5_1,w5_2);
uint32x4_t kw5=vaddq_u32(w5_3,k),old5=a5;
w6_3=vsha256su1q_u32(vsha256su0q_u32(w6_3,w6_0),w6_1,w6_2);
uint32x4_t kw6=vaddq_u32(w6_3,k),old6=a6;
w7_3=vsha256su1q_u32(vsha256su0q_u32(w7_3,w7_0),w7_1,w7_2);
uint32x4_t kw7=vaddq_u32(w7_3,k),old7=a7;
a0=vsha256hq_u32(a0,b0,kw0);
a1=vsha256hq_u32(a1,b1,kw1);
a2=vsha256hq_u32(a2,b2,kw2);
a3=vsha256hq_u32(a3,b3,kw3);
a4=vsha256hq_u32(a4,b4,kw4);
a5=vsha256hq_u32(a5,b5,kw5);
a6=vsha256hq_u32(a6,b6,kw6);
a7=vsha256hq_u32(a7,b7,kw7);
b0=vsha256h2q_u32(b0,old0,kw0);
b1=vsha256h2q_u32(b1,old1,kw1);
b2=vsha256h2q_u32(b2,old2,kw2);
b3=vsha256h2q_u32(b3,old3,kw3);
b4=vsha256h2q_u32(b4,old4,kw4);
b5=vsha256h2q_u32(b5,old5,kw5);
b6=vsha256h2q_u32(b6,old6,kw6);
b7=vsha256h2q_u32(b7,old7,kw7);
}
{
uint32x4_t k=vld1q_u32(K+48);
w0_0=vsha256su1q_u32(vsha256su0q_u32(w0_0,w0_1),w0_2,w0_3);
uint32x4_t kw0=vaddq_u32(w0_0,k),old0=a0;
w1_0=vsha256su1q_u32(vsha256su0q_u32(w1_0,w1_1),w1_2,w1_3);
uint32x4_t kw1=vaddq_u32(w1_0,k),old1=a1;
w2_0=vsha256su1q_u32(vsha256su0q_u32(w2_0,w2_1),w2_2,w2_3);
uint32x4_t kw2=vaddq_u32(w2_0,k),old2=a2;
w3_0=vsha256su1q_u32(vsha256su0q_u32(w3_0,w3_1),w3_2,w3_3);
uint32x4_t kw3=vaddq_u32(w3_0,k),old3=a3;
w4_0=vsha256su1q_u32(vsha256su0q_u32(w4_0,w4_1),w4_2,w4_3);
uint32x4_t kw4=vaddq_u32(w4_0,k),old4=a4;
w5_0=vsha256su1q_u32(vsha256su0q_u32(w5_0,w5_1),w5_2,w5_3);
uint32x4_t kw5=vaddq_u32(w5_0,k),old5=a5;
w6_0=vsha256su1q_u32(vsha256su0q_u32(w6_0,w6_1),w6_2,w6_3);
uint32x4_t kw6=vaddq_u32(w6_0,k),old6=a6;
w7_0=vsha256su1q_u32(vsha256su0q_u32(w7_0,w7_1),w7_2,w7_3);
uint32x4_t kw7=vaddq_u32(w7_0,k),old7=a7;
a0=vsha256hq_u32(a0,b0,kw0);
a1=vsha256hq_u32(a1,b1,kw1);
a2=vsha256hq_u32(a2,b2,kw2);
a3=vsha256hq_u32(a3,b3,kw3);
a4=vsha256hq_u32(a4,b4,kw4);
a5=vsha256hq_u32(a5,b5,kw5);
a6=vsha256hq_u32(a6,b6,kw6);
a7=vsha256hq_u32(a7,b7,kw7);
b0=vsha256h2q_u32(b0,old0,kw0);
b1=vsha256h2q_u32(b1,old1,kw1);
b2=vsha256h2q_u32(b2,old2,kw2);
b3=vsha256h2q_u32(b3,old3,kw3);
b4=vsha256h2q_u32(b4,old4,kw4);
b5=vsha256h2q_u32(b5,old5,kw5);
b6=vsha256h2q_u32(b6,old6,kw6);
b7=vsha256h2q_u32(b7,old7,kw7);
}
{
uint32x4_t k=vld1q_u32(K+52);
w0_1=vsha256su1q_u32(vsha256su0q_u32(w0_1,w0_2),w0_3,w0_0);
uint32x4_t kw0=vaddq_u32(w0_1,k),old0=a0;
w1_1=vsha256su1q_u32(vsha256su0q_u32(w1_1,w1_2),w1_3,w1_0);
uint32x4_t kw1=vaddq_u32(w1_1,k),old1=a1;
w2_1=vsha256su1q_u32(vsha256su0q_u32(w2_1,w2_2),w2_3,w2_0);
uint32x4_t kw2=vaddq_u32(w2_1,k),old2=a2;
w3_1=vsha256su1q_u32(vsha256su0q_u32(w3_1,w3_2),w3_3,w3_0);
uint32x4_t kw3=vaddq_u32(w3_1,k),old3=a3;
w4_1=vsha256su1q_u32(vsha256su0q_u32(w4_1,w4_2),w4_3,w4_0);
uint32x4_t kw4=vaddq_u32(w4_1,k),old4=a4;
w5_1=vsha256su1q_u32(vsha256su0q_u32(w5_1,w5_2),w5_3,w5_0);
uint32x4_t kw5=vaddq_u32(w5_1,k),old5=a5;
w6_1=vsha256su1q_u32(vsha256su0q_u32(w6_1,w6_2),w6_3,w6_0);
uint32x4_t kw6=vaddq_u32(w6_1,k),old6=a6;
w7_1=vsha256su1q_u32(vsha256su0q_u32(w7_1,w7_2),w7_3,w7_0);
uint32x4_t kw7=vaddq_u32(w7_1,k),old7=a7;
a0=vsha256hq_u32(a0,b0,kw0);
a1=vsha256hq_u32(a1,b1,kw1);
a2=vsha256hq_u32(a2,b2,kw2);
a3=vsha256hq_u32(a3,b3,kw3);
a4=vsha256hq_u32(a4,b4,kw4);
a5=vsha256hq_u32(a5,b5,kw5);
a6=vsha256hq_u32(a6,b6,kw6);
a7=vsha256hq_u32(a7,b7,kw7);
b0=vsha256h2q_u32(b0,old0,kw0);
b1=vsha256h2q_u32(b1,old1,kw1);
b2=vsha256h2q_u32(b2,old2,kw2);
b3=vsha256h2q_u32(b3,old3,kw3);
b4=vsha256h2q_u32(b4,old4,kw4);
b5=vsha256h2q_u32(b5,old5,kw5);
b6=vsha256h2q_u32(b6,old6,kw6);
b7=vsha256h2q_u32(b7,old7,kw7);
}
{
uint32x4_t k=vld1q_u32(K+56);
w0_2=vsha256su1q_u32(vsha256su0q_u32(w0_2,w0_3),w0_0,w0_1);
uint32x4_t kw0=vaddq_u32(w0_2,k),old0=a0;
w1_2=vsha256su1q_u32(vsha256su0q_u32(w1_2,w1_3),w1_0,w1_1);
uint32x4_t kw1=vaddq_u32(w1_2,k),old1=a1;
w2_2=vsha256su1q_u32(vsha256su0q_u32(w2_2,w2_3),w2_0,w2_1);
uint32x4_t kw2=vaddq_u32(w2_2,k),old2=a2;
w3_2=vsha256su1q_u32(vsha256su0q_u32(w3_2,w3_3),w3_0,w3_1);
uint32x4_t kw3=vaddq_u32(w3_2,k),old3=a3;
w4_2=vsha256su1q_u32(vsha256su0q_u32(w4_2,w4_3),w4_0,w4_1);
uint32x4_t kw4=vaddq_u32(w4_2,k),old4=a4;
w5_2=vsha256su1q_u32(vsha256su0q_u32(w5_2,w5_3),w5_0,w5_1);
uint32x4_t kw5=vaddq_u32(w5_2,k),old5=a5;
w6_2=vsha256su1q_u32(vsha256su0q_u32(w6_2,w6_3),w6_0,w6_1);
uint32x4_t kw6=vaddq_u32(w6_2,k),old6=a6;
w7_2=vsha256su1q_u32(vsha256su0q_u32(w7_2,w7_3),w7_0,w7_1);
uint32x4_t kw7=vaddq_u32(w7_2,k),old7=a7;
a0=vsha256hq_u32(a0,b0,kw0);
a1=vsha256hq_u32(a1,b1,kw1);
a2=vsha256hq_u32(a2,b2,kw2);
a3=vsha256hq_u32(a3,b3,kw3);
a4=vsha256hq_u32(a4,b4,kw4);
a5=vsha256hq_u32(a5,b5,kw5);
a6=vsha256hq_u32(a6,b6,kw6);
a7=vsha256hq_u32(a7,b7,kw7);
b0=vsha256h2q_u32(b0,old0,kw0);
b1=vsha256h2q_u32(b1,old1,kw1);
b2=vsha256h2q_u32(b2,old2,kw2);
b3=vsha256h2q_u32(b3,old3,kw3);
b4=vsha256h2q_u32(b4,old4,kw4);
b5=vsha256h2q_u32(b5,old5,kw5);
b6=vsha256h2q_u32(b6,old6,kw6);
b7=vsha256h2q_u32(b7,old7,kw7);
}
unsigned mask=0;
if(finish_exact(p->iv,a0,b0,w0_0,w0_1,w0_2,w0_3,cutoff,&result[0]))mask|=1u<<0;
if(finish_exact(p->iv,a1,b1,w1_0,w1_1,w1_2,w1_3,cutoff,&result[1]))mask|=1u<<1;
if(finish_exact(p->iv,a2,b2,w2_0,w2_1,w2_2,w2_3,cutoff,&result[2]))mask|=1u<<2;
if(finish_exact(p->iv,a3,b3,w3_0,w3_1,w3_2,w3_3,cutoff,&result[3]))mask|=1u<<3;
if(finish_exact(p->iv,a4,b4,w4_0,w4_1,w4_2,w4_3,cutoff,&result[4]))mask|=1u<<4;
if(finish_exact(p->iv,a5,b5,w5_0,w5_1,w5_2,w5_3,cutoff,&result[5]))mask|=1u<<5;
if(finish_exact(p->iv,a6,b6,w6_0,w6_1,w6_2,w6_3,cutoff,&result[6]))mask|=1u<<6;
if(finish_exact(p->iv,a7,b7,w7_0,w7_1,w7_2,w7_3,cutoff,&result[7]))mask|=1u<<7;
return mask;
}

static int scan8(const NodePrepared *p,uint32_t start,uint32_t count,const unsigned char *target,uint32_t cutoff,uint32_t *nonce,unsigned char *out,uint64_t *scanned,uint64_t *skipped){
 uint32_t i=0;
 for(;count-i>=8u;i+=8u){
  State first[8],final[8];batch_inner8(p,start+i,first);
  unsigned mask=batch_outer8(p,first,cutoff,final);
  if(!mask){*skipped+=8;*scanned=(uint64_t)i+8;continue;}
  for(unsigned j=0;j<8;j++){*scanned=(uint64_t)i+j+1;
   if(!(mask&(1u<<j))){++*skipped;continue;}
   unsigned char d[32];digest(final[j],d);
   if(cmp(d,target)<=0){*nonce=start+i+j;memcpy(out,d,32);return 1;}
  }
 }
 for(;i<count;++i){State first=node_inner(p,start+i),final;*scanned=(uint64_t)i+1;
  if(!outer_filter(p->iv,first,p->pad,p->len32,cutoff,&final)){++*skipped;continue;}
  unsigned char d[32];digest(final,d);if(cmp(d,target)<=0){*nonce=start+i;memcpy(out,d,32);return 1;}
 }return 0;
}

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
