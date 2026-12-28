// Runs one dumped future through both exact engines and compares every byte. Built for x86, so on an ARM Mac it runs under Rosetta.
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <dlfcn.h>
#include <vector>
using namespace std;
struct Near {const float *arrive,*leave,*arrive_low,*leave_low; const int* id; int blocks;};
template<class T> static vector<T> take(FILE* f){long long n; if(fread(&n,8,1,f)!=1) exit(4); vector<T> v(n/sizeof(T)); if(n&&fread(v.data(),1,n,f)!=(size_t)n) exit(4); return v;}
typedef void (*Slow)(int,int,int,const float*,const double*,const double*,const double*,const double*,const double*,int,int,int,int,int,int,const int*,const int*,const double*,int,int*,double*,double*,const double*);
typedef void (*Fast)(int,int,int,const float*,const double*,const double*,const double*,const double*,const double*,int,int,int,int,int,int,const int*,const int*,const double*,int,int*,double*,double*,const double*,const Near*);
int main(int,char** a){
    FILE* f=fopen(a[3],"rb"); auto h=take<int>(f); auto table=take<float>(f); auto road=take<double>(f),r=take<double>(f),c=take<double>(f),away=take<double>(f),speed=take<double>(f);
    auto first=take<int>(f),car=take<int>(f); auto to=take<double>(f); auto arrive=take<float>(f),leave=take<float>(f),al=take<float>(f),ll=take<float>(f); auto id=take<int>(f);
    int nr=h[0],nc=h[1],nn=h[2],nj=h[7]; vector<double> taste(nc,1),out[2],log[2]; vector<int> drive[2];
    Near near{arrive.data(),leave.data(),al.data(),ll.data(),id.data(),h[8]};
    for(int k=0;k<2;k++){
        out[k].assign(2*nj,-1); log[k].assign(size_t(6)*nj*nr,-1); drive[k].assign(car.size()+1,-1);
        void* s=dlopen(a[1+k],RTLD_NOW|RTLD_LOCAL); if(!s){puts(dlerror());return 3;} void* p=dlsym(s,"layouts");
        #define ARGS nr,nc,nn,table.data(),road.data(),r.data(),c.data(),taste.data(),speed.data(),h[3],h[3],h[4],h[5],h[6],nj,first.data(),car.data(),to.data(),1,drive[k].data(),out[k].data(),log[k].data(),away.data()
        if(k) ((Fast)p)(ARGS,&near); else ((Slow)p)(ARGS);
    }
    bool same=!memcmp(log[0].data(),log[1].data(),log[0].size()*8)&&!memcmp(out[0].data(),out[1].data(),out[0].size()*8)&&drive[0]==drive[1];
    size_t moved=0; for(size_t i=0;i<size_t(6)*nr;i++) moved+=log[0][i]!=log[0][i+size_t(6)*nr*(nj-1)];
    printf("%zu %.0f\n",moved,out[0][0]); return same?0:1;
}
