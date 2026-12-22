#pragma once
#include <algorithm>
#include <array>
#include <cassert>
#include <cmath>
#include <chrono>
#include <cstdint>
#include <ctime>
#include <fstream>
#include <iostream>
#include <numeric>
#include <random>
#include <string>
#include <vector>
using namespace std;
constexpr int B=63,START=31,END=345,TRAIN=282,N=315,T=N*4;
constexpr int F=18,W=6,V=6,R=F*W*V;
constexpr int periods[]={8,16,32,63,126,282};
constexpr int powers[]={1,10,100,1000,10000,100000,1000000};
constexpr int points[]={0,0,1,3,6,10,20};
constexpr uint64_t seed=2026121828234501ULL;
int hist[TRAIN+1],ones[END+1][4];
int mod(int x,int n){return (x%n+n)%n;}
int ring(int x,int y,int n){int q=abs(x-y);return min(q,n-q);}
int pos(int r,int k){return (r-START)*4+k;}
int grd(int x,int y){
    int a=abs(x-y);
    if(!a)return 6;
    int p=0;while(a%10==0){p++;a/=10;}return p;
}
uint64_t hash64(uint64_t x){
    x+=0x9e3779b97f4a7c15ULL;
    x=(x^(x>>30))*0xbf58476d1ce4e5b9ULL;
    x=(x^(x>>27))*0x94d049bb133111ebULL;
    return x^(x>>31);
}
uint64_t randomKey(int r,int k,int p,int id){
    return hash64(seed+uint64_t(r)*133333337ULL+uint64_t(k)*197+uint64_t(p)*226937ULL+uint64_t(id)*1000033ULL);
}
void loadInputs(){
    ifstream in("past.dat"),units("units.dat");
    for(int i=1;i<=TRAIN;i++){int r;in>>r>>hist[i];assert(in&&r==i&&hist[i]>=0&&hist[i]<1000000);}
    for(int i=2;i<=END;i++){
        int r,mask=0;units>>r;
        for(int& x:ones[i]){units>>x;assert(x>=0&&x<=9);mask|=1<<x;}
        assert(units&&r==i&&__builtin_popcount(mask)==4);
    }
    int extra;assert(!(in>>extra)&&!(units>>extra));
}
struct Ticket{
    int r,k,u,cut,h,i;
    Ticket(int r,int k):r(r),k(k),u(ones[r][k]),cut(30+((r-START)/B)*B),h(r-cut),i(pos(r,k)){
        assert(r>=START&&r<=END&&cut<=282&&h>0&&h<=63);
    }
    int group(int g)const{
        switch(g){
            case 0:return 0;
            case 1:return k/2;
            case 2:return k;
            case 3:return u%2;
            case 4:return u/5;
            case 5:return (h-1)/21;
            case 6:return 2*(u%2)+k/2;
            case 7:return u%4;
            default:throw runtime_error("Group");
        }
    }
};
constexpr int sizes[]={1,2,4,2,2,3,4,4};
using Values=array<uint8_t,R>;
Values bank[T][6];
void readBank(){
    ifstream f("signals.bin",ios::binary);
    f.read((char*)bank,sizeof bank);assert(f&&f.peek()==EOF);
}
struct Recipe{
    int id=0,family=0,layout=0,kind=0;
    array<int,20> a{};
    int gen(const Ticket& t) const {
        int j=t.group(layout)*5;
        int value=t.u;
        auto& v=bank[t.i];
        if(kind==0)value+=10*v[0][a[j]];
        else value+=10*v[1][a[j]]+100*v[2][a[j+1]];
        for(int p=3;p<=5;p++)value+=powers[p]*v[p][a[j+p-1]];
        return value;
    }
    void write(ostream& out)const{
        out<<id<<' '<<family<<' '<<layout<<' '<<kind;
        for(int j=0;j<5*sizes[layout];j++)out<<' '<<a[j];
        out<<'\n';
    }
    bool read(istream& f){
        if(!(f>>id>>family>>layout>>kind))return false;
        assert(layout>=0&&layout<8);
        for(int j=0;j<5*sizes[layout];j++)f>>a[j];
        assert(f);return true;
    }
};
