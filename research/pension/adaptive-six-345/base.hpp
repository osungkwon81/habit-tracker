#pragma once
#include <algorithm>
#include <array>
#include <cassert>
#include <cmath>
#include <cstdint>
#include <ctime>
#include <fstream>
#include <iomanip>
#include <iostream>
#include <numeric>
#include <random>
#include <string>
#include <tuple>
#include <unordered_set>
#include <vector>
using namespace std;
constexpr uint64_t seed=20261219082543ULL;
constexpr int limit=346,train=16,validate=128;
constexpr int p10[]={1,10,100,1000,10000,100000,1000000};
constexpr int grade[]={0,1,4,10,20,35,65};
using Batch=array<int,4>;
using History=array<int,346>;
using Spec=array<int,16>;
uint64_t mix64(uint64_t z){
    z+=0x9e3779b97f4a7c15ULL;z=(z^(z>>30))*0xbf58476d1ce4e5b9ULL;
    z=(z^(z>>27))*0x94d049bb133111ebULL;return z^(z>>31);
}
double uniform01(uint64_t x){return ((mix64(x)>>11)+1.)/9007199254740994.;}
int choice(uint64_t x,int max){return int(uniform01(x)*max);}
int wrap(int x,int n=10){return (x%n+n)%n;}
int digit(int x,int j){return x/p10[j]%10;}
int distance10(int x,int y){int d=abs(x-y);return min(d,10-d);}
int suffix(int x,int y){
    int d=abs(x-y);return d%10?0:d%100?1:d%1000?2:d%10000?3:d%100000?4:d?5:6;
}
struct Counts{
    array<int,12> v{};
    void add(int a,int b){for(int j=0;j<a;j++)v[j]++;for(int j=0;j<b;j++)v[j+6]++;}
    void print(ostream &f)const{for(int x:v)f<<','<<x;}
};
struct Mark{
    uint64_t left=13,right=23;
    void push(const Batch &v){
        uint64_t a=uint64_t(v[0])*1000000+v[1],b=uint64_t(v[2])*1000000+v[3];
        left=(left^a)*0x9ddfea08eb382d69ULL+b;
        right=(right+b)*0xbf58476d1ce4e5b9ULL^a;
    }
    bool operator==(const Mark& b)const{return left==b.left&&right==b.right;}
};
struct Hash{size_t operator()(const Mark& a)const{return mix64(a.left+mix64(a.right));}};
int identity;
uint64_t keyFor(int r,int rep){
    return mix64(seed+10000019ULL*rep+1009ULL*r);
}
template<size_t N>
int weighted(const array<double,N>& w,double sum,uint64_t key){
    double x=uniform01(key)*sum;
    for(int i=0;i<int(N);i++){x-=w[i];if(x<=0&&w[i]>0)return i;}
    for(int i=int(N)-1;i>=0;i--)if(w[i]>0)return i;
    throw runtime_error("empty choice");
}
struct Trial{
    int both[4]{};
    int id=0;Spec config{};
    int wins=0,second=0,seventh=0;
    Mark fingerprint;
    auto quality()const{
        return make_tuple(accumulate(both,both+4,0)+*min_element(both,both+4),wins,second,seventh,-id);
    }
    void evaluate(const Batch& batch,int r,int y){
        fingerprint.push(batch);
        int early=max(suffix(batch[0],y),suffix(batch[1],y));
        int full=max(early,max(suffix(batch[2],y),suffix(batch[3],y)));
        both[(r-31)/63]+=2*grade[full]+grade[early];
        wins+=full==6;second+=full>=2;seventh+=full>=1;
    }
};
struct Info{
    History history{};
    array<Batch,346> orig{};
    explicit Info(bool fit){
        ifstream f("../install-a-345/history.dat"),a("../install-a-345/frozen.dat");
        for(int r=1;r<=(fit?282:345);r++){
            int j;f>>j>>history[r];assert(f&&j==r);
            if(r==1)continue;
            a>>j;assert(j==r);
            for(int& x:orig[r])a>>x;
            assert(a);
        }
    }
};
