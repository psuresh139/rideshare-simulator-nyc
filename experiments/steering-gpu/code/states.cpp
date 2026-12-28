// The study engine with one more entry point: the state of an evening after orders given at several moments.
// exact.cpp and engine.cpp are step 1's files, byte for byte.
#include "exact.cpp"

// orders: when each was given (a tick), its movers first[p]..first[p+1] in ascending ID, their places, and street speed by area for each order.
// The rest is as in state(): the evening frozen at `fork`, after cars due by then are free and before anyone is matched.
extern "C" void played(int nr,int nc,int nn,const float* table,const Road* road,const Rider* r,const Car* c,const double* taste,int start,int fork,const double* away,
                       int orders,const int* when,const int* first,const int* car,const Point* to,const double* speed,int areas,int* drive,
                       int* count,int* idle,char* busy,Car* cars,Log* log){
    World w{nr,nn,table,road,r,away}; Rule rule{0,0,0}; State s=fresh(nr,nc,c,taste); int t=start;
    for(int p=0;p<orders;p++){
        advance(w,s,t,when[p],rule,nullptr);
        Place put{first[p+1]-first[p],1,car+first[p],to+first[p],speed+size_t(p)*areas,drive+first[p]};
        advance(w,s,when[p],when[p]+10,rule,nullptr,put.k?&put:nullptr); t=when[p]+10;
    }
    advance(w,s,t,fork,rule,nullptr);
    s.idle.erase(remove_if(s.idle.begin(),s.idle.end(),[&](int j){return s.busy[j];}),s.idle.end());
    while(!s.events.empty()&&s.events.top().first<=fork){int j=s.events.top().second;s.events.pop();s.busy[j]=false;s.idle.push_back(j);}
    count[0]=s.idle.size(); copy(s.idle.begin(),s.idle.end(),idle); copy(s.busy.begin(),s.busy.end(),busy);
    copy(s.cars.begin(),s.cars.end(),cars); copy(s.log.begin(),s.log.end(),log);
}
