#pragma once
#include <algorithm>
#include <array>
#include <bitset>
#include <cassert>
#include <chrono>
#include <cmath>
#include <cstdint>
#include <filesystem>
#include <fstream>
#include <iostream>
#include <numeric>
#include <sstream>
#include <string>
#include <unordered_set>
#include <vector>
using namespace std;
using U=uint64_t;
using Pool=vector<U>;
using Ten=array<U,10>;
constexpr int L=12000,ALL=8145060,SINGLE=194130;
constexpr U FULL=(1ULL<<45)-1;
inline int bits(U m){return __builtin_popcountll(m);}
inline int low(U m){return __builtin_ctzll(m);}
struct Rng{
    U s;
    U next(){U z=(s+=0x9E3779B97F4A7C15ULL);z=(z^(z>>30))*0xBF58476D1CE4E5B9ULL;z=(z^(z>>27))*0x94D049BB133111EBULL;return z^(z>>31);}
    int roll(U n){U x;do{x=next();}while(x<(-n)%n);return int(x%n);}
    U draw(){U m=0;while(bits(m)<6)m|=1ULL<<roll(45);return m;}
    template<class V> void shuffle(V& v){for(int i=(int)v.size()-1;i>0;i--){int j=roll(i+1);swap(v[i],v[j]);}}
    array<U,45> perm(){array<U,45> p;for(int j=0;j<45;j++)p[j]=U(1)<<j;shuffle(p);return p;}
};
inline U relabel(U x,const array<U,45>& p){U v=0;for(;x;x&=x-1)v|=p[low(x)];return v;}
int C[46][7],cost[7];
inline int rank6(U x){
    int id=0;for(int i=1;i<=6;i++){id+=C[low(x)][i];x&=x-1;}return id;
}
void tables(){
    for(int i=0;i<=45;i++){C[i][0]=1;if(i)for(int j=1;j<=6;j++)C[i][j]=C[i-1][j]+C[i-1][j-1];}
    for(int z=0;z<=6;z++)
        for(int h=0;h<=z;h++)for(int a=0;a<=6-z;a++)for(int b=0;b<=6-z;b++){
            int d=6-a-b-h;
            if(d>=0&&a+h>=3&&b+h>=3)cost[z]+=C[z][h]*C[6-z][a]*C[6-z][b]*C[33+z][d];
        }
    assert(C[45][6]==ALL&&cost[0]==400&&cost[1]==3700&&cost[6]==SINGLE);
}
struct Index{
    vector<uint32_t> mark=vector<uint32_t>(ALL);
    uint32_t epoch=1;
    void reset(){++epoch;}
    bool present(U x) const{return mark[rank6(x)]==epoch;}
    bool add(U x){uint32_t& q=mark[rank6(x)];if(q==epoch)return false;q=epoch;return true;}
};
struct Row {int r,p;U seed;array<U,20> anchor;Ten old;};
vector<Row> fixed(int p){
    vector<Row> v;ifstream in("fixed/"+to_string(p)+".tsv");string s;
    while(getline(in,s)){
        istringstream f(s);Row r{};
        f>>r.r>>r.p>>r.seed;
        for(U& m:r.anchor)f>>m;
        for(U& m:r.old)f>>m;
        assert(f&&r.r==int(v.size())+(p>=2101?1105:955)&&r.p==p);
        assert(r.seed==((0x4449524543543235ULL+U(p)*0x1D2BA63ULL)^(U(r.r)*1000003ULL)));
        v.push_back(r);
    }
    assert(v.size()==150);return v;
}
template<class T> void emit(ostream& f,const T& z){f.write((const char*)&z,sizeof(z));}
int linearArea(const Ten& g){
    int e=0,t=0,f=0;
    for(int i=0;i<10;i++)for(int j=0;j<i;j++){
        U a=g[i]&g[j];assert(bits(a)<=1);
        if(!a)continue;
        ++e;
        for(int k=0;k<j;k++){
            U b=g[i]&g[k],c=g[j]&g[k];
            if(!b||!c||b==c)continue;
            ++t;
            for(int l=0;l<k;l++)
                if(bits(a|b|c|(g[l]&g[i])|(g[l]&g[j])|(g[l]&g[k]))==6)++f;
        }
    }
    return 10*SINGLE-45*400-3300*e+64*t-f;
}
