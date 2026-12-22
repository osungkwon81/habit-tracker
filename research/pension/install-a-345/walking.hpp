#pragma once
#include <algorithm>
#include <array>
#include <cassert>
#include <cmath>
#include <cstdint>
#include <ctime>
#include <fstream>
#include <iostream>
#include <numeric>
#include <random>
#include <string>
#include <vector>
using namespace std;
constexpr int N=346,win[]={8,12,16,24,32,52,90,156},G=16,K=G*8*2;
constexpr int pow10[]={1,10,100,1000,10000,100000,1000000};
constexpr uint64_t root=20261218345001ULL;
uint64_t mix(uint64_t z){
    z+=0x9e3779b97f4a7c15ULL;z=(z^(z>>30))*0xbf58476d1ce4e5b9ULL;
    z=(z^(z>>27))*0x94d049bb133111ebULL;return z^(z>>31);
}
int digit(int x,int p){return x/pow10[p]%10;}
int dist(int x,int y){int d=abs(x-y);return min(d,10-d);}
int pos(int x){return (x%10+10)%10;}
using Batch=array<int,4>;
using History=array<int,N>;
struct Counts {
    int f[12]{};
    void record(const Batch& t,int y){
        int m=0,ends=0;
        for(int k=0;k<4;k++){
            assert(t[k]>=0&&t[k]<1000000);
            ends|=1<<(t[k]%10);
            int level=0;
            while(level<6&&(t[k]-y)%pow10[level+1]==0)level++;
            m=max(m,level);
            if(k==1||k==3)for(int j=0;j<m;j++)++f[(k==1?0:6)+j];
        }
        assert(__builtin_popcount(ends)==4);
    }
    void write(ostream& f0)const{for(int x:f)f0<<','<<x;}
};
History load(){
    ifstream h("history.dat");History y{};
    for(int i=1;i<N;i++){int r;h>>r>>y[i];assert(h&&i==r);}
    return y;
}
struct Rank {
    unsigned char order[10];
    int keep(int mask,int n)const{
        int out=0;
        for(int i=0;i<10;i++){
            int bit=1<<order[i];
            if(mask&bit){out|=bit;if(!--n)return out;}
        }
        throw runtime_error("too few digits");
    }
    int first(int mask)const{
        for(unsigned char d:order)if(mask&(1<<d))return d;
        throw runtime_error("empty mask");
    }
};
struct Frame {
    Rank ranks[K];
    void make(const History& prev,int r,int p,int z){
        // Only the prefix up to r-1 has been copied to prev. z is a possible adjacent digit.
        auto d=[&](int i){assert(i>0&&i<r);return digit(prev[i],p);};
        for(int wi=0;wi<8;wi++){
            int n=min(r-1,win[wi]),lo=r-n,last=d(r-1);
            double raw[G][10]={};
            int gaps[10]={},penult[10]={};
            for(int j=r-1;j>=lo;j--){
                int x=d(j),age=r-1-j,v=p?digit(prev[j],p-1):last;
                double rec=exp(-3.*age/n);
                if(!gaps[x])gaps[x]=age+1;else if(!penult[x])penult[x]=age+1;
                raw[0][x]++;raw[1][x]+=rec;
                raw[2][x]+=age<n/2?n-n/2:-n/2;
                raw[3][pos(x+z-v)]+=rec;
                raw[4][x]+=(1.+rec)/(1+dist(v,z));
                raw[5][x]+=(z==v?3.:.05);
                raw[6][pos(x+2)]++;raw[6][pos(x-2)]++;
                raw[7][x]+=(r-j)%(wi+2)==0?1.:.1;
                raw[8][pos(x+v-z)]+=rec;
                if(j>lo){
                    raw[9][pos(last+x-d(j-1))]+=rec;
                    raw[10][x]+=1./(1+dist(last,d(j-1)));
                }
                if(j>=lo+4){
                    int cost=1;
                    for(int l=1;l<=4;l++)cost+=(5-l)*dist(d(j-l),d(r-l));
                    raw[11][x]+=1./(cost*cost);
                }
                int lag=1+wi;
                if(j>=lo+lag){
                    raw[12][pos(x+d(r-lag)-d(j-lag))]+=1./(1+dist(z,v));
                    raw[13][x]+=d(r-lag)==d(j-lag)?1.:0.;
                }
            }
            for(int a=0;a<10;a++){
                int gap=gaps[a]?gaps[a]:n+1;
                raw[14][a]=gap;raw[15][a]=-abs(gap-(penult[a]?penult[a]-gap:10));
            }
            for(int g=0;g<G;g++){
                int id=(g*8+wi)*2;
                auto &up=ranks[id],&down=ranks[id+1];
                uint64_t tie=mix(root+1009*r+37*z+100000*p+1234567*id);
                int key[10];
                for(int a=0;a<10;a++){up.order[a]=a;key[a]=mix(tie+a)&0xffffff;}
                sort(up.order,up.order+10,[&](int a,int b){
                    return raw[g][a]!=raw[g][b]?raw[g][a]>raw[g][b]:key[a]!=key[b]?key[a]>key[b]:a<b;
                });
                reverse_copy(up.order,up.order+10,down.order);
            }
        }
    }
};
struct Draw{
    Frame rank[6][10];
    int last;
    void prepare(const History& seen,int r){
        last=seen[r-1]%10;
        rank[0][0].make(seen,r,0,last);
        for(int p=1;p<6;p++)for(int z=0;z<10;z++)rank[p][z].make(seen,r,p,z);
    }
};
struct Rule{
    int a,b,c,d,width;
    Rule(uint64_t hash=0){
        a=hash&255;b=hash>>8&255;c=hash>>16&255;d=hash>>24&255;
        width=2+(hash>>32)%6;
    }
    int value(const Draw& day,int p,int z)const{
        auto q=day.rank[p][z].ranks;
        if(p==0)return q[b].keep(q[a].keep(1023^(1<<day.last),width<5?7:width),4);
        if(p<=3)return q[b].first(q[a].keep(1023,width));
        return q[d].first(q[c].keep(q[b].keep(q[a].keep(1023,6),4),2));
    }
};
struct Pick{
    Batch issued{};array<int,6> selected{};
};
struct Score{
    int selected=0,global=0;
    int rank()const{return 1024*selected+global;}
};
struct Online{
    int count,span;
    vector<Rule> bank;
    vector<Score> totals;
    vector<unsigned char> past;
    explicit Online(uint64_t seed,int size,int use):count(size),span(use),bank(size*6),totals(size*6),past(size*6*(use?use:1)){
        for(int i=0;i<size*6;i++)bank[i]=Rule(mix(seed+10007*(i/size)+i%size));
    }
    Pick predict(const Draw& day)const{
        Pick out;
        for(int p=0;p<6;p++){
            int base=p*count,id=base;
            for(int j=1;j<count;j++)if(totals[base+j].rank()>totals[id].rank())id=base+j;
            out.selected[p]=id-base;
            if(!p){
                int mask=bank[id].value(day,0,0);
                for(int k=0;k<4;k++){out.issued[k]=__builtin_ctz(mask);mask&=mask-1;}
            }else for(int& x:out.issued)x+=pow10[p]*bank[id].value(day,p,digit(x,p-1));
        }
        return out;
    }
    void reveal(const Draw& day,int r,const Pick& pred,int truth){
        int top=0;
        for(int x:pred.issued)while(top<6&&(x-truth)%pow10[top+1]==0)top++;
        for(int p=0;p<6;p++){
            int z=p?digit(truth,p-1):0,y=digit(truth,p);
            for(int i=p*count;i<(p+1)*count;i++){
                int v=bank[i].value(day,p,z);
                bool hit=p?v==y:(v&(1<<y))!=0;
                int conditional=hit&&top>=p;
                auto &s=totals[i];
                if(span){
                    auto &old=past[((r-2)%span)*(6*count)+i];
                    s.selected-=old/2;s.global-=old%2;old=2*conditional+hit;
                }
                s.selected+=conditional;s.global+=hit;
            }
        }
    }
};
