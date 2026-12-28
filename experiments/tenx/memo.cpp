// Many supply changes from one frozen instant. The matcher is the byte-for-byte study engine.
#include "engine.cpp"
#include <immintrin.h>
#ifdef PROF
#include <x86intrin.h>
static unsigned long long T[8],N[8];
extern "C" void counters(unsigned long long*o){for(int i=0;i<8;i++){o[i]=T[i];o[8+i]=N[i];T[i]=N[i]=0;}}
#define MARK(k) {auto n0=__rdtsc();T[k]+=n0-t0;t0=n0;}
#define COUNT(x) x
#else
#define MARK(k)
#define COUNT(x)
#endif


struct Rule {double both, picky; int limit;};   // share on both apps, share refusing trips longer than limit seconds
struct State {
    vector<Car> cars; vector<double> taste; vector<Log> log; vector<int> version,idle,waiting; vector<char> busy,gone;
    priority_queue<pair<int,int>,vector<pair<int,int>>,greater<pair<int,int>>> events;
    Graph cache; int next=0;
    // Packed copy of the idle list, same order: arrival node, distance left on the street, street, app.
    bool dirty=false; vector<int> spot,is; vector<int> iv,ie,ia,in; vector<float> it; vector<double> ix;   // ix: that distance in full precision, in: version
};
// Nodes renumbered so that each block of 64 is one neighbourhood. arrive and leave are the travel table by arrival and by departure node;
// arrive_low and leave_low hold the smallest entry of each block, so a block whose best case is out of reach can be skipped.
struct Near {const float *arrive,*leave,*arrive_low,*leave_low; const int* id; int blocks;};
struct Bins {vector<int> at,v,edge,app,pos; vector<float> x,least;
    // Counting sort into blocks, each padded to a multiple of eight.
    template<class F> void fill(int n,int blocks,F get){
        at.assign(blocks+1,0); for(int k=0;k<n;k++) at[(get(k).v>>6)+1]++;
        for(int b=0;b<blocks;b++) at[b+1]=at[b]+((at[b+1]+7)&~7);
        int z=at[blocks]; v.assign(z,0);edge.assign(z,-1);app.assign(z,-1);pos.assign(z,-1);x.assign(z,1e30f); put.assign(at.begin(),at.end()-1); least.assign(blocks,1e30f);
        for(int k=0;k<n;k++){auto q=get(k); int i=put[q.v>>6]++; least[q.v>>6]=min(least[q.v>>6],q.x); v[i]=q.v;edge[i]=q.edge;app[i]=q.app;pos[i]=k;x[i]=q.x;}
    }
    vector<int> put;
};
struct Item {int v,edge,app; float x;};
// What the unchanged evening already worked out. A place is where a car stands: rider i's drop-off is place i, whichever car took them,
// so a pickup time found once holds in every replay. idle: when each place had a free car. near: each new rider's reachable places, nearest first.
struct Memo {struct Span {int from=1<<30,until=0;}; vector<Span> idle; vector<int> at,count; vector<pair<int,int>> near; bool write=false;
             // For a car just freed: the riders already waiting who could reach it. log: when each rider was picked up in the unchanged evening.
             vector<int> to,riders; vector<pair<int,int>> free; const vector<Log>* log=nullptr;};
constexpr int SPARE=4096;
struct Ask {int u,edge,time,app; float head,lim; double exact,speed;};
struct Move {int from=-1,left=0,mode=0; uint64_t seed=0; const Point* to=nullptr; const double* speed=nullptr;
             vector<int> who; vector<double> when,drive;};   // mode 0 instant, 1 driven, 2 removed

// table is transposed: one row per arrival node, so scanning idle cars for one rider stays in one row.
struct World {int nr,nn; const float* table; const Road* road; const Rider* r; const double* away=nullptr;
              const Near* near=nullptr; vector<Ask> ask;};   // leave: the same table, one row per departure node

static void prepare(World& w,const Near* near){
    w.near=near; w.ask.resize(w.nr);
    for(int i=0;i<w.nr;i++){
        const auto &p=w.r[i]; auto to=w.road[int(p.p.edge)];
        // Slightly generous, so rounding to float never drops a pair the exact rule would keep.
        w.ask[i]={near->id[int(to.u)],int(p.p.edge),int(p.time),int(p.app),float(p.p.frac*to.w),float(450*p.speed*(1+1e-5)+1e-3),p.p.frac*to.w,p.speed};
    }
}

