// The rollout, written plainly. One future, one set of moves. Every other version must agree with this one, rider for rider.
// Each ten seconds: cars that are due come free, then the oldest waiting rider takes the closest eligible free car on their app, lower ID on ties.
#include <vector>
#include <cmath>
using namespace std;
struct Point {double edge,frac,zone,area;};
struct Car {Point p;double time,app,share;};
struct Rider {Point p,dest;double time,app,speed,duration,key;};
struct Road {double u,v,w;};
static_assert(sizeof(Rider)==13*sizeof(double)&&sizeof(Car)==7*sizeof(double));

// table is transposed: one row per arrival node. zone_index turns a zone ID into 0..zones-1.
// log: car, dispatch second, pickup seconds per rider, -1 if missed. free_cars: idle cars at the target second by app and zone, before dispatch.
// Returns 0, or 1 if a mover is not an idle car, 2 if movers are not in ascending order without repeats.
extern "C" int rollout(int riders,int fleet,int nodes,const float* table,const Road* road,const Rider* r,const Car* c,const double* away,const double* speed,
                       int t0,int stop,int lo,int hi,int target,int moves,const int* mover,const Point* to,const int* zone_index,int zones,
                       double* out,int* log,int* free_cars,int* drive){
    vector<Car> cars(c,c+fleet); vector<char> idle(fleet,0),coming(fleet,1); vector<int> waiting; int next=0;
    auto distance=[&](const Point& x,const Point& y){
        const Road &from=road[int(x.edge)],&at=road[int(y.edge)];
        if(x.edge==y.edge&&x.frac<=y.frac) return (y.frac-x.frac)*from.w;
        return (1-x.frac)*from.w+table[size_t(at.u)*nodes+size_t(from.v)]+y.frac*at.w;
    };
    for(int i=0;i<3*riders;i++) log[i]=-1;
    for(int i=0;i<2*zones;i++) free_cars[i]=0;
    for(int t=t0;t<stop;t+=10){
        for(int j=0;j<fleet;j++) if(coming[j]&&cars[j].time<=t){coming[j]=0;idle[j]=1;}
        if(t==t0) for(int m=0;m<moves;m++){
            int j=mover[m]; if(m&&mover[m-1]>=j) return 2; if(j<0||j>=fleet||!idle[j]) return 1;
            drive[m]=int(ceil(distance(cars[j].p,to[m])/speed[int(to[m].area)]));
            cars[j].p=to[m]; cars[j].time=t+drive[m];
            if(drive[m]>0){idle[j]=0;coming[j]=1;}
        }
        if(t==target) for(int j=0;j<fleet;j++) if(idle[j]) free_cars[int(cars[j].app)*zones+zone_index[int(cars[j].p.zone)]]++;
        while(next<riders&&r[next].time<=t) waiting.push_back(next++);
        vector<int> still,free; for(int j=0;j<fleet;j++) if(idle[j]) free.push_back(j);
        for(int i:waiting){
            int age=t-int(r[i].time),best=-1,near=0; if(age>=600) continue;
            for(int j:free) if(idle[j]&&cars[j].app==r[i].app){
                int eta=30+int(ceil(distance(cars[j].p,r[i].p)/r[i].speed));
                if(eta<=480&&age+eta<600&&(best<0||eta<near)){best=j;near=eta;}
            }
            if(best<0){still.push_back(i);continue;}
            log[3*i]=best;log[3*i+1]=t;log[3*i+2]=near; idle[best]=0;
            if(r[i].dest.zone!=0){cars[best].p=r[i].dest;cars[best].time=t+near+r[i].duration+away[i];coming[best]=1;}
        }
        waiting=still;
    }
    out[0]=out[1]=0;
    for(int i=0;i<riders;i++) if(r[i].time>=lo&&r[i].time<hi){
        bool got=log[3*i]>=0; out[1]+=got; out[0]+=got?log[3*i+1]+log[3*i+2]-r[i].time:600;
    }
    return 0;
}
