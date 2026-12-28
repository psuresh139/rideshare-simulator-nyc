// Turn target counts into places. For each app and layout: keep the lowest car IDs in each zone up to its target, then fill the short zones
// in ascending order, each time from the nearest zone that still has cars to spare (directed zone cost, lower zone, then lower ID).
// zone: zone index of each idle car, cars in ascending ID order. slot: -1 to stay, else target zone * n + how many cars were sent there before it.
#include <vector>
#include <cstdlib>
extern "C" void assign_all(int layouts,int zones,int n,const int* zone,const int* target,const double* cost,int* slot){
    std::vector<std::vector<int>> at(zones); for(int j=0;j<n;j++) at[zone[j]].push_back(j);
    std::vector<int> next(zones);
    for(int q=0;q<layouts;q++){
        const int* want=target+size_t(q)*zones; int* out=slot+size_t(q)*n; int sum=0;
        for(int j=0;j<n;j++) out[j]=-1;
        for(int z=0;z<zones;z++){int h=at[z].size(); if(want[z]<0) abort(); sum+=want[z]; next[z]=want[z]<h?want[z]:h;}
        if(sum!=n) abort();
        for(int z=0;z<zones;z++) for(int k=0,lack=want[z]-int(at[z].size());k<lack;k++){
            int best=-1; for(int o=0;o<zones;o++) if(next[o]<int(at[o].size())&&(best<0||cost[o*zones+z]<cost[best*zones+z])) best=o;
            if(best<0) abort();
            out[at[best][next[best]++]]=z*n+k;
        }
    }
}
