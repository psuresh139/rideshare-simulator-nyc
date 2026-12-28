// Many futures of one evening at once, each with several sets of moves. Same rule as rollout.cpp, from step 1's greedy.cu.
// One block of 32 threads runs one app of one rollout. All 32 lanes walk through the same evening and only split the car comparisons.
// Free cars sit in chunks of 32, chained by neighbourhood of 64 street corners. Riders look at neighbourhoods nearest first and stop
// when no closer car is possible. A rider left waiting is later compared with newly freed cars only, which gives the same answer.
// New here: every rollout has its own future and length, moved cars are away until they arrive, and free cars are counted at the target moment.
#include <cstdio>
#include <cstdint>
#include <cmath>
#include <cuda_runtime.h>
constexpr int LANES=32,LO=61200,HI=75600,BLOCKS=128,SAVE=8,ZONES=64;
struct Ask {double head,speed,frac,w; float hf; int u,home,edge,time,ride,dest,id;};   // dest: place index after the trip, -1 if the car leaves
// One future. size: cars, riders, idle cars now. at: where its riders, tick tables, cars and idle list begin in the pools.
struct World {int t0,ticks,count; int size[2][3]; int at[2][4];};
struct Roll {int world,moves[2];};       // moves: where this rollout's entry for each idle car begins, by app
static_assert(sizeof(Ask)==64&&sizeof(World)==17*4&&sizeof(Roll)==12);
struct Room {      // working memory of one app, one stretch per rollout
    int cars,riders,chunks,ticks;
    int *head,*next,*spot,*cv,*cc,*cp,*link,*spare,*fv,*fc,*fp,*wait,*bh,*bc; float *cx,*fx; long long* save;
};
struct Ctx {
    int nn,nb; const float *arrive,*low; const uint8_t* order;                             // travel table by arrival corner, smallest entry per neighbourhood
    const World* world; const Ask* ask; const int *seen,*head,*next,*spot,*car;           // pools shared by the futures
    const int *v,*edge,*zone; const double *tail,*frac; const float* tailf;               // places
    const Roll* roll; const int *to,*when;                                                // per idle car: its place, and the tick it is there
    int* free_cars; int2* trace; int stride; Room room[2];
};

