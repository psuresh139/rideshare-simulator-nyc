// How many rider-car pairs a second can the card score by brute force? Real table size, random nodes, many replays at once.
#include <cstdio>
#include <vector>
#include <random>
#include <cuda_runtime.h>
__global__ void score(const float* T,int nn,const int* u,const int* v,const float* tail,int R,int C,int* near){
    int g=blockIdx.x,r=threadIdx.x; if(r>=R) return; const float* row=T+(size_t)u[(g*R+r)&65535]*nn; int base=(g*977)&65535,k=0; float best=1e30f;
    for(int c=0;c<C;c++){int q=(base+c)&65535; float d=row[v[q]]+tail[q]; k+=d<600.f; best=fminf(best,d);} near[g*R+r]=k+(best<0);
}
int main(){
    int nn=6387,R=54,C=4666,G=4096; std::mt19937 m(1); std::vector<float> t((size_t)nn*nn),x(65536); std::vector<int> u(65536),v(65536);
    for(auto&a:t)a=m()%16000; for(auto&a:x)a=m()%50; for(auto&a:u)a=m()%nn; for(auto&a:v)a=m()%nn;
    float*T,*X;int*U,*V,*O; cudaMalloc(&T,t.size()*4);cudaMalloc(&X,65536*4);cudaMalloc(&U,65536*4);cudaMalloc(&V,65536*4);cudaMalloc(&O,(size_t)G*R*4);
    cudaMemcpy(T,t.data(),t.size()*4,cudaMemcpyHostToDevice);cudaMemcpy(X,x.data(),65536*4,cudaMemcpyHostToDevice);cudaMemcpy(U,u.data(),65536*4,cudaMemcpyHostToDevice);cudaMemcpy(V,v.data(),65536*4,cudaMemcpyHostToDevice);
    for(int i=0;i<3;i++){cudaEvent_t a,b;cudaEventCreate(&a);cudaEventCreate(&b);cudaEventRecord(a);score<<<G,64>>>(T,nn,U,V,X,R,C,O);cudaEventRecord(b);cudaEventSynchronize(b);float ms;cudaEventElapsedTime(&ms,a,b);printf("%.2f billion pairs a second, %s\n",(double)G*R*C/ms/1e6,cudaGetErrorString(cudaGetLastError()));}
}
