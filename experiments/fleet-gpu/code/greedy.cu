// Many 17:00 layouts of one evening at once. Rule: the oldest waiting rider takes the closest eligible free car on their app, lower ID on ties.
// One block of 32 threads runs one app of one layout. All 32 lanes walk through the same evening and only split the car comparisons.
// Free cars sit in chunks of 32, chained by neighbourhood of 64 street corners. Riders look at neighbourhoods nearest first and stop
// when no closer car is possible. A rider left waiting is later compared with newly freed cars only, which gives the same answer.
#include <cstdio>
#include <cstdint>
#include <cuda_runtime.h>
constexpr int LANES=32,TICKS=961,T0=61200,HI=68400,BLOCKS=128,SAVE=8;
struct Ask {double head,speed,frac,w; float hf; int u,home,edge,time,ride,dest,id;};   // dest: place index after the trip, -1 if the car leaves
struct Side {      // one app
    int cars,riders,idle,chunks;
    const Ask* ask; const int *seen,*head,*next,*spot,*car,*start;                      // start: layouts x idle, the place of each free car
    int *lhead,*lnext,*lspot,*cv,*cc,*cp,*link,*spare,*fv,*fc,*fp,*wait,*bh,*bc; float *cx,*fx; long long* save;
};
struct Ctx {int nn,nb,layouts; const float *arrive,*low; const uint8_t* order; const int *v,*edge; const double *tail,*frac; const float* tailf; int2* trace; int nr; Side side[2];};

