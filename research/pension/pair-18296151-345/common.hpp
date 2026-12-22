#pragma once
#include "../adaptive-six-345/base.hpp"
#include <chrono>
#include <cstdio>
#include <stdexcept>
#include <sstream>
#include <set>
#include <queue>
using Params=array<int,24>;
using Stats=array<int,12>;
constexpr uint64_t rootSeed=20261219113847ULL;
int phaseId;bool trained;int stopRound;
string track;
int dif(int x,int y){
    int n=0;for(int k=0;k<6;k++,x/=10,y/=10)n+=x%10!=y%10;return n;
}
struct DataRow{
    int r=0;
    Batch a{},p{},prior{};
    int rank(int x)const{
        for(int i=0;i<4;i++)if(p[i]%10==x%10)return i;
        return 4;
    }
    bool legal(const History& h,const Batch& v)const{
        for(int k=0;k<4;k++){
            if(v[k]<0||v[k]>=1000000)return false;
            if(k&&(!(v[k-1]%10<v[k]%10)||dif(v[k-1],v[k])<3))return false;
            for(int j=1;j<r;j++)if(v[k]==h[j])return false;
        }
        return true;
    }
    Batch repair(const History& h,Batch v,int mode)const{
        array<int,4> order={0,1,2,3};
        auto weight=[&](int slot){
            int pos=rank(v[slot]),left=slot<2;
            switch(mode){
                case 0:return (pos<2?1-pos:pos);
                case 1:return pos;
                case 2:return 5*(1-left)+(1-slot%2);
                case 3:return slot;
                case 4:return (pos<2?1-pos:pos)+3*(1-left);
                case 5:return (pos<2?pos:pos==2?3:2)+3*(1-left);
                case 6:return pos==1?0:pos==2?1:pos==0?2:pos;
                default:return (pos<2?1-pos:pos)+2*(v[slot]%10<2);
            }
        };
        sort(order.begin(),order.end(),[&](int a,int b){return make_pair(weight(a),a)<make_pair(weight(b),b);});
        bool ready[4]{};
        for(int k:order){
            const int raw=v[k],lead=raw/10000;
            for(int i=0;i<100;i++){
                int x=raw%10000+((lead+i*37)%100)*10000;
                if((k&&ready[k-1]&&dif(x,v[k-1])<3)||(k<3&&ready[k+1]&&dif(x,v[k+1])<3))continue;
                if(find(h.begin()+1,h.begin()+r,x)!=h.begin()+r)continue;
                v[k]=x;ready[k]=true;break;
            }
            if(!ready[k])throw runtime_error("prefix exhausted");
        }
        assert(legal(h,v));return v;
    }
};
Stats baseline={112,28,12,9,9,9,192,37,13,10,10,10};
Stats recent={19,7,4,4,4,4,41,12,5,5,5,5};
Stats before={93,21,8,5,5,5,151,25,8,5,5,5};
void add(Stats &v,int y,const Batch& b){
    int early=max(suffix(y,b[0]),suffix(y,b[1])),all=max(early,max(suffix(y,b[2]),suffix(y,b[3])));
    for(int j=0;j<early;j++)v[j]++;
    for(int j=0;j<all;j++)v[j+6]++;
}
struct Score{
    int id=0; Params par{};
    Stats s{},late{};
    Mark m;
    array<int,7> value{};
    void gradeIt(){
        int loss=0,reserve=0;
        auto penalty=[&](const Stats& v,const Stats& ref){
            const int w[]={1,3,6,8,10,24,1,1,3,5,8,20};
            for(int j=0;j<12;j++){
                int z=w[j]*max(0,ref[j]+(j==7)-v[j]);
                if(j<6||j==7)loss+=z;else reserve+=z;
            }
        };
        if(trained)penalty(s,before);
        else{penalty(s,baseline);penalty(late,recent);}
        value={-loss,-reserve,s[7]+2*late[7],s[7],s[1]+s[2]+s[8]+2*(late[1]+late[2]+late[8]),s[0]+s[6]+late[0]+late[6],-id};
    }
    bool operator<(const Score& q)const{return value>q.value;}
    void print(ostream& f)const{
        f<<id;for(auto x:value)f<<' '<<x;for(auto x:s)f<<' '<<x;
        for(auto x:late)f<<' '<<x;for(auto x:par)f<<' '<<x;
        f<<' '<<m.left<<' '<<m.right<<'\n';
    }
};
struct Data{
    History y{};
    DataRow rows[346]{};
    void load(int end,string parent=""){
        ifstream in("rounds"+to_string(end)+".in");
        ifstream old;if(!parent.empty())old.open("issued-"+parent+".dat");
        for(int r=1;r<=end;r++){
            int j;in>>j>>y[r];assert(in&&j==r);
            if(r==1)continue;
            auto &d=rows[r];d.r=r;
            for(auto& x:d.a)in>>x;
            for(auto& x:d.p)in>>x;
            assert(in);
            if(!parent.empty()){
                old>>j;assert(j==r);for(int& x:d.prior)old>>x;assert(old);
            }
        }
    }
};