// The matcher of engine.cpp with its scratch arrays kept between calls. Same steps in the same order.
struct Matcher {
    vector<int> owner,parent,weight,paid,answer,touched,done,used; vector<long long> price,dist; vector<Key> heap;
    static constexpr long long inf=1LL<<60;
    void size(int nc){owner.assign(nc,-1);parent.resize(nc);weight.resize(nc);price.assign(nc,0);dist.assign(nc,inf);}
    const vector<int>& run(const vector<const vector<Edge>*>& g){
        int nr=g.size(); const long long bonus=1LL*(nr+1)*481; greater<Key> later;
        answer.assign(nr,-1); paid.resize(nr); used.clear();
        for(int start=0;start<nr;start++){
            if(g[start]->empty()) continue;
            heap.clear(); int row=start,last=-1,drop=start; long long best=bonus,base=0;
            for(;;){
                if(base+bonus<best){best=base+bonus;last=-1;drop=row;}
                for(const auto &e:*g[row]){
                    int j=e.car,wt=e.eta; long long d=base+wt-price[j];
                    if(d>=best||d>=dist[j]) continue;
                    if(dist[j]==inf) touched.push_back(j);
                    dist[j]=d;parent[j]=row;weight[j]=wt;
                    if(owner[j]<0){best=d;last=j;}
                    else {heap.emplace_back(d,j);push_heap(heap.begin(),heap.end(),later);}
                }
                auto pop=[&]{pop_heap(heap.begin(),heap.end(),later);heap.pop_back();};
                while(!heap.empty()&&dist[heap[0].second]!=heap[0].first) pop();
                if(heap.empty()||heap[0].first>=best) break;
                int j=heap[0].second; pop(); done.push_back(j);
                row=owner[j];base=dist[j]-paid[row]+price[j];
            }
            for(int j:done) price[j]-=best-dist[j];
            for(int j:touched) dist[j]=inf;
            touched.clear();done.clear();
            if(last<0){last=answer[drop];answer[drop]=-1;}
            else used.push_back(last);
            while(last>=0){int i=parent[last],prev=answer[i]; owner[last]=i;answer[i]=last;paid[i]=weight[last];last=prev;}
        }
        for(int j:used){owner[j]=-1;price[j]=0;}
        return answer;
    }
};

static double reach(const World& w,const Point& x,const Point& y){
    auto from=w.road[int(x.edge)],to=w.road[int(y.edge)];
    return (x.edge==y.edge&&x.frac<=y.frac)?(y.frac-x.frac)*from.w:
        (1-x.frac)*from.w+w.table[int(to.u)*w.nn+int(from.v)]+y.frac*to.w;
}