__global__ void ticks(const Ctx x,int k0,int k1){
    __shared__ int bh[BLOCKS],bc[BLOCKS],spares;
    const int lane=threadIdx.x,q=blockIdx.x>>1,app=blockIdx.x&1; const Side& s=x.side[app]; const bool one=lane==0;
    int *head=s.lhead+(size_t)q*TICKS,*next=s.lnext+(size_t)q*s.cars,*spot=s.lspot+(size_t)q*s.cars;
    const size_t co=(size_t)q*s.chunks*32; int *cv=s.cv+co,*cc=s.cc+co,*cp=s.cp+co; float* cx=s.cx+co;
    int *link=s.link+(size_t)q*s.chunks,*spare=s.spare+(size_t)q*s.chunks;
    const size_t fo=(size_t)q*s.cars; int *fv=s.fv+fo,*fc=s.fc+fo,*fp=s.fp+fo; float* fx=s.fx+fo;
    int *wait=s.wait+(size_t)q*s.riders; long long* save=s.save+(size_t)q*SAVE;
    int waiting=0; long long loss=0,served=0,pairs=0;

    auto put=[&](int car,int pos){            // lane 0 only
        int v=x.v[pos],b=v>>6;
        if(bh[b]<0||bc[b]==32){int c=spare[--spares]; link[c]=bh[b]; bh[b]=c; bc[b]=0;}
        int i=bh[b]*32+bc[b]++; cv[i]=v; cx[i]=x.tailf[pos]; cc[i]=car; cp[i]=pos;
    };
    if(k0==0){
        for(int i=lane;i<TICKS;i+=LANES) head[i]=s.head[i];
        for(int i=lane;i<s.cars;i+=LANES){next[i]=s.next[i]; spot[i]=s.spot[i];}
        for(int i=lane;i<s.chunks;i+=LANES) spare[i]=s.chunks-1-i;
        for(int i=lane;i<BLOCKS;i+=LANES){bh[i]=-1;bc[i]=0;}
        __syncthreads();
        if(one){spares=s.chunks; const int* at=s.start+(size_t)q*s.idle; for(int i=0;i<s.idle;i++) put(s.car[i],at[i]);}
    }else{
        for(int i=lane;i<BLOCKS;i+=LANES){bh[i]=s.bh[q*BLOCKS+i];bc[i]=s.bc[q*BLOCKS+i];}
        waiting=save[0]; loss=save[1]; served=save[2]; pairs=save[4]; if(one) spares=save[3];
    }
    __syncthreads();

    // The rider being served, and the best car so far as eta and car number in one word.
    const Ask* a; const float* row; float bound,sf; int limit,where,block; unsigned best;
    auto reachable=[&](int eta){return (eta-30)*sf*(1+1e-5f)+1e-2f;};      // generous: the exact test below decides
    auto begin=[&](int r,int t){
        a=s.ask+r; row=x.arrive+(size_t)a->u*x.nn; sf=(float)a->speed; int age=t-a->time; limit=min(480,599-age);
        best=0xffffffffu; where=-1; bound=reachable(limit);
    };
    auto test=[&](int v,float tail,int car,int pos,bool same)->unsigned{
        if(same) same=x.edge[pos]==a->edge;
        float d=row[v]+tail+a->hf; if(!(d<=bound||same)) return 0xffffffffu;
        double e=same&&x.frac[pos]<=a->frac?(a->frac-x.frac[pos])*a->w:x.tail[pos]+(double)row[v]+a->head;
        int eta=30+(int)ceil(e/a->speed); return eta<=limit?((unsigned)eta<<22|(unsigned)car):0xffffffffu;
    };
    auto reduce=[&](unsigned mine,int base,int b){
        if(!__ballot_sync(~0u,mine<best)) return;
        unsigned m=mine; for(int h=16;h;h>>=1) m=min(m,__shfl_xor_sync(~0u,m,h));
        where=base+__ffs(__ballot_sync(~0u,mine==m))-1; block=b; best=m; bound=reachable(m>>22);
    };
    auto scan=[&](int b,bool same){
        int n=bc[b];
        for(int c=bh[b];c>=0;c=link[c],n=32){
            int i=c*32+lane; pairs+=n;
            reduce(lane<n?test(cv[i],cx[i],cc[i],same?cp[i]:cp[i],same):0xffffffffu,c*32,b);
        }
    };
    auto serve=[&](int r,int t){              // record the pickup and book the car's return
        int eta=best>>22,car=best&0x3fffff,at=t+eta;
        if(a->time>=T0&&a->time<HI){loss+=at-a->time; served++;}
        if(one){
            if(x.trace) x.trace[(size_t)q*x.nr+a->id]=make_int2(car,(t-T0)/10<<10|eta);
            if(a->dest>=0){int k=(at+a->ride-T0+9)/10; if(k<TICKS){spot[car]=a->dest; next[car]=head[k]; head[k]=car;}}
        }
    };

    for(int k=k0;k<k1;k++){
        const int t=T0+10*k; int fresh=0;
        for(int j=head[k];j>=0;j=next[j]){
            if(one){int p=spot[j]; fc[fresh]=j; fp[fresh]=p; fv[fresh]=x.v[p]; fx[fresh]=x.tailf[p];}
            fresh++;
        }
        __syncthreads();
        if(fresh){                            // riders already waiting, oldest first, against the newly freed cars
            int kept=0;
            for(int w=0;w<waiting;w++){
                int r=wait[w]; if(t-s.ask[r].time>=600) continue;
                if(fresh){
                    begin(r,t); pairs+=fresh;
                    for(int b=0;b<fresh;b+=32){int i=b+lane; reduce(i<fresh?test(fv[i],fx[i],fc[i],fp[i],true):0xffffffffu,b,0);}
                    if(where>=0){
                        serve(r,t); fresh--;
                        if(one){fc[where]=fc[fresh];fp[where]=fp[fresh];fv[where]=fv[fresh];fx[where]=fx[fresh];}
                        __syncthreads(); continue;
                    }
                }
                if(one) wait[kept]=r;
                kept++;
            }
            waiting=kept;
            if(one) for(int i=0;i<fresh;i++) put(fc[i],fp[i]);
            __syncthreads();
        }
        for(int r=k?s.seen[k-1]:0;r<s.seen[k];r++){       // new riders, in input order, against every free car near enough
            begin(r,t); const int home=a->home; const float* low=x.low+(size_t)a->u*x.nb; const uint8_t* order=x.order+(size_t)a->u*x.nb;
            if(bh[home]>=0) scan(home,true);
            for(int base=0;base<x.nb;base+=32){
                int i=base+lane,b=0; float l=1e30f; if(i<x.nb){l=low[i]+a->hf; b=order[i];}
                bool near=l<=bound; unsigned live=__ballot_sync(~0u,near&&b!=home&&bh[b]>=0),more=__ballot_sync(~0u,near);
                for(;live;live&=live-1){
                    int g=__ffs(live)-1; if(__shfl_sync(~0u,l,g)>bound) break;
                    scan(__shfl_sync(~0u,b,g),false);
                }
                if(more!=~0u) break;
            }
            if(where<0){if(one) wait[waiting]=r; waiting++; continue;}
            serve(r,t);
            if(one){
                int b=block,c=bh[b],z=c*32+bc[b]-1; cv[where]=cv[z];cx[where]=cx[z];cc[where]=cc[z];cp[where]=cp[z];
                if(--bc[b]==0){bh[b]=link[c]; spare[spares++]=c; bc[b]=bh[b]>=0?32:0;}
            }
            __syncthreads();
        }
        __syncthreads();
    }
    if(one){save[0]=waiting;save[1]=loss;save[2]=served;save[3]=spares;save[4]=pairs;}
    for(int i=lane;i<BLOCKS;i+=LANES){s.bh[q*BLOCKS+i]=bh[i];s.bc[q*BLOCKS+i]=bc[i];}
}

