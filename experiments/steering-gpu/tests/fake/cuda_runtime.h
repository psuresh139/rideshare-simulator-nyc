// A stand-in for CUDA so that the logic of rollout.cu can run on a machine without a card. It is not a compiler check and says nothing about speed.
// One block runs as 32 lanes that take turns. A lane runs until it reaches a __syncthreads, ballot or shuffle, then the next lane runs.
// If lanes meet at different places, or some leave early, the run stops. Lane order can be forward, backward or random, which exposes missing syncs.
#pragma once
#include <algorithm>
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <type_traits>
#include <vector>
#define __global__ static
#define __shared__ static
struct Index_ {int x;}; static Index_ threadIdx,blockIdx;
struct int2 {int x,y;}; static inline int2 make_int2(int a,int b){return {a,b};}
template<class T> static T min(T a,T b){return b<a?b:a;}
using std::ceil;
static inline int __ffs(unsigned x){return __builtin_ffs(int(x));}
extern "C" {int fake_order=0; long long fake_live=0,fake_meets=0;}

namespace fake {
constexpr int N=32; constexpr size_t STACK=128<<10;
static void *lane_sp[N],*home_sp; static char* stacks; static bool done[N]; static int here,line[N],turn[N]; alignas(16) static char box[2][N][16]; static void (*body)(void*); static void* arg;
#if defined(__aarch64__)
#ifdef __APPLE__
#define NAME "_fake_switch"
#else
#define NAME "fake_switch"
#endif
extern "C" void fake_switch(void** from,void* to);
asm(".text\n.p2align 2\n.globl " NAME "\n" NAME ":\n"
    "sub sp,sp,#160\n stp x19,x20,[sp]\n stp x21,x22,[sp,#16]\n stp x23,x24,[sp,#32]\n stp x25,x26,[sp,#48]\n stp x27,x28,[sp,#64]\n stp x29,x30,[sp,#80]\n"
    "stp d8,d9,[sp,#96]\n stp d10,d11,[sp,#112]\n stp d12,d13,[sp,#128]\n stp d14,d15,[sp,#144]\n mov x9,sp\n str x9,[x0]\n mov sp,x1\n"
    "ldp x19,x20,[sp]\n ldp x21,x22,[sp,#16]\n ldp x23,x24,[sp,#32]\n ldp x25,x26,[sp,#48]\n ldp x27,x28,[sp,#64]\n ldp x29,x30,[sp,#80]\n"
    "ldp d8,d9,[sp,#96]\n ldp d10,d11,[sp,#112]\n ldp d12,d13,[sp,#128]\n ldp d14,d15,[sp,#144]\n add sp,sp,#160\n ret\n");
static void* ready(char* top,void (*f)()){auto s=(void**)(((uintptr_t)top&~15ull)-160); memset(s,0,160); s[11]=(void*)f; return s;}
#elif defined(__x86_64__)
extern "C" void fake_switch(void** from,void* to);
asm(".text\n.globl fake_switch\nfake_switch:\n push %rbp\n push %rbx\n push %r12\n push %r13\n push %r14\n push %r15\n mov %rsp,(%rdi)\n mov %rsi,%rsp\n pop %r15\n pop %r14\n pop %r13\n pop %r12\n pop %rbx\n pop %rbp\n ret\n");
static void* ready(char* top,void (*f)()){auto s=(void**)(((uintptr_t)top&~15ull)-64); memset(s,0,64); s[6]=(void*)f; return s;}
#endif
static void leave(){fake_switch(&lane_sp[here],home_sp);}
static void enter(){body(arg); done[here]=true; leave(); abort();}
static void stop(const char* why){fprintf(stderr,"fake card: %s\n",why); abort();}
template<class T> static const char* meet(T mine,int at){
    static_assert(sizeof(T)<=16); int me=here,side=turn[me]++&1; memcpy(box[side][me],&mine,sizeof(T)); line[me]=at; leave(); threadIdx.x=me; return box[side][0];
}
template<class T> static T read(const char* b,int i){T v; memcpy(&v,b+16*i,sizeof(T)); return v;}
static void block(){
    if(!stacks) stacks=(char*)malloc(STACK*N);
    for(int i=0;i<N;i++){done[i]=false; turn[i]=0; lane_sp[i]=ready(stacks+STACK*(i+1),enter);}
    static uint64_t dice=88172645463325252ull;
    for(;;){
        int order[N]; for(int i=0;i<N;i++) order[i]=fake_order==1?N-1-i:i;
        if(fake_order==2) for(int i=N-1;i>0;i--){dice^=dice<<13;dice^=dice>>7;dice^=dice<<17; std::swap(order[i],order[dice%(i+1)]);}
        for(int i:order){here=i; threadIdx.x=i; fake_switch(&home_sp,lane_sp[i]);}
        int left=0; for(bool d:done) left+=!d;
        if(!left) return;
        if(left!=N) stop("some lanes left the kernel while others wait");
        for(int i=1;i<N;i++) if(line[i]!=line[0]||turn[i]!=turn[0]){fprintf(stderr,"lane 0 at line %d, lane %d at line %d\n",line[0],i,line[i]); stop("lanes meet at different places");}
        fake_meets++;
    }
}
template<class F> static void launch(int blocks,int lanes,F f){
    if(lanes!=N) stop("blocks must have 32 lanes"); arg=&f; body=[](void* p){(*(F*)p)();};
    for(int b=0;b<blocks;b++){blockIdx.x=b; block();}
}
static unsigned ballot(bool p,int at){auto b=meet<int>(p,at); unsigned m=0; for(int i=0;i<N;i++) m|=unsigned(read<int>(b,i))<<i; return m;}
}
#define __syncthreads() fake::meet<int>(0,__LINE__)
#define __ballot_sync(mask,p) fake::ballot(p,__LINE__)
#define __shfl_xor_sync(mask,v,h) fake::read<std::decay_t<decltype(v)>>(fake::meet<std::decay_t<decltype(v)>>(v,__LINE__),lane^(h))
#define __shfl_sync(mask,v,g) fake::read<std::decay_t<decltype(v)>>(fake::meet<std::decay_t<decltype(v)>>(v,__LINE__),(g)&31)

