#pragma once
#include "../pair-18296151-345/common.hpp"
#include <map>
#include <chrono>
#include <sstream>
#include <cstdio>
#include <queue>
using Clock=chrono::steady_clock;
using Setting=array<int,20>;
constexpr uint64_t trialSeed=20261219150052ULL;
constexpr int lanes=12,fn=96;
int goalTrack=0,stage=0;
string tag(int t){return string(1,"RBH"[t]);}
struct History5 {
    History h{};
    DataRow frame[346]{};
    void load(bool late){
        ifstream raw(late?"eval.in":"prior.in"),old(late?"eval-overlay.in":"overlay.in");
        int end=late?345:282;
        for(int r=1;r<=end;r++){
            int j;raw>>j>>h[r];assert(raw&&j==r);
            if(r<2)continue;
            DataRow &d=frame[r];d.r=r;
            for(auto &x:d.a)raw>>x;
            for(auto &x:d.p)raw>>x;
            old>>j;assert(j==r);for(auto &x:d.prior)old>>x;
            assert(raw&&old);
        }
    }
};
inline int normalize(double x){return int(round(max(-100.,min(100.,x))));}
static constexpr int widths[]={8,16,24,32,52,63,90,126,180,219,252,345};
using Matrix=array<array<double,100>,8>;
struct Features{
    alignas(16) int8_t bank[fn][100]{};
    void load(const History& h,int r);
    void storeMatrix(Matrix& f,int w){
        for(int j=0;j<8;j++){
            auto& a=f[j];
            double avg=accumulate(a.begin(),a.end(),0.)/100,peak=0.;
            for(auto z:a)peak=max(peak,abs(z-avg));
            if(peak>1e-9)for(int z=0;z<100;z++)bank[8*w+j][z]=normalize((a[z]-avg)*100/peak);
        }
    }
};
struct Candidate{
    int v[12]{},miss=0,lost=0,edit=0;
    int changes=0;
    void note(int y,const Batch& b,const Batch& original,const Batch& seed){
        int first=max(suffix(y,b[0]),suffix(y,b[1]));
        int full=max(first,max(suffix(y,b[2]),suffix(y,b[3])));
        int ref=max(max(suffix(y,original[0]),suffix(y,original[1])),max(suffix(y,original[2]),suffix(y,original[3])));
        for(int j=0;j<first;j++)v[j]++;
        for(int j=0;j<full;j++)v[6+j]++;
        miss+=(ref==6&&full!=6);lost+=(ref>=2&&full<2);
        for(int j=0;j<4;j++)edit+=b[j]!=seed[j];
        changes+=b!=seed;
    }
    void print(ostream& f)const{
        for(int x:v)f<<x<<' ';
        f<<miss<<' '<<lost<<' '<<edit<<' '<<changes<<' ';
    }
};
Batch bareStart(const History& h,int r,int lane){
    uint64_t key=mix64(trialSeed+stage*100000019ULL+lane*1009+r*317);
    int w=widths[(lane%6)+1],n=min(w,r-1);
    array<pair<int,int>,10> order;
    Batch out{};
    int f[6][10]{};
    for(int j=0;j<n;j++){
        int val=h[r-1-j];int weight=1+(j<n/3);
        for(int k=0;k<6;k++,val/=10)f[k][val%10]+=weight;
    }
    for(int u=0;u<10;u++)order[u]={((lane%3)-1)*10*f[0][u]+choice(key+u,4+n),u};
    sort(order.begin(),order.end());
    for(int k=0;k<4;k++)out[k]=order[k].second;
    sort(out.begin(),out.end());
    for(int k=0;k<4;k++)for(int j=1;j<6;j++){
        int score=-100000,pick=0;
        for(int u=0;u<10;u++){
            int s=(lane<6?1:-1)*5*f[j][u]+choice(key+3000*j+100*k+u,8+n);
            if(s>score){score=s;pick=u;}
        }
        out[k]+=pick*p10[j];
    }
    return out;
}
struct Strategy{
    Batch b{};
    unsigned short freeze=0;
    struct Alt{Batch batch;int8_t slot,code;};
    vector<Alt> alt;
    void build(const DataRow& d,const History& h,const Batch& input,bool allowEnds){
        b=input;
        assert(d.legal(h,b));
        for(int i=0;i<4;i++){
            if(goalTrack==2&&(i<2||find(d.a.begin(),d.a.end(),b[i])!=d.a.end()))freeze|=1<<i;
            if(goalTrack==1&&find(d.a.begin(),d.a.end(),b[i])!=d.a.end()&&(stage==1||stage==3||stage==6||stage==9))freeze|=1<<i;
            if(freeze>>i&1)continue;
            for(int c=0;c<100;c++){
                if(c==b[i]%100)continue;
                if(c%10!=b[i]%10&&(!allowEnds||(i&&c%10<=b[i-1]%10)||(i<3&&c%10>=b[i+1]%10)))continue;
                auto out=b;out[i]=b[i]/100*100+c;
                if(!d.legal(h,out)){
                    int x=out[i];
                    for(int step=1;step<=100;step++){
                        out[i]=((x/10000+37*step)%100)*10000+x%10000;
                        if(d.legal(h,out))break;
                    }
                    if(!d.legal(h,out))continue;
                }
                alt.push_back({out,int8_t(i),int8_t(c)});
            }
        }
    }
    Batch issue(const Features& features,const Setting& p)const{
        if(alt.empty()||p[10]==200)return b;
        int total[100]{};
        for(int k=0;k<4;k++){
            int weight=p[4+k];auto a=features.bank[p[k]];
            for(int y=0;y<100;y++)total[y]+=weight*a[y];
        }
        int best=0;const Alt* next=nullptr;
        for(const auto& option:alt){
            int j=option.slot,old=b[j]%100,n=option.code;
#ifdef CONSENSUS
            if(features.bank[7][n]<1)continue;
#endif
            if((p[8]<4&&p[8]!=j)||(p[8]==4&&j>1)||(p[8]==5&&j<2))continue;
            int value=total[n]-total[old]-40*(p[10]+p[11]*(j<2)+p[12]*(n%10!=old%10)+p[13]*(j%2));
            value-=p[14]*10*distance10(n/10,old/10);
            if(p[15]){
                int votes=0;
                for(int k=0;k<4;k++)votes+=p[4+k]*(features.bank[p[k]][n]-features.bank[p[k]][old])>0;
                if(votes<p[15])continue;
            }
            if(value>best){best=value;next=&option;}
        }
        return next?next->batch:b;
    }
};
Batch anchored(const History&,const DataRow&,int,const Features&);
#ifdef INDEPENDENT_ENDINGS
#include "ruleRaw.hpp"
#endif
struct Row{
    Features feat;
    Strategy menu[lanes];
    void build(const History& prior,const DataRow& d){
        feat.load(prior,d.r);
        int size=goalTrack==2?1:lanes;
        for(int k=0;k<size;k++){
            Batch b;
#ifdef INDEPENDENT_ENDINGS
            if(goalTrack==0)b=d.repair(prior,seedRaw(prior,d.r,k,feat),3);
#else
            if(goalTrack==0)b=d.repair(prior,bareStart(prior,d.r,k),3);
#endif
            else if(goalTrack==1)b=anchored(prior,d,k,feat);
            else b=d.prior;
            bool moveEnds=stage==4||stage==6||stage==7||stage==9||stage==10;
            menu[k].build(d,prior,b,moveEnds);
        }
    }
};
