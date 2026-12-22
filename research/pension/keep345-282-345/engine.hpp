#pragma once
#include <algorithm>
#include <array>
#include <cassert>
#include <chrono>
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
constexpr int D[]={1,10,100,1000,10000,100000,1000000},period[]={8,16,32,63,126,282};
constexpr int points[]={0,0,0,1,3,6,10};
constexpr int groups[]={1,2,4,2,2,2,4,3,2,4};
constexpr int F=20,W=6,V=6,M=F*W*V,NUM=4*315;
constexpr uint64_t seed=202612183450282ULL;
uint64_t mix(uint64_t x){
    x+=0x9e3779b97f4a7c15ULL;x=(x^(x>>30))*0xbf58476d1ce4e5b9ULL;
    x=(x^(x>>27))*0x94d049bb133111ebULL;return x^(x>>31);
}
int ring(int a,int b,int n=10){int d=abs(a-b);return min(d,n-d);}
int mod(int a,int b=10){return (a%b+b)%b;}
int digit(int v,int j){return v/D[j]%10;}
int sumdigits(int v){int s=0;while(v){s+=v%10;v/=10;}return s;}
int match(int x,int y){int z=abs(x-y);return z%10?0:z%100?1:z%1000?2:z%10000?3:z%100000?4:z?5:6;}
double unit(uint64_t& z){z=mix(z);return ((z>>11)+1.)/9007199254740994.;}
struct Ticket{
    int r,k,s,cut,h,i,mid;
    Ticket(int row,int slot,int suffix,int n,int id):r(row),k(slot),s(suffix),cut(30+63*((r-31)/63)),h(r-cut),i(id),mid(digit(s,n-1)){}
    int group(int mode)const{
        switch(mode){
            case 0:return 0;case 1:return k/2;case 2:return k;
            case 3:return s%2;case 4:return mid%2;case 5:return mid/5;
            case 6:return sumdigits(s)%4;case 7:return (h-1)/21;
            case 8:return ring(mid,s%10)<=2;case 9:return 2*(k/2)+s%2;
        }
        throw runtime_error("Bad group");
    }
};
struct Rule{
    int id=0,family=0,layout=0;
    int choice[12]={};
    void write(ostream& f)const{
        f<<id<<' '<<family<<' '<<layout;
        for(int i=0;i<3*groups[layout];i++)f<<' '<<choice[i];
        f<<'\n';
    }
    bool read(istream& f){
        if(!(f>>id>>family>>layout))return false;
        for(int i=0;i<3*groups[layout];i++)f>>choice[i];
        assert(f);return true;
    }
};
using Bank=array<array<unsigned char,M>,3>;
struct Arm{
    int length=0,missing=0,base=0;
    vector<Ticket> slots;
    vector<int> eligible;
    vector<Bank> choices;
    int history[283]{};
    string file(string label)const{return label+to_string(length);}
    void init(int n,bool cache){
        assert(n>=3&&n<=5);
        length=n;missing=6-n;base=D[n];
        ifstream f("past.dat"),z(file("tail")+".dat");
        for(int i=1;i<=282;i++){int r;f>>r>>history[i];assert(i==r&&f);}
        for(int r=31;r<=345;r++){
            int row,mask=0;z>>row;assert(row==r);
            for(int k=0;k<4;k++){
                int suffix;z>>suffix;assert(z&&suffix>=0&&suffix<base);
                mask|=1<<(suffix%10);
                if(r<=282&&history[r]%base==suffix)eligible.push_back(slots.size());
                slots.emplace_back(r,k,suffix,n,slots.size());
            }
            assert(__builtin_popcount(mask)==4);
        }
        assert(eligible.size()==(n==3?8:5));
        // Extra historical examples pair each already-known training suffix with its prefix.
        for(int r=31;r<=282;r++)slots.emplace_back(r,0,history[r]%base,n,slots.size());
        choices.resize(slots.size());
        if(cache){
            ifstream in(file("bank")+".bin",ios::binary);
            in.read((char*)choices.data(),choices.size()*sizeof(Bank));assert(in&&in.peek()==EOF);
        }
    }
    int assemble(const Ticket& t,const Rule& x)const{
        int val=t.s;const auto& block=choices[t.i];const int* v=x.choice+3*t.group(x.layout);
        for(int p=0;p<missing;p++)val+=block[p][v[p]]*D[length+p];
        return val;
    }
};
