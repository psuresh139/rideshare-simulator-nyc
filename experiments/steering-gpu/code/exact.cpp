// Private copy of src/manhattan_matching/moves/moves.cpp with a one-shot layout hook at the fork and new entry points at the end. Nothing else is changed.
// Many supply changes from one frozen instant. The matcher is the byte-for-byte study engine.
#include "engine.cpp"

struct Rule {double both, picky; int limit;};   // share on both apps, share refusing trips longer than limit seconds
struct State {
    vector<Car> cars; vector<double> taste; vector<Log> log; vector<int> version,idle,waiting; vector<char> busy,gone;
    priority_queue<pair<int,int>,vector<pair<int,int>>,greater<pair<int,int>>> events;
    Graph cache; int next=0;
};
struct Move {int from=-1,left=0,mode=0; uint64_t seed=0; const Point* to=nullptr; const double* speed=nullptr;
             vector<int> who; vector<double> when,drive;};   // mode 0 instant, 1 driven, 2 removed

// table is transposed: one row per arrival node, so scanning idle cars for one rider stays in one row.
struct World {int nr,nn; const float* table; const Road* road; const Rider* r; const double* away=nullptr;};

// One layout, applied once at the 17:00 tick after the event drain. Cars come in ascending ID order, all idle.
// mode 0 instant, 1 driven (delay from the directed drive), 2 delays given by the caller (tests only).
struct Place {int k=0,mode=0; const int* car=nullptr; const Point* to=nullptr; const double* speed=nullptr; int* drive=nullptr;};
static double reach(const World& w,const Point& x,const Point& y);
static void place(const World& w,State& s,int& old,int t,const Place& p){
    auto &idle=s.idle; vector<char> mine(s.cars.size(),0),free(s.cars.size(),0); vector<int> now;
    for(int j:idle) free[j]=1;
    for(int e=0;e<p.k;e++){
        int j=p.car[e],d=0; if(!free[j]||s.busy[j]||(e&&p.car[e-1]>=j)) abort();
        if(p.mode==1) d=int(ceil(reach(w,s.cars[j].p,p.to[e])/p.speed[int(p.to[e].area)]));
        if(p.mode==2) d=p.drive[e];
        if(p.drive) p.drive[e]=d;
        s.version[j]++; s.cars[j].p=p.to[e]; s.cars[j].time=t+d; mine[j]=1;
        if(d==0) now.push_back(j); else {s.busy[j]=true; s.events.emplace(t+d,j);}
    }
    int kept=0; for(int b=0;b<old;b++) kept+=!mine[idle[b]];
    idle.erase(remove_if(idle.begin(),idle.end(),[&](int j){return mine[j];}),idle.end()); old=kept;
    idle.insert(idle.end(),now.begin(),now.end());
}

static double reach(const World& w,const Point& x,const Point& y){
    auto from=w.road[int(x.edge)],to=w.road[int(y.edge)];
    return (x.edge==y.edge&&x.frac<=y.frac)?(y.frac-x.frac)*from.w:
        (1-x.frac)*from.w+w.table[int(to.u)*w.nn+int(from.v)]+y.frac*to.w;
}