__global__ void ticks(const Ctx x,int k0,int k1){
    __shared__ int bh[BLOCKS],bc[BLOCKS],spares;
    const int lane=threadIdx.x,q=blockIdx.x>>1,app=blockIdx.x&1; const bool one=lane==0;
    const Roll& roll=x.roll[q]; const World& w=x.world[roll.world]; const Room& s=x.room[app];
    if(k0>=w.ticks) return;
    const int cars=w.size[app][0],idle=w.size[app][2],T0=w.t0;
    const Ask* asks=x.ask+w.at[app][0]; const int *seen=x.seen+w.at[app][1];
    int *head=s.head+(size_t)q*s.ticks,*next=s.next+(size_t)q*s.cars,*spot=s.spot+(size_t)q*s.cars;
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
        const int *h=x.head+w.at[app][1],*n=x.next+w.at[app][2],*p=x.spot+w.at[app][2];
        for(int i=lane;i<w.ticks;i+=LANES) head[i]=h[i];
        for(int i=lane;i<cars;i+=LANES){next[i]=n[i]; spot[i]=p[i];}
        for(int i=lane;i<s.chunks;i+=LANES) spare[i]=s.chunks-1-i;
        for(int i=lane;i<BLOCKS;i+=LANES){bh[i]=-1;bc[i]=0;}
        __syncthreads();
        if(one){
            spares=s.chunks; const int *id=x.car+w.at[app][3],*to=x.to+roll.moves[app],*when=x.when+roll.moves[app];
            for(int i=0;i<idle;i++){
                int k=when[i],c=id[i];
                if(k==0) put(c,to[i]);
                else if(k<w.ticks){spot[c]=to[i]; next[c]=head[k]; head[k]=c;}      // driving: free again on arrival, nowhere before
            }
        }
    }else{
        for(int i=lane;i<BLOCKS;i+=LANES){bh[i]=s.bh[(size_t)q*BLOCKS+i];bc[i]=s.bc[(size_t)q*BLOCKS+i];}
        waiting=save[0]; loss=save[1]; served=save[2]; pairs=save[4]; if(one) spares=save[3];
    }
    __syncthreads();

    // The rider being served, and the best car so far as eta and car number in one word.
    const Ask* a; const float* row; float bound,sf; int limit,where,block; unsigned best;
    auto reachable=[&](int eta){return (eta-30)*sf*(1+1e-5f)+1e-2f;};      // generous: the exact test below decides
    auto begin=[&](int r,int t){
        a=asks+r; row=x.arrive+(size_t)a->u*x.nn; sf=(float)a->speed; int age=t-a->time; limit=min(480,599-age);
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
            reduce(lane<n?test(cv[i],cx[i],cc[i],cp[i],same):0xffffffffu,c*32,b);
        }
    };
    auto serve=[&](int t){              // record the pickup and book the car's return
        int eta=best>>22,car=best&0x3fffff,at=t+eta;
        if(a->time>=LO&&a->time<HI){loss+=at-a->time; served++;}
        if(one){
            if(x.trace) x.trace[(size_t)q*x.stride+a->id]=make_int2(car,(t-T0)/10<<10|eta);
            if(a->dest>=0){int k=(at+a->ride-T0+9)/10; if(k<w.ticks){spot[car]=a->dest; next[car]=head[k]; head[k]=car;}}
        }
    };

    for(int k=k0;k<k1&&k<w.ticks;k++){
        const int t=T0+10*k; int fresh=0;
        if(k==w.count){                       // the target moment: everyone free, before anyone is matched
            if(one){
                int* f=x.free_cars+((size_t)q*2+app)*ZONES;
                for(int b=0;b<x.nb;b++) for(int c=bh[b],n=bc[b];c>=0;c=link[c],n=32) for(int i=0;i<n;i++) f[x.zone[cp[c*32+i]]]++;
                for(int j=head[k];j>=0;j=next[j]) f[x.zone[spot[j]]]++;
            }
            __syncthreads();
        }
        for(int j=head[k];j>=0;j=next[j]){
            if(one){int p=spot[j]; fc[fresh]=j; fp[fresh]=p; fv[fresh]=x.v[p]; fx[fresh]=x.tailf[p];}
            fresh++;
        }
        __syncthreads();
        if(fresh){                            // riders already waiting, oldest first, against the newly freed cars
            int kept=0;
            for(int i=0;i<waiting;i++){
                int r=wait[i]; __syncthreads();                      // everyone has read this slot before lane 0 may reuse it
                if(t-asks[r].time>=600) continue;
                if(fresh){
                    begin(r,t); pairs+=fresh;
                    for(int b=0;b<fresh;b+=32){int j=b+lane; reduce(j<fresh?test(fv[j],fx[j],fc[j],fp[j],true):0xffffffffu,b,0);}
                    if(where>=0){
                        serve(t); fresh--;
                        if(one){fc[where]=fc[fresh];fp[where]=fp[fresh];fv[where]=fv[fresh];fx[where]=fx[fresh];}
                        __syncthreads(); continue;
                    }
                }
                if(one) wait[kept]=r;
                kept++;
            }
            waiting=kept;
            __syncthreads();
            if(one) for(int i=0;i<fresh;i++) put(fc[i],fp[i]);
            __syncthreads();
        }
        for(int r=k?seen[k-1]:0;r<seen[k];r++){       // new riders, in input order, against every free car near enough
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
            if(where<0){if(one) wait[waiting]=r; waiting++; __syncthreads(); continue;}
            serve(t);
            if(one){
                int b=block,c=bh[b],z=c*32+bc[b]-1; cv[where]=cv[z];cx[where]=cx[z];cc[where]=cc[z];cp[where]=cp[z];
                if(--bc[b]==0){bh[b]=link[c]; spare[spares++]=c; bc[b]=bh[b]>=0?32:0;}
            }
            __syncthreads();
        }
        __syncthreads();
    }
    if(one){save[0]=waiting;save[1]=loss;save[2]=served;save[3]=spares;save[4]=pairs;}
    for(int i=lane;i<BLOCKS;i+=LANES){s.bh[(size_t)q*BLOCKS+i]=bh[i];s.bc[(size_t)q*BLOCKS+i]=bc[i];}
}