static void advance(const World& w,State& s,int start,int stop,const Rule& rule,Move* mv,Memo* memo=nullptr){
    static thread_local Matcher matcher; matcher.size(s.cars.size());
    static thread_local vector<const vector<Edge>*> g; static thread_local Bins asks,others,cars,every; static thread_local vector<int> where,odd,known;
    where.resize(w.nr+s.cars.size()+SPARE); const bool write=memo&&memo->write,use=memo&&!write; static thread_local vector<uint64_t> hit; static thread_local vector<pair<float,int>> found; static thread_local vector<float> sorted; static thread_local vector<int> live[2];
    // Lists the blocks worth scanning and asks the memory for their rows one turn ahead.
    auto look=[&](vector<int>& out,const Bins& bins,const float* row,const float* low,float add,float room,int home){
        out.clear(); _mm_prefetch((const char*)low,_MM_HINT_T0);
        for(int k=0,nb=w.near->blocks;k<nb;k++) if(bins.at[k]!=bins.at[k+1]&&(low[k]+bins.least[k]+add<=room||k==home)){
            out.push_back(k); for(int e=k*64;e<min(k*64+64,w.nn);e+=16) _mm_prefetch((const char*)(row+e),_MM_HINT_T0);}
    };
    COUNT(auto t0=__rdtsc();)
    int now=start;
    for(int t=start;t<stop;t+=10){
        now=t; auto &idle=s.idle; auto &waiting=s.waiting;
        auto pack=[&](int j){const auto &c=s.cars[j]; const auto &rd=w.road[int(c.p.edge)];
            s.iv.push_back(w.near->id[int(rd.v)]); double x=(1-c.p.frac)*rd.w; s.it.push_back(float(x)); s.ix.push_back(x); s.in.push_back(s.version[j]); s.is.push_back(s.spot[j]); if(write&&memo->idle[s.spot[j]].from==1<<30) memo->idle[s.spot[j]].from=now; s.ie.push_back(int(c.p.edge)); s.ia.push_back(int(c.app));};
        if(s.dirty){int k=0,z=idle.size(); for(int b=0;b<z;b++) if(!s.busy[idle[b]]){idle[k]=idle[b];s.iv[k]=s.iv[b];s.it[k]=s.it[b];s.ix[k]=s.ix[b];s.in[k]=s.in[b];s.is[k]=s.is[b];s.ie[k]=s.ie[b];s.ia[k]=s.ia[b];k++;}
            idle.resize(k);s.iv.resize(k);s.it.resize(k);s.ix.resize(k);s.in.resize(k);s.is.resize(k);s.ie.resize(k);s.ia.resize(k); s.dirty=false;}
        int old=idle.size();
        while(!s.events.empty()&&s.events.top().first<=t){int j=s.events.top().second;s.events.pop(); if(!s.gone.empty()&&s.gone[j]) continue; s.busy[j]=false;idle.push_back(j);pack(j);}
        if(mv&&mv->left){
            // The next free drivers in the origin zone are told to leave. Ties are drawn at random, never by future trips.
            vector<pair<uint64_t,int>> pool;
            for(int j:idle) if(int(s.cars[j].p.zone)==mv->from && find(mv->who.begin(),mv->who.end(),j)==mv->who.end())
                pool.push_back({mix(mv->seed^(uint64_t(j)<<20)),j});
            sort(pool.begin(),pool.end());
            if((int)pool.size()>mv->left) pool.resize(mv->left);
            vector<int> now;
            for(auto &x:pool){
                int j=x.second,k=mv->who.size(); double d=0;
                s.version[j]++; mv->left--;
                if(mv->mode!=2){
                    if(mv->mode==1) d=ceil(reach(w,s.cars[j].p,mv->to[k])/mv->speed[int(mv->to[k].area)]);
                    s.spot[j]=w.nr+s.cars.size()+k; s.cars[j].p=mv->to[k]; s.cars[j].time=t+d;
                }
                mv->who.push_back(j); mv->when.push_back(t); mv->drive.push_back(d);
                if(mv->mode==0||(mv->mode==1&&d==0)) now.push_back(j);
                else {s.busy[j]=true; s.dirty=true; if(mv->mode==1) s.events.emplace(t+int(d),j);}
            }
            if(!pool.empty()){
                auto gone=[&](int j){for(auto &x:pool) if(x.second==j) return true; return false;};
                int kept=0; for(int b=0;b<old;b++) kept+=!gone(idle[b]);
                idle.erase(remove_if(idle.begin(),idle.end(),gone),idle.end()); old=kept;
                idle.insert(idle.end(),now.begin(),now.end());
                s.iv.clear();s.it.clear();s.ix.clear();s.in.clear();s.is.clear();s.ie.clear();s.ia.clear(); for(int j:idle) pack(j);
            }
        }
        waiting.erase(remove_if(waiting.begin(),waiting.end(),[&](int i){return s.log[i].car>=0||t-w.r[i].time>=600;}),waiting.end());
        int pending=waiting.size();
        while(s.next<w.nr&&w.r[s.next].time<=t) waiting.push_back(s.next++);
        int m=waiting.size(); if(!m||idle.empty()) continue;
        MARK(0)
        g.resize(m);
        int z=idle.size();
        bool freed=false;
        auto keep=[&](int i,int b){       // the original test, on pairs the quick one could not rule out
            const auto &k=w.ask[i]; int j=idle[b];
            if(rule.both>0||rule.picky>0){
                const auto &p=w.r[i]; const auto &c=s.cars[j];
                if((c.app!=p.app&&c.share>=rule.both)||(rule.picky>0&&p.duration>rule.limit&&s.taste[j]<rule.picky)) return;
            }
            COUNT(N[4]++;) double d=s.ie[b]==k.edge?reach(w,s.cars[j].p,w.r[i].p):s.ix[b]+w.near->arrive[size_t(k.u)*w.nn+s.iv[b]]+k.exact;
            int eta=30+int(ceil(d/k.speed));
            if(eta<=480&&t-k.time+eta<600) {s.cache[i].push_back({j,eta,s.in[b],0}); if(freed) memo->free.emplace_back(i,eta);}
        };
        for(int a=0;a<m;a++){
            int i=waiting[a],age=t-w.ask[i].time; auto &edges=s.cache[i]; g[a]=&edges;
            if(!edges.empty()) edges.erase(remove_if(edges.begin(),edges.end(),[&](const Edge& e){return e.version!=s.version[e.car]||e.eta+age>=600;}),edges.end());
        }
        MARK(1) COUNT(N[0]+=pending;N[5]+=m-pending;)
        const bool one=rule.both<=0; const Near& near=*w.near; const int nb=near.blocks;
        if(old<z&&pending){              // newly free cars, one at a time, against everyone already waiting
            auto item=[&](int a){const auto &k=w.ask[waiting[a]]; return Item{k.u,k.edge,k.app,k.head-k.lim};};
            auto same=[&](int b){return use&&memo->idle[s.is[b]].from==t;};      // freed at this very step in the unchanged evening too
            bool full=!use; for(int b=old;b<z&&!full;b++) full=!same(b);
            if(full) asks.fill(pending,nb,item);
            if(use){                     // riders waiting here who had already gone in the unchanged evening
                odd.clear(); for(int a=0;a<pending;a++){const auto &y=(*memo->log)[waiting[a]]; if(y.car>=0&&y.dispatch<t) odd.push_back(a);}
                others.fill(odd.size(),nb,[&](int k){return item(odd[k]);}); for(int &p:others.pos) if(p>=0) p=odd[p];
            }
            auto ahead=[&](int b){look(live[b&1],same(b)?others:asks,near.leave+size_t(s.iv[b])*w.nn,near.leave_low+size_t(s.iv[b])*nb,s.it[b],0,near.id[int(w.road[s.ie[b]].u)]>>6);};
            ahead(old); freed=write;
            for(int b=old;b<z;b++){
                if(b+1<z) ahead(b+1);
                const int q0=s.is[b]; const bool again=same(b); const Bins& asks_=again?others:asks;
                if(again) for(int e=memo->to[q0],end=e+memo->riders[q0];e<end;e++){
                    auto [i,eta]=memo->free[e]; if(s.log[i].car<0) s.cache[i].push_back({idle[b],eta,s.in[b],0});}
                const size_t begin=write?memo->free.size():0;
                const float *row=near.leave+size_t(s.iv[b])*w.nn; float mine=s.it[b];
                __m256 tail=_mm256_set1_ps(mine),zero=_mm256_setzero_ps(); __m256i street=_mm256_set1_epi32(s.ie[b]),app=_mm256_set1_epi32(s.ia[b]);
                for(int k:live[b&1]){
                    for(int a=asks_.at[k];a<asks_.at[k+1];a+=8){
                        __m256 d=_mm256_add_ps(_mm256_add_ps(_mm256_i32gather_ps(row,_mm256_loadu_si256((__m256i*)&asks_.v[a]),4),tail),_mm256_loadu_ps(&asks_.x[a]));
                        __m256i ok=_mm256_or_si256(_mm256_castps_si256(_mm256_cmp_ps(d,zero,_CMP_LE_OQ)),_mm256_cmpeq_epi32(street,_mm256_loadu_si256((__m256i*)&asks_.edge[a])));
                        if(one) ok=_mm256_and_si256(ok,_mm256_cmpeq_epi32(app,_mm256_loadu_si256((__m256i*)&asks_.app[a])));
                        for(int q=_mm256_movemask_ps(_mm256_castsi256_ps(ok));q;q&=q-1) keep(waiting[asks_.pos[a+__builtin_ctz(q)]],b);
                    }
                }
                if(write){memo->to[q0]=begin; memo->riders[q0]=memo->free.size()-begin;}
            }
            freed=false;
        }
        MARK(2)
        if(pending<m){                   // new riders, one at a time, against every idle car near enough
            hit.assign((z+63)/64,0); known.assign(z,0); bool full=!use;
            auto item=[&](int b){return Item{s.iv[b],s.ie[b],s.ia[b],s.it[b]};};
            if(use){                     // only the cars standing where the unchanged evening had none need scoring
                odd.clear();
                for(int b=0;b<z;b++){int q=s.is[b]; where[q]=b; const auto &y=memo->idle[q]; if(t<y.from||t>=y.until) odd.push_back(b);}
                COUNT(N[1]+=odd.size();N[2]+=z;)
                cars.fill(odd.size(),nb,[&](int k){return item(odd[k]);}); for(int &p:cars.pos) if(p>=0) p=odd[p];
                for(int a=pending;a<m;a++) full|=memo->at[waiting[a]]<0;
            }
            if(!use) cars.fill(z,nb,item); else if(full) every.fill(z,nb,item);
            auto ahead=[&](int a){const auto &x=w.ask[waiting[a]]; const bool old=use&&memo->at[waiting[a]]>=0; look(live[a&1],use&&!old?every:cars,near.arrive+size_t(x.u)*w.nn,near.arrive_low+size_t(x.u)*nb,x.head,x.lim,near.id[int(w.road[x.edge].v)]>>6);};
            ahead(pending);
            for(int a=pending;a<m;a++){
                if(a+1<m) ahead(a+1);
                int i=waiting[a]; const auto &x=w.ask[i]; const float *row=near.arrive+size_t(x.u)*w.nn;
                const bool seen=use&&memo->at[i]>=0; const Bins& cars_=use&&!seen?every:cars; float lim=x.lim;
                if(seen){                // take the places that still have a car, nearest first, until there is one for every rider waiting
                    int have=0,stop=1<<30; const auto *e=memo->near.data()+memo->at[i],*end=e+memo->count[i];
                    for(;e<end&&e->first<=stop;e++){
                        int b=where[e->second]; if(b>=z||s.is[b]!=e->second) continue;
                        known[b]=e->first; hit[b>>6]|=1ULL<<(b&63); if(++have==m) stop=e->first;
                    }
                    if(stop<1<<30) lim=min(lim,float((stop-30)*x.speed*(1+1e-5)+1e-3));
                }
                __m256 room=_mm256_set1_ps(lim),head=_mm256_set1_ps(x.head); __m256i street=_mm256_set1_epi32(x.edge),app=_mm256_set1_epi32(x.app);
                for(int k:live[a&1]){
                    for(int b=cars_.at[k];b<cars_.at[k+1];b+=8){
                        __m256 d=_mm256_add_ps(_mm256_add_ps(_mm256_i32gather_ps(row,_mm256_loadu_si256((__m256i*)&cars_.v[b]),4),_mm256_loadu_ps(&cars_.x[b])),head);
                        __m256i ok=_mm256_or_si256(_mm256_castps_si256(_mm256_cmp_ps(d,room,_CMP_LE_OQ)),_mm256_cmpeq_epi32(street,_mm256_loadu_si256((__m256i*)&cars_.edge[b])));
                        if(one) ok=_mm256_and_si256(ok,_mm256_cmpeq_epi32(app,_mm256_loadu_si256((__m256i*)&cars_.app[b])));
                        int q=_mm256_movemask_ps(_mm256_castsi256_ps(ok)); if(!q) continue;
                        alignas(32) float far[8]; _mm256_store_ps(far,d); for(;q;q&=q-1){int e=__builtin_ctz(q); found.emplace_back(far[e],cars_.pos[b+e]);}
                    }
                }
                // With m riders waiting, the others hold at most m-1 cars, so this rider always gets one of its m nearest.
                // Anything farther, by a whole second or more, can never enter the solution or change a tie.
                float cut=1e30f;
                if(!write&&one&&rule.picky<=0&&(int)found.size()>m){      // cars on the rider's own street are always kept and never counted
                    sorted.clear(); for(auto &f:found) if(s.ie[f.second]!=x.edge) sorted.push_back(f.first);
                    if((int)sorted.size()>m){nth_element(sorted.begin(),sorted.begin()+m-1,sorted.end()); cut=sorted[m-1]+float(x.speed*1.001+.01);}
                }
                for(auto &f:found) if(f.first<=cut||s.ie[f.second]==x.edge) hit[f.second>>6]|=1ULL<<(f.second&63);
                found.clear();
                // Read the hits back in list order: ties between equal cars are settled by that order.
                s.cache[i].reserve(64);
                for(size_t h=0;h<hit.size();h++){for(uint64_t q=hit[h];q;q&=q-1) {
                    int b=h*64+__builtin_ctzll(q); if(known[b]){s.cache[i].push_back({idle[b],known[b],s.in[b],0});known[b]=0;} else keep(i,b);} hit[h]=0;}
                if(write){               // remember them, nearest first
                    memo->at[i]=memo->near.size(); memo->count[i]=s.cache[i].size();
                    for(const auto &e:s.cache[i]) memo->near.emplace_back(e.eta,s.spot[e.car]);
                    sort(memo->near.begin()+memo->at[i],memo->near.end());
                }
            }
        }
        MARK(3)
        const auto &match=matcher.run(g); MARK(4) COUNT(for(auto x:g) N[3]+=x->size();)
        for(int a=0;a<m;a++){
            int j=match[a]; if(j<0) continue;
            int i=waiting[a]; const auto &p=w.r[i]; auto &c=s.cars[j];
            int eta=find_if(g[a]->begin(),g[a]->end(),[&](Edge e){return e.car==j;})->eta;
            s.log[i]={double(j),double(t),double(eta),c.p.edge,c.p.frac,c.p.zone};
            if(write) memo->idle[s.spot[j]].until=t+10;
            s.version[j]++; s.busy[j]=true; s.dirty=true;
            if(p.dest.zone!=0){
                s.spot[j]=i; c.time=t+eta+p.duration+(w.away?w.away[i]:p.dest.zone<0?3600:0); c.p=p.dest; c.p.zone=abs(c.p.zone);
                s.events.emplace(c.time,j);
            }
            vector<Edge>().swap(s.cache[i]);
        }
        MARK(5)
    }
}

