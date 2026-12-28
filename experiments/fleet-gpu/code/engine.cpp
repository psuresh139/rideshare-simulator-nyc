// Sparse shortest augmenting paths. Each rider has a private unmatched column.
// Column prices remain feasible after extending the assignment by one row.
#include <vector>
#include <queue>
#include <algorithm>
#include <cmath>
#include <cstdint>
#include <limits>
using namespace std;
struct Edge {int car,eta,version; uint64_t rank;};
using Graph=vector<vector<Edge>>;
using Key=pair<long long,int>;
static vector<int> assign(const Graph& g,int nc,const vector<int>& penalty){
    int nr=g.size();
    vector<int> owner(nc,-1),answer(nr,-1),parent(nc),weight(nc),paid(nr);
    const long long inf=1LL<<60,bonus=1LL*(nr+1)*(481+*max_element(penalty.begin(),penalty.end()));
    vector<long long> price(nc),dist(nc,inf);
    vector<int> touched,done;
    for(int start=0;start<nr;start++){
        if(g[start].empty())continue;
        priority_queue<Key,vector<Key>,greater<Key>> q;
        int row=start,last=-1,drop=start;
        long long best=bonus,base=0;
        for(;;){
            if(base+bonus<best){best=base+bonus;last=-1;drop=row;}
            for(auto e:g[row]){
                int j=e.car,w=e.eta+penalty[row];
                long long d=base+w-price[j];
                if(d>=best||d>=dist[j])continue;
                if(dist[j]==inf)touched.push_back(j);
                dist[j]=d;parent[j]=row;weight[j]=w;
                if(owner[j]<0){best=d;last=j;}
                else q.emplace(d,j);
            }
            while(!q.empty()&&dist[q.top().second]!=q.top().first)q.pop();
            if(q.empty()||q.top().first>=best)break;
            int j=q.top().second;q.pop();done.push_back(j);
            row=owner[j];base=dist[j]-paid[row]+price[j];
        }
        for(int j:done)price[j]-=best-dist[j];
        for(int j:touched)dist[j]=inf;
        touched.clear();done.clear();
        if(last<0){last=answer[drop];answer[drop]=-1;}
        while(last>=0){
            int i=parent[last],prev=answer[i];
            owner[last]=i;answer[i]=last;paid[i]=weight[last];last=prev;
        }
    }
    return answer;
}
extern "C" void optimum(int nr,int nc,int *cost,int *out){
    Graph g(nr);
    for(int i=0;i<nr;i++)for(int j=0;j<nc;j++)if(cost[i*nc+j]>=0)g[i].push_back({j,cost[i*nc+j],0,0});
    auto x=assign(g,nc,vector<int>(nr));copy(x.begin(),x.end(),out);
}
static uint64_t mix(uint64_t x){
    x+=0x9e3779b97f4a7c15ULL;
    x=(x^(x>>30))*0xbf58476d1ce4e5b9ULL;
    x=(x^(x>>27))*0x94d049bb133111ebULL;
    return x^(x>>31);
}
struct Point {double edge,frac,zone,area;};
struct Car {Point p;double time,app,share;};
struct Rider {Point p,dest;double time,app,speed,duration,key;};
struct Log {double car,dispatch,eta,edge,frac,zone;};
struct Road {double u,v,w;};
static_assert(sizeof(Rider)==13*sizeof(double)&&sizeof(Car)==7*sizeof(double));
extern "C" void run(int nr,int nc,int nn,const float* table,const Road* road,const Rider* r,Car* c,Log* log,
                    int arm,int batch,int access,double multi,int delay,int start,int end,long long* stats,const double* forecast){
    vector<int> version(nc),idle,waiting;
    priority_queue<pair<int,int>,vector<pair<int,int>>,greater<pair<int,int>>> events;
    for(int j=0;j<nc;j++)events.emplace(c[j].time,j);
    Graph cache(nr);vector<bool> busy(nc);
    int next=0;
    for(int t=start;t<=end+600;t+=batch){
        idle.erase(remove_if(idle.begin(),idle.end(),[&](int j){return busy[j];}),idle.end());
        int old=idle.size();
        while(!events.empty()&&events.top().first<=t){busy[events.top().second]=false;idle.push_back(events.top().second);events.pop();}
        waiting.erase(remove_if(waiting.begin(),waiting.end(),[&](int i){return log[i].car>=0||t-r[i].time>=600;}),waiting.end());
        int pending=waiting.size();
        while(next<nr&&r[next].time<=t)waiting.push_back(next++);
        int m=waiting.size();
        if(!m||idle.empty())continue;
        Graph g(m),second(m);
        vector<int> penalty(m);
        vector<uint64_t> ranks;
        int cuts=0;
        for(int a=0;a<m;a++){
            int i=waiting[a];auto &p=r[i];int age=t-p.time;
            auto &edges=cache[i];
            edges.erase(remove_if(edges.begin(),edges.end(),[&](Edge e){return e.version!=version[e.car]||e.eta+age>=600;}),edges.end());
            Road to=road[int(p.p.edge)];
            for(int b=a<pending?old:0;b<(int)idle.size();b++){
                int j=idle[b];auto &x=c[j].p;auto from=road[int(x.edge)];
                double d=(x.edge==p.p.edge&&x.frac<=p.p.frac)?(p.p.frac-x.frac)*from.w:
                    (1-x.frac)*from.w+table[int(from.v)*nn+int(to.u)]+p.p.frac*to.w;
                int eta=access+int(ceil(d/p.speed));
                if(eta<=480&&age+eta<600)edges.push_back({j,eta,version[j],mix((uint64_t(p.key)<<32)^uint64_t(j))});
            }
            if(arm==8)penalty[a]=int(forecast[i]/10);
            for(auto e:edges){
                int j=e.car;bool mismatch=c[j].app!=p.app;
                stats[0]++;stats[1]+=mismatch;
                if(arm==9 && e.rank/18446744073709551616.0<multi){stats[2]++;continue;}
                if(arm==4){cuts+=mismatch;ranks.push_back(e.rank);}
                if(((arm==1||arm==2||arm==3||(arm==6&&age<60))&&mismatch&&c[j].share>=multi)
                    ||(arm==5&&c[j].p.area!=p.p.area)){stats[2]++;continue;}
                (arm==3&&p.app?second:g)[a].push_back(e);
            }
        }
        if(arm==4&&cuts){
            nth_element(ranks.begin(),ranks.begin()+cuts-1,ranks.end());
            auto threshold=ranks[cuts-1];stats[2]+=cuts;
            for(auto &v:g)v.erase(remove_if(v.begin(),v.end(),[&](Edge e){return e.rank<=threshold;}),v.end());
        }
        vector<int> match;
        if(arm==7){
            match.assign(m,-1);vector<bool> used(nc);
            for(int a=0;a<m;a++){
                int best=481;
                for(auto e:g[a])if(!used[e.car]&&e.eta<best){match[a]=e.car;best=e.eta;}
                if(match[a]>=0)used[match[a]]=true;
            }
        }else match=assign(g,nc,penalty);
        if(arm==3){
            auto y=assign(second,nc,penalty);
            for(int a=0;a<m;a++)if(y[a]>=0)match[a]=y[a];
        }
        vector<int> winner(nc,-1),eta(m);
        for(int a=0;a<m;a++){
            int j=match[a];if(j<0)continue;
            for(auto e:cache[waiting[a]])if(e.car==j){eta[a]=e.eta;break;}
            int b=winner[j];
            if(b>=0)stats[3]++;
            if(b<0||eta[a]<eta[b])winner[j]=a;
        }
        for(int a=0;a<m;a++){
            int j=match[a];if(j<0||winner[j]!=a)continue;
            int i=waiting[a];auto &p=r[i];
            log[i]={double(j),double(t),double(eta[a]),c[j].p.edge,c[j].p.frac,c[j].p.zone};
            version[j]++;busy[j]=true;
            c[j].time=t+eta[a]+p.duration;
            if(p.dest.zone==0||(p.dest.zone<0&&delay==0))c[j].time=1e9;
            else {
                if(p.dest.zone<0)c[j].time+=delay;
                c[j].p=p.dest;c[j].p.zone=abs(c[j].p.zone);
                events.emplace(c[j].time,j);
            }
            vector<Edge>().swap(cache[i]);
        }
    }
}