// Memory: every allocation starts as garbage and has guard bytes on both sides, checked when it is freed.
typedef int cudaError_t; enum {cudaSuccess=0}; enum cudaMemcpyKind {cudaMemcpyHostToDevice,cudaMemcpyDeviceToHost}; typedef int cudaEvent_t;
static const char* cudaGetErrorString(cudaError_t){return "error";}
static cudaError_t cudaMalloc(void** p,size_t n){char* b=(char*)malloc(n+128); if(!b) return 2; memset(b,0xA5,n+128); memcpy(b,&n,8); *p=b+64; fake_live++; return 0;}
static cudaError_t cudaFree(void* p){
    if(!p) return 0; char* b=(char*)p-64; size_t n; memcpy(&n,b,8);
    for(int i=8;i<64;i++) if((unsigned char)b[i]!=0xA5) fake::stop("write before an array");
    for(int i=0;i<64;i++) if((unsigned char)b[64+n+i]!=0xA5) fake::stop("write past an array");
    free(b); fake_live--; return 0;
}
static cudaError_t cudaMemcpy(void* to,const void* from,size_t n,cudaMemcpyKind){memcpy(to,from,n); return 0;}
static cudaError_t cudaMemset(void* p,int v,size_t n){memset(p,v,n); return 0;}
static cudaError_t cudaMemGetInfo(size_t* f,size_t* t){*f=*t=0; return 0;}
static cudaError_t cudaEventCreate(cudaEvent_t*){return 0;} static cudaError_t cudaEventRecord(cudaEvent_t){return 0;} static cudaError_t cudaEventSynchronize(cudaEvent_t){return 0;}
static cudaError_t cudaEventElapsedTime(float* ms,cudaEvent_t,cudaEvent_t){*ms=0; return 0;} static cudaError_t cudaEventDestroy(cudaEvent_t){return 0;} static cudaError_t cudaGetLastError(){return 0;}