static void advance(const World& w,State& s,int start,int stop,const Rule& rule,Move* mv,const Place* put=nullptr){
    for(int t=start;t<stop;t+=10){
        auto &idle=s.idle; auto &waiting=s.waiting;
        idle.erase(remove_if(idle.begin(),idle.end(),[&](int j){return s.busy[j];}),idle.end());
        int old=idle.size();
        while(!s.events.empty()&&s.events.top().first<=t){int j=s.events.top().second;s.events.pop(); if(!s.gone.empty()&&s.gone[j]) continue; s.busy[j]=false;idle.push_back(j);}
        if(put){place(w,s,old,t,*put); put=nullptr;}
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
                    s.cars[j].p=mv->to[k]; s.cars[j].time=t+d;
                }
                mv->who.push_back(j); mv->when.push_back(t); mv->drive.push_back(d);
                if(mv->mode==0||(mv->mode==1&&d==0)) now.push_back(j);
                else {s.busy[j]=true; if(mv->mode==1) s.events.emplace(t+int(d),j);}
            }
            if(!pool.empty()){
                auto gone=[&](int j){for(auto &x:pool) if(x.second==j) return true; return false;};
                int kept=0; for(int b=0;b<old;b++) kept+=!gone(idle[b]);
                idle.erase(remove_if(idle.begin(),idle.end(),gone),idle.end()); old=kept;
                idle.insert(idle.end(),now.begin(),now.end());
            }
        }
        waiting.erase(remove_if(waiting.begin(),waiting.end(),[&](int i){return s.log[i].car>=0||t-w.r[i].time>=600;}),waiting.end());
        int pending=waiting.size();
        while(s.next<w.nr&&w.r[s.next].time<=t) waiting.push_back(s.next++);
        int m=waiting.size(); if(!m||idle.empty()) continue;
        Graph g(m);
        for(int a=0;a<m;a++){
            int i=waiting[a]; const auto &p=w.r[i]; int age=t-p.time; auto &edges=s.cache[i];
            bool far=rule.picky>0&&p.duration>rule.limit;
            edges.erase(remove_if(edges.begin(),edges.end(),[&](Edge e){return e.version!=s.version[e.car]||e.eta+age>=600;}),edges.end());
            for(int b=a<pending?old:0;b<(int)idle.size();b++){
                int j=idle[b]; const auto &c=s.cars[j];
                // The rule never changes within a run, so cars it bars need no pickup time.
                if((c.app!=p.app&&c.share>=rule.both)||(far&&s.taste[j]<rule.picky)) continue;
                int eta=30+int(ceil(reach(w,c.p,p.p)/p.speed));
                if(eta<=480&&age+eta<600) edges.push_back({j,eta,s.version[j],0});
            }
            g[a]=edges;
        }
        auto match=assign(g,s.cars.size(),vector<int>(m));
        for(int a=0;a<m;a++){
            int j=match[a]; if(j<0) continue;
            int i=waiting[a]; const auto &p=w.r[i]; auto &c=s.cars[j];
            int eta=find_if(g[a].begin(),g[a].end(),[&](Edge e){return e.car==j;})->eta;
            s.log[i]={double(j),double(t),double(eta),c.p.edge,c.p.frac,c.p.zone};
            s.version[j]++; s.busy[j]=true;
            if(p.dest.zone!=0){
                c.time=t+eta+p.duration+(w.away?w.away[i]:p.dest.zone<0?3600:0); c.p=p.dest; c.p.zone=abs(c.p.zone);
                s.events.emplace(c.time,j);
            }
            vector<Edge>().swap(s.cache[i]);
        }
    }
}

static State fresh(int nr,int nc,const Car* c,const double* taste){
    State s; s.cars.assign(c,c+nc); s.taste.assign(taste,taste+nc);
    s.log.assign(nr,Log{-1,-1,-1,-1,-1,-1}); s.version.assign(nc,0); s.busy.assign(nc,0); s.cache.resize(nr);
    for(int j=0;j<nc;j++) s.events.emplace(c[j].time,j);
    return s;
}