static State fresh(int nr,int nc,const Car* c,const double* taste){
    State s; s.cars.assign(c,c+nc); s.taste.assign(taste,taste+nc);
    s.log.assign(nr,Log{-1,-1,-1,-1,-1,-1}); s.version.assign(nc,0); s.busy.assign(nc,0); s.cache.resize(nr);
    s.spot.resize(nc); for(int j=0;j<nc;j++) s.spot[j]=nr+j;
    for(int j=0;j<nc;j++) s.events.emplace(c[j].time,j);
    return s;
}

// One whole evening under one rule.
extern "C" void evening(int nr,int nc,int nn,const float* table,const Road* road,const Rider* r,const Car* c,const double* taste,
                        double both,double picky,int limit,int start,int end,Log* log,const double* away,const Near* near){
    World w{nr,nn,table,road,r,away}; prepare(w,near); State s=fresh(nr,nc,c,taste);
    advance(w,s,start,end+610,{both,picky,limit},nullptr);
    copy(s.log.begin(),s.log.end(),log);
}

// jobs: [kind, from, count, offset, seed]. kind 0 instant move, 1 driven move, 2 remove, 3 add, 4 cancel recorded arrivals listed in absent.
// points: destination points, count rows from offset. fresh: cars for kind 3.
// out: gained, lost, own trips after the change, same cars' trips in the baseline, moved, mean delay, mean drive,
//      change in capped wait, early riders gained (asked before the fork, still waiting), own early trips
//      change in passenger minutes, own passenger minutes after the change
constexpr int W=12;
extern "C" void replay(int nr,int nc,int nn,const float* table,const Road* road,const Rider* r,const Car* c,const double* taste,
                       const double* speed,int start,int fork,int end,int lo,int hi,
                       int nj,const long long* jobs,const Point* points,const Car* extra,double* out,Log* base,Log* last,const double* away,const int* absent,const Near* near){
    World w{nr,nn,table,road,r,away}; prepare(w,near); Rule rule{0,0,0};
    State at=fresh(nr,nc,c,taste);
    advance(w,at,start,fork,rule,nullptr);
    Memo memo; memo.idle.resize(nr+nc+2*SPARE); memo.at.assign(nr,-1); memo.count.assign(nr,0); memo.write=true; memo.to.assign(nr+nc+2*SPARE,0); memo.riders.assign(nr+nc+2*SPARE,0);
    for(int j:at.idle) memo.idle[at.spot[j]].from=fork;
    State b=at; advance(w,b,fork,end+610,rule,nullptr,&memo); memo.write=false; memo.log=&b.log;
    for(int j:b.idle) if(!b.busy[j]) memo.idle[b.spot[j]].until=1<<30;
    copy(b.log.begin(),b.log.end(),base);
    auto wait=[&](const Log& x,int i){return x.car<0?600.:x.dispatch+x.eta-r[i].time;};
    for(int q=0;q<nj;q++){
        const long long* job=jobs+5*q; int k=job[2]; COUNT(auto t3=__rdtsc();) State s=at; COUNT(T[6]+=__rdtsc()-t3;) Move mv; vector<char> mine;
        if(job[0]==3){
            for(int e=0;e<k;e++){int j=s.cars.size(); s.cars.push_back(extra[job[3]+e]); s.taste.push_back(1); s.version.push_back(0); s.busy.push_back(0); s.spot.push_back(nr+j);
                s.events.emplace(s.cars[j].time,j); mv.who.push_back(j); mv.when.push_back(fork); mv.drive.push_back(0);}
            advance(w,s,fork,end+610,rule,nullptr,&memo);
        }else if(job[0]==4){
            s.gone.assign(s.cars.size(),0);
            for(int e=0;e<k;e++){int j=absent[job[3]+e]; s.gone[j]=1; mv.who.push_back(j); mv.when.push_back(fork); mv.drive.push_back(0);}
            advance(w,s,fork,end+610,rule,nullptr,&memo);
        }else{
            mv.from=job[1]; mv.left=k; mv.mode=job[0]; mv.seed=job[4]; mv.to=points+job[3]; mv.speed=speed;
            advance(w,s,fork,end+610,rule,&mv,&memo);
        }
        mine.assign(s.cars.size(),0); vector<double> since(s.cars.size(),1e18);
        for(size_t e=0;e<mv.who.size();e++){mine[mv.who[e]]=1; since[mv.who[e]]=mv.when[e];}
        double* o=out+W*q; fill(o,o+W,0.);
        for(int i=0;i<nr;i++){
            const auto &x=b.log[i],&y=s.log[i]; bool early=r[i].time<lo&&(x.car<0||x.dispatch>=fork);
            if(r[i].time>=lo&&r[i].time<hi){
                o[0]+=x.car<0&&y.car>=0; o[1]+=x.car>=0&&y.car<0;
                if(y.car>=0&&mine[int(y.car)]&&y.dispatch>=since[int(y.car)]) o[2]++;
                if(x.car>=0&&mine[int(x.car)]&&x.dispatch>=since[int(x.car)]) o[3]++;
                o[7]+=wait(y,i)-wait(x,i); o[10]+=((y.car>=0)-(x.car>=0))*r[i].duration/60;
                if(y.car>=0&&mine[int(y.car)]&&y.dispatch>=since[int(y.car)]) o[11]+=r[i].duration/60;
            }else if(early){ o[8]+=(y.car>=0)-(x.car>=0); if(y.car>=0&&mine[int(y.car)]&&y.dispatch>=fork) o[9]++; }
        }
        o[4]=mv.who.size(); for(size_t e=0;e<mv.who.size();e++){o[5]+=mv.when[e]-fork; o[6]+=mv.drive[e];}
        if(!mv.who.empty()){o[5]/=mv.who.size(); o[6]/=mv.who.size();}
        if(last&&q==nj-1) copy(s.log.begin(),s.log.end(),last);
    }
}
