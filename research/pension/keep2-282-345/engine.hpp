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
constexpr int N=315*4,P=16,W=6,V=6,M=P*W*V;
constexpr int scale[]={1,10,100,1000,10000,100000,1000000},span[]={8,16,32,63,126,282};
constexpr int pts[]={0,0,0,1,3,6,10};
constexpr uint64_t seed=20261218000282ULL;
int history[283],tail[346][4];
uint64_t mix64(uint64_t z){
    z+=0x9e3779b97f4a7c15ULL;z=(z^(z>>30))*0xbf58476d1ce4e5b9ULL;
    z=(z^(z>>27))*0x94d049bb133111ebULL;return z^(z>>31);
}
int mod(int x,int n){return (x%n+n)%n;}
int gap(int x,int y,int n){return min(abs(x-y),n-abs(x-y));}
int match(int x,int y){int d=abs(x-y);return d%1000?2:d%10000?3:d%100000?4:d?5:6;}
struct Ticket{
    int r,k,u,t,cut,h,idx;
    Ticket(int r,int k):r(r),k(k),u(tail[r][k]%10),t(tail[r][k]/10),cut(30+63*((r-31)/63)),h(r-cut),idx(4*(r-31)+k){}
    int end()const{return 10*t+u;}
    int group(int j)const{
        switch(j){
            case 0:return 0;case 1:return k/2;case 2:return k;
            case 3:return t%2;case 4:return u%2;case 5:return t/5;
            case 6:return (t+u)%4;case 7:return (h-1)/21;case 8:return gap(t,u,10)<=2;
            default:return 2*(k/2)+int(t==u);
        }
    }
};
constexpr int groups[]={1,2,4,2,2,2,4,3,2,4};
struct Method{
    int id=0,f=0,layout=0,type=0;
    int rules[16]{};
    void write(ostream& out)const{
        out<<id<<' '<<f<<' '<<layout<<' '<<type;
        for(int i=0;i<groups[layout]*4;i++)out<<' '<<rules[i];
        out<<'\n';
    }
    bool read(istream& in){
        if(!(in>>id>>f>>layout>>type))return false;
        for(int i=0;i<groups[layout]*4;i++)in>>rules[i];
        assert(in);return true;
    }
};
unsigned char predictions[N][6][M];
vector<Ticket> eligible;
void load(bool ready){
    ifstream a("history.dat"),b("endings.dat");
    for(int i=1;i<=282;i++){int r;a>>r>>history[i];assert(a&&r==i);}
    for(int i=31;i<=345;i++){
        int r,mask=0;b>>r;
        for(int k=0;k<4;k++){
            int& x=tail[i][k];b>>x;assert(x>=0&&x<100);mask|=1<<(x%10);
            if(i<=282&&history[i]%100==x)eligible.emplace_back(i,k);
        }
        assert(b&&i==r&&__builtin_popcount(mask)==4);
    }
    assert(eligible.size()==23);
    if(ready){
        ifstream src("features.dat",ios::binary);
        src.read((char*)predictions,sizeof predictions);
        assert(src&&src.peek()==EOF);
    }
}
int combine(const Ticket& t,const Method& v){
    auto& q=predictions[t.idx];
    const int* p=v.rules+4*t.group(v.layout);
    int low=v.type%2?q[4][p[0]]:q[0][p[0]]+10*q[1][p[1]];
    int high=v.type>=2?q[5][p[2]]:q[2][p[2]]+10*q[3][p[3]];
    return t.end()+100*low+10000*high;
}