// One whole evening under one rule.
extern "C" void evening(int nr,int nc,int nn,const float* table,const Road* road,const Rider* r,const Car* c,const double* taste,
                        double both,double picky,int limit,int start,int end,Log* log,const double* away){
    World w{nr,nn,table,road,r,away}; State s=fresh(nr,nc,c,taste);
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
                       int nj,const long long* jobs,const Point* points,const Car* extra,double* out,Log* base,Log* last,const double* away,const int* absent){
    World w{nr,nn,table,road,r,away}; Rule rule{0,0,0};
    State at=fresh(nr,nc,c,taste);
    advance(w,at,start,fork,rule,nullptr);
    State b=at; advance(w,b,fork,end+610,rule,nullptr);
    copy(b.log.begin(),b.log.end(),base);
    auto wait=[&](const Log& x,int i){return x.car<0?600.:x.dispatch+x.eta-r[i].time;};
    for(int q=0;q<nj;q++){
        const long long* job=jobs+5*q; int k=job[2]; State s=at; Move mv; vector<char> mine;
        if(job[0]==3){
            for(int e=0;e<k;e++){int j=s.cars.size(); s.cars.push_back(extra[job[3]+e]); s.taste.push_back(1); s.version.push_back(0); s.busy.push_back(0);
                s.events.emplace(s.cars[j].time,j); mv.who.push_back(j); mv.when.push_back(fork); mv.drive.push_back(0);}
            advance(w,s,fork,end+610,rule,nullptr);
        }else if(job[0]==4){
            s.gone.assign(s.cars.size(),0);
            for(int e=0;e<k;e++){int j=absent[job[3]+e]; s.gone[j]=1; mv.who.push_back(j); mv.when.push_back(fork); mv.drive.push_back(0);}
            advance(w,s,fork,end+610,rule,nullptr);
        }else{
            mv.from=job[1]; mv.left=k; mv.mode=job[0]; mv.seed=job[4]; mv.to=points+job[3]; mv.speed=speed;
            advance(w,s,fork,end+610,rule,&mv);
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

// Many layouts of one evening from one fork. first[q]..first[q+1] are the movers of layout q. A layout with no movers never enters the hook.
// out per layout: capped wait summed over the cohort, riders served in the cohort. logs, if given, holds every rider of every layout.
extern "C" void layouts(int nr,int nc,int nn,const float* table,const Road* road,const Rider* r,const Car* c,const double* taste,const double* speed,
                        int start,int fork,int end,int lo,int hi,int nj,const int* first,const int* car,const Point* to,int mode,int* drive,
                        double* out,Log* logs,const double* away){
    World w{nr,nn,table,road,r,away}; Rule rule{0,0,0}; State at=fresh(nr,nc,c,taste); advance(w,at,start,fork,rule,nullptr);
    for(int q=0;q<nj;q++){
        State s=at; int a=first[q]; Place p{first[q+1]-a,mode,car+a,to+a,speed,drive?drive+a:nullptr};
        advance(w,s,fork,end+610,rule,nullptr,p.k?&p:nullptr);
        double loss=0,got=0;
        for(int i=0;i<nr;i++) if(r[i].time>=lo&&r[i].time<hi){const auto &x=s.log[i]; got+=x.car>=0; loss+=x.car<0?600.:x.dispatch+x.eta-r[i].time;}
        out[2*q]=loss; out[2*q+1]=got;
        if(logs) copy(s.log.begin(),s.log.end(),logs+size_t(q)*nr);
    }
}

// The state at the fork, just after the event drain, optionally after a layout has been applied.
// count: idle, old, waiting, next, events. cars gets every car's place and time.
extern "C" void state(int nr,int nc,int nn,const float* table,const Road* road,const Rider* r,const Car* c,const double* taste,int start,int fork,const double* away,
                      int k,int mode,const int* car,const Point* to,const double* speed,int* drive,
                      int* count,int* idle,int* waiting,int* when,int* who,Car* cars,char* busy,Log* log){
    World w{nr,nn,table,road,r,away}; State s=fresh(nr,nc,c,taste); advance(w,s,start,fork,{0,0,0},nullptr);
    s.idle.erase(remove_if(s.idle.begin(),s.idle.end(),[&](int j){return s.busy[j];}),s.idle.end()); int old=s.idle.size();
    while(!s.events.empty()&&s.events.top().first<=fork){int j=s.events.top().second;s.events.pop();s.busy[j]=false;s.idle.push_back(j);}
    if(k) place(w,s,old,fork,Place{k,mode,car,to,speed,drive});
    count[0]=s.idle.size();count[1]=old;count[2]=s.waiting.size();count[3]=s.next;
    copy(s.idle.begin(),s.idle.end(),idle);copy(s.waiting.begin(),s.waiting.end(),waiting);
    int e=0; while(!s.events.empty()){when[e]=s.events.top().first;who[e++]=s.events.top().second;s.events.pop();} count[4]=e;
    copy(s.cars.begin(),s.cars.end(),cars);copy(s.busy.begin(),s.busy.end(),busy);copy(s.log.begin(),s.log.end(),log);
}
// Plain greedy, one pair at a time: oldest waiting rider takes the closest eligible free car on their app, lower ID on ties.
extern "C" void greedy(int nr,int nc,int nn,const float* table,const Road* road,const Rider* r,const Car* c,const double* taste,int start,int fork,int end,const double* away,
                       int k,const int* car,const Point* to,Log* log){
    World w{nr,nn,table,road,r,away}; State s=fresh(nr,nc,c,taste); advance(w,s,start,fork,{0,0,0},nullptr);
    for(int t=fork;t<end+610;t+=10){
        auto &idle=s.idle; auto &waiting=s.waiting;
        idle.erase(remove_if(idle.begin(),idle.end(),[&](int j){return s.busy[j];}),idle.end()); int old=idle.size();
        while(!s.events.empty()&&s.events.top().first<=t){int j=s.events.top().second;s.events.pop();s.busy[j]=false;idle.push_back(j);}
        if(t==fork&&k) place(w,s,old,t,Place{k,0,car,to,nullptr,nullptr});
        waiting.erase(remove_if(waiting.begin(),waiting.end(),[&](int i){return s.log[i].car>=0||t-r[i].time>=600;}),waiting.end());
        while(s.next<nr&&r[s.next].time<=t) waiting.push_back(s.next++);
        for(int i:waiting){
            const auto &p=r[i]; int age=t-p.time,best=-1,near=0;
            for(int j:idle){
                if(s.busy[j]||s.cars[j].app!=p.app) continue;
                int eta=30+int(ceil(reach(w,s.cars[j].p,p.p)/p.speed));
                if(eta<=480&&age+eta<600&&(best<0||eta<near||(eta==near&&j<best))){best=j;near=eta;}
            }
            if(best<0) continue;
            auto &x=s.cars[best]; s.log[i]={double(best),double(t),double(near),x.p.edge,x.p.frac,x.p.zone}; s.busy[best]=true;
            if(p.dest.zone!=0){x.time=t+near+p.duration+away[i]; x.p=p.dest; s.events.emplace(int(x.time),best);}
        }
    }
    copy(s.log.begin(),s.log.end(),log);
}