// ---------------------------------------------------------------- host side
static Ctx X; static void* fixed[4]; static void* evening[64]; static int held=0; static void* room[64]; static int rooms=0;
static const char* bad(cudaError_t e){return e==cudaSuccess?nullptr:cudaGetErrorString(e);}
#define TRY(e) if(const char* m=bad(e)){fprintf(stderr,"gpu: %s at line %d\n",m,__LINE__);return 1;}
template<class T> static cudaError_t up(T*& to,const void* from,size_t n,void** list,int& used){
    void* p; cudaError_t e=cudaMalloc(&p,(n?n:1)*sizeof(T)); if(e) return e; list[used++]=p; to=(T*)p; return n?cudaMemcpy(p,from,n*sizeof(T),cudaMemcpyHostToDevice):e;
}
template<class T> static cudaError_t make(T*& to,size_t n){void* p; cudaError_t e=cudaMalloc(&p,(n?n:1)*sizeof(T)); if(e) return e; room[rooms++]=p; to=(T*)p; return e;}
extern "C" int gpu_open(int nn,int nb,const float* arrive,const float* low,const uint8_t* order){
    int n=0; X.nn=nn; X.nb=nb; if(nb>BLOCKS) return 1;
    TRY(up(X.arrive,arrive,(size_t)nn*nn,fixed,n)) TRY(up(X.low,low,(size_t)nn*nb,fixed,n)) TRY(up(X.order,order,(size_t)nn*nb,fixed,n)) return 0;
}
extern "C" void gpu_drop(int all){
    for(int i=0;i<rooms;i++) cudaFree(room[i]); rooms=0; if(all){for(int i=0;i<held;i++) cudaFree(evening[i]); held=0;}
}
// One evening: places (nc cars at the fork, then the fixed kerbs, then every rider's destination), and for each app its riders, cars and bookings.
extern "C" int gpu_evening(int places,const int* v,const int* edge,const double* tail,const double* frac,const float* tailf,int nr,
                           const int* size,const Ask** ask,const int** seen,const int** head,const int** next,const int** spot,const int** car){
    gpu_drop(1); X.nr=nr;
    TRY(up(X.v,v,places,evening,held)) TRY(up(X.edge,edge,places,evening,held)) TRY(up(X.tail,tail,places,evening,held)) TRY(up(X.frac,frac,places,evening,held)) TRY(up(X.tailf,tailf,places,evening,held))
    for(int k=0;k<2;k++){
        Side& s=X.side[k]; s.cars=size[3*k]; s.riders=size[3*k+1]; s.idle=size[3*k+2]; s.chunks=X.nb+s.cars/32+2;
        TRY(up(s.ask,ask[k],s.riders,evening,held)) TRY(up(s.seen,seen[k],TICKS,evening,held)) TRY(up(s.head,head[k],TICKS,evening,held))
        TRY(up(s.next,next[k],s.cars,evening,held)) TRY(up(s.spot,spot[k],s.cars,evening,held)) TRY(up(s.car,car[k],s.idle,evening,held))
    }
    return 0;
}
// start: per app, layouts x idle place indices. out: loss, served per layout. trace, if given: car and tick*1024+eta per rider, -1 if missed.
extern "C" int gpu_run(int layouts,const int* start0,const int* start1,int slice,long long* out,int* trace,double* longest){
    if(X.layouts!=layouts||!rooms){
        gpu_drop(0); X.layouts=layouts; const size_t L=layouts;
        for(int k=0;k<2;k++){
            Side& s=X.side[k]; int* p; TRY(make(p,L*s.idle)) s.start=p;
            TRY(make(s.lhead,L*TICKS)) TRY(make(s.lnext,L*s.cars)) TRY(make(s.lspot,L*s.cars)) TRY(make(s.link,L*s.chunks)) TRY(make(s.spare,L*s.chunks))
            TRY(make(s.cv,L*s.chunks*32)) TRY(make(s.cc,L*s.chunks*32)) TRY(make(s.cp,L*s.chunks*32)) TRY(make(s.cx,L*s.chunks*32))
            TRY(make(s.fv,L*s.cars)) TRY(make(s.fc,L*s.cars)) TRY(make(s.fp,L*s.cars)) TRY(make(s.fx,L*s.cars)) TRY(make(s.wait,L*s.riders))
            TRY(make(s.bh,L*BLOCKS)) TRY(make(s.bc,L*BLOCKS)) TRY(make(s.save,L*SAVE))
        }
    }
    const int* start[2]={start0,start1}; void* tr=nullptr; X.trace=nullptr;
    for(int k=0;k<2;k++) TRY(cudaMemcpy((void*)X.side[k].start,start[k],(size_t)layouts*X.side[k].idle*4,cudaMemcpyHostToDevice))
    if(trace){TRY(cudaMalloc(&tr,(size_t)layouts*X.nr*8)) TRY(cudaMemset(tr,255,(size_t)layouts*X.nr*8)) X.trace=(int2*)tr;}
    for(int k=0;k<TICKS;k+=slice){
        cudaEvent_t a,b; float ms; cudaEventCreate(&a);cudaEventCreate(&b); cudaEventRecord(a);
        ticks<<<2*layouts,LANES>>>(X,k,min(TICKS,k+slice)); cudaEventRecord(b); TRY(cudaEventSynchronize(b)) TRY(cudaGetLastError())
        cudaEventElapsedTime(&ms,a,b); if(ms/1e3>*longest) *longest=ms/1e3; cudaEventDestroy(a);cudaEventDestroy(b);
    }
    for(int q=0;q<4*layouts;q++) out[q]=0;
    for(int k=0;k<2;k++){
        long long* s=new long long[(size_t)layouts*SAVE]; TRY(cudaMemcpy(s,X.side[k].save,(size_t)layouts*SAVE*8,cudaMemcpyDeviceToHost))
        for(int q=0;q<layouts;q++){out[4*q]+=s[q*SAVE+1];out[4*q+1]+=s[q*SAVE+2];out[4*q+2]+=s[q*SAVE+4];out[4*q+3]+=s[q*SAVE];} delete[] s;
    }
    if(trace){TRY(cudaMemcpy(trace,tr,(size_t)layouts*X.nr*8,cudaMemcpyDeviceToHost)) cudaFree(tr); X.trace=nullptr;}
    return 0;
}
extern "C" void gpu_memory(long long* free_total){size_t f,t; cudaMemGetInfo(&f,&t); free_total[0]=f; free_total[1]=t;}