// ---------------------------------------------------------------- host side
static Ctx X; static World* W; static int worlds=0; static size_t places=0;
struct List {void* p[64]; int n=0; void drop(){for(int i=0;i<n;i++) cudaFree(p[i]); n=0;}};
static List fixed,pools,scratch; static int have=0,need[2][4];
#define TRY(e) {cudaError_t r_=(e); if(r_!=cudaSuccess){fprintf(stderr,"gpu: %s at line %d\n",cudaGetErrorString(r_),__LINE__);return 1;}}
template<class T> static cudaError_t make(T*& to,size_t n,List& list){void* p; cudaError_t e=cudaMalloc(&p,(n?n:1)*sizeof(T)); if(e==cudaSuccess){list.p[list.n++]=p; to=(T*)p;} return e;}
template<class T> static cudaError_t up(const T*& to,const T* from,size_t n,size_t room,List& list){
    T* p; cudaError_t e=make(p,room,list); if(e!=cudaSuccess) return e; to=p; return n?cudaMemcpy(p,from,n*sizeof(T),cudaMemcpyHostToDevice):e;
}
extern "C" void gpu_drop(int all){scratch.drop(); have=0; pools.drop(); delete[] W; W=nullptr; worlds=0; if(all) fixed.drop();}
extern "C" int gpu_open(int nn,int nb,const float* arrive,const float* low,const uint8_t* order){
    if(nb>BLOCKS) return 2;
    gpu_drop(1); X.nn=nn; X.nb=nb;
    TRY(up(X.arrive,arrive,(size_t)nn*nn,(size_t)nn*nn,fixed)) TRY(up(X.low,low,(size_t)nn*nb,(size_t)nn*nb,fixed)) TRY(up(X.order,order,(size_t)nn*nb,(size_t)nn*nb,fixed)) return 0;
}
// n: futures, riders, tick entries, cars, idle entries, places, and spare room for the kerbs that moves will use.
extern "C" int gpu_worlds(const long long* n,const World* world,const Ask* ask,const int* seen,const int* head,const int* next,const int* spot,const int* car,
                          const int* v,const int* edge,const int* zone,const double* tail,const double* frac,const float* tailf){
    gpu_drop(0); worlds=n[0]; places=n[5]+n[6]; W=new World[worlds];
    for(int i=0;i<worlds;i++) W[i]=world[i];
    TRY(up(X.world,world,n[0],n[0],pools)) TRY(up(X.ask,ask,n[1],n[1],pools)) TRY(up(X.seen,seen,n[2],n[2],pools)) TRY(up(X.head,head,n[2],n[2],pools))
    TRY(up(X.next,next,n[3],n[3],pools)) TRY(up(X.spot,spot,n[3],n[3],pools)) TRY(up(X.car,car,n[4],n[4],pools))
    TRY(up(X.v,v,n[5],places,pools)) TRY(up(X.edge,edge,n[5],places,pools)) TRY(up(X.zone,zone,n[5],places,pools))
    TRY(up(X.tail,tail,n[5],places,pools)) TRY(up(X.frac,frac,n[5],places,pools)) TRY(up(X.tailf,tailf,n[5],places,pools))
    return 0;
}
// Kerbs that moves will use, written after the futures are already on the card.
extern "C" int gpu_places(long long at,long long n,const int* v,const int* edge,const int* zone,const double* tail,const double* frac,const float* tailf){
    if(at<0||n<0||(size_t)(at+n)>places) return 2;
    if(!n) return 0;
    TRY(cudaMemcpy((void*)(X.v+at),v,n*4,cudaMemcpyHostToDevice)) TRY(cudaMemcpy((void*)(X.edge+at),edge,n*4,cudaMemcpyHostToDevice)) TRY(cudaMemcpy((void*)(X.zone+at),zone,n*4,cudaMemcpyHostToDevice))
    TRY(cudaMemcpy((void*)(X.tail+at),tail,n*8,cudaMemcpyHostToDevice)) TRY(cudaMemcpy((void*)(X.frac+at),frac,n*8,cudaMemcpyHostToDevice)) TRY(cudaMemcpy((void*)(X.tailf+at),tailf,n*4,cudaMemcpyHostToDevice))
    return 0;
}
// out: loss, served, comparisons, still waiting, per rollout. free_cars: rollouts x 2 apps x 64 zones.
// trace, if given: car within its app and tick*1024+eta, rollouts x stride riders, -1 if missed.
extern "C" int gpu_run(int n,const Roll* roll,long long moves,const int* to,const int* when,int slice,long long* out,int* free_cars,int* trace,int stride,double* longest){
    int want[2][4]={{0,0,0,0},{0,0,0,0}},last=0;
    for(int i=0;i<n;i++){
        if(roll[i].world<0||roll[i].world>=worlds) return 2;
        const World& w=W[roll[i].world]; if(w.ticks>last) last=w.ticks;
        for(int a=0;a<2;a++){int g[4]={w.size[a][0],w.size[a][1],X.nb+w.size[a][0]/32+2,w.ticks}; for(int j=0;j<4;j++) if(g[j]>want[a][j]) want[a][j]=g[j];}
    }
    bool fits=n<=have; for(int a=0;a<2;a++) for(int j=0;j<4;j++) fits=fits&&want[a][j]<=need[a][j];
    if(!fits){
        scratch.drop(); have=0; const size_t L=n;
        for(int a=0;a<2;a++){
            Room& s=X.room[a]; for(int j=0;j<4;j++) need[a][j]=want[a][j];
            s.cars=want[a][0]; s.riders=want[a][1]; s.chunks=want[a][2]; s.ticks=want[a][3];
            TRY(make(s.head,L*s.ticks,scratch)) TRY(make(s.next,L*s.cars,scratch)) TRY(make(s.spot,L*s.cars,scratch)) TRY(make(s.link,L*s.chunks,scratch)) TRY(make(s.spare,L*s.chunks,scratch))
            TRY(make(s.cv,L*s.chunks*32,scratch)) TRY(make(s.cc,L*s.chunks*32,scratch)) TRY(make(s.cp,L*s.chunks*32,scratch)) TRY(make(s.cx,L*s.chunks*32,scratch))
            TRY(make(s.fv,L*s.cars,scratch)) TRY(make(s.fc,L*s.cars,scratch)) TRY(make(s.fp,L*s.cars,scratch)) TRY(make(s.fx,L*s.cars,scratch)) TRY(make(s.wait,L*s.riders,scratch))
            TRY(make(s.bh,L*BLOCKS,scratch)) TRY(make(s.bc,L*BLOCKS,scratch)) TRY(make(s.save,L*SAVE,scratch))
        }
        have=n;
    }
    List mine; int2* tr=nullptr; int* f=nullptr; X.trace=nullptr; X.stride=stride;
    TRY(up(X.roll,roll,n,n,mine)) TRY(up(X.to,to,moves,moves,mine)) TRY(up(X.when,when,moves,moves,mine))
    TRY(make(f,(size_t)n*2*ZONES,mine)) TRY(cudaMemset(f,0,(size_t)n*2*ZONES*4)) X.free_cars=f;
    if(trace){TRY(make(tr,(size_t)n*stride,mine)) TRY(cudaMemset(tr,255,(size_t)n*stride*8)) X.trace=tr;}
    for(int k=0;k<last;k+=slice){
        cudaEvent_t a,b; float ms; TRY(cudaEventCreate(&a)) TRY(cudaEventCreate(&b)) TRY(cudaEventRecord(a))
        ticks<<<2*n,LANES>>>(X,k,min(last,k+slice)); TRY(cudaGetLastError()) TRY(cudaEventRecord(b)) TRY(cudaEventSynchronize(b))
        TRY(cudaEventElapsedTime(&ms,a,b)) if(ms/1e3>*longest) *longest=ms/1e3; cudaEventDestroy(a);cudaEventDestroy(b);
    }
    for(int i=0;i<4*n;i++) out[i]=0;
    for(int a=0;a<2;a++){
        long long* s=new long long[(size_t)n*SAVE]; cudaError_t e=cudaMemcpy(s,X.room[a].save,(size_t)n*SAVE*8,cudaMemcpyDeviceToHost);
        if(e==cudaSuccess) for(int i=0;i<n;i++){out[4*i]+=s[(size_t)i*SAVE+1];out[4*i+1]+=s[(size_t)i*SAVE+2];out[4*i+2]+=s[(size_t)i*SAVE+4];out[4*i+3]+=s[(size_t)i*SAVE];}
        delete[] s; TRY(e)
    }
    TRY(cudaMemcpy(free_cars,f,(size_t)n*2*ZONES*4,cudaMemcpyDeviceToHost))
    if(trace) TRY(cudaMemcpy(trace,tr,(size_t)n*stride*8,cudaMemcpyDeviceToHost))
    mine.drop(); X.trace=nullptr;
    return 0;
}
extern "C" void gpu_memory(long long* free_total){size_t f=0,t=0; cudaMemGetInfo(&f,&t); free_total[0]=f; free_total[1]=t;}
