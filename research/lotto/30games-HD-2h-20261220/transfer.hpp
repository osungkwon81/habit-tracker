#pragma once
#include "base.hpp"
int limitHD(int k){return k==271?3:30-k;}
bool verifyHD(const Pack& a,const Pack& g,int k){
    if(!validPack(g)||shared(a,g)!=30-limitHD(k))return false;
    int gr=0;
    for(int i=0;i<30;i++)if(a[i]!=g[i]){
        int b=1<<(i/10);
        if(b&gr||(k==271&&i%10<5)||find(a.begin(),a.end(),g[i])!=a.end())return false;
        gr|=b;
    }
    return true;
}
int highPenalty[]={0,0,1,10,36,94,10000};
struct Transfer{
    const RowHD& x;int code;const Spec& s;const SignalsD& recent;
    const Pack &old,&d;
    Pack g;
    int width,speed=0,scale=0,grp[6]{},hint[45]{},freq[45]{},adjust[45]{},weight[7]{};
    Rng rng;
    Transfer(const BatchHD& state,int k,const Spec& spec,bool flat):x(state.b),code(k),s(spec),recent(state.trend[s[1]]),old(x.orig.row.a),d(x.d.g),g(old),width(windowsD[s[1]]),rng{x.orig.row.seed^0xEC19760AD5036217ULL}{
        int f[45]{};
        for(auto y:d)for(;y;y&=y-1)f[low(y)]++;
        for(auto y:old)for(;y;y&=y-1)freq[low(y)]++;
        if(!flat){
            int q[]={recent.delta,2*recent.momentum,2*recent.upper,recent.delta+recent.momentum,2*recent.delta+3*recent.upper+recent.momentum,recent.absolute-int(9.43*width)};
            speed=clamp(6*q[s[2]]/width,-10,10);
            int sig=accumulate(recent.byGroup,recent.byGroup+6,0);
            int total=accumulate(recent.byNumber,recent.byNumber+45,0);
            for(int j=0;j<6;j++)grp[j]=clamp((6*recent.byGroup[j]-sig)*3/width,-14,14);
            for(int i=0;i<45;i++)hint[i]=clamp((45*recent.byNumber[i]-total)/width,-36,36);
        }
        scale=clamp(10+speed*s[3]/5,0,24);
        for(int i=0;i<45;i++)adjust[i]=2*s[7]*(4-f[i])-s[4]*hint[i]*scale/140;
        for(int n=0;n<=6;n++)weight[n]=cost[n]-400+highPenalty[n]*s[5];
    }
    void put(int i,U m){
        for(U y=g[i];y;y&=y-1)freq[low(y)]--;
        for(U y=m;y;y&=y-1)freq[low(y)]++;
        g[i]=m;
    }
    int rate(U m,int pos)const{
        if(find(old.begin(),old.end(),m)!=old.end())return INT_MAX/3;
        int score=-bits(m&old[pos])*s[11];
        for(U y:g)score+=weight[bits(m&y)];
        for(U y=m;y;y&=y-1){
            int i=low(y);score+=adjust[i]+s[7]*(2*freq[i]-7);
        }
        return score;
    }
    int loss(int i)const{
        int score=0;
        for(int j=0;j<30;j++)if(i!=j)score+=weight[bits(g[j]&g[i])];
        for(U z=g[i];z;z&=z-1){
            int v=low(z);score+=s[7]*(2*freq[v]-9)+adjust[v];
        }
        int align=0;for(int j=0;j<30;j++)align=max(align,bits(g[i]&d[j]));
        score+=s[9]*int(x.h27.g[i]!=old[i]);
        score+=s[8]*(i%10);
        score-=s[4]*scale*align/5;
        return score;
    }
    vector<int> remove(int attempt){
        vector<int> open;int used=0;
        for(int t=0;t<limitHD(code);t++){
            int chosen=-1,best=INT_MIN;
            for(int i=0;i<30;i++)if(!(used&(1<<(i/10)))&&(code!=271||i%10>=5)){
                int v=loss(i)+int(rng.roll(167+attempt*5800));
                if(v>best)best=v,chosen=i;
            }
            assert(chosen>=0);used|=1<<(chosen/10);open.push_back(chosen);put(chosen,0);
        }
        if(s[0]==3||attempt%2)reverse(open.begin(),open.end());
        return open;
    }
    U improve(U m,int i,int count){
        for(int a=0;a<count;a++){
            U chosen=0;int best=INT_MAX;
            for(U y=FULL^m;y;y&=y-1){
                U q=y&-y;int h=low(y);
                int value=adjust[h]+s[7]*(2*freq[h]-7)-s[11]*int((old[i]&q)!=0);
                for(U z:g)if(z&q){int n=bits(z&m);value+=weight[n+1]-weight[n];}
                if((old[i]&m)==m&&(old[i]&q)&&bits(m)==5)value+=1000000;
                if(value<best)chosen=q,best=value;
            }
            m|=chosen;
        }
        return m;
    }
    U choose(int idx,int attempt){
        array<pair<int,int>,30> candidates;
        for(int j=0;j<30;j++){
            int s0=rate(d[j],idx);
            int factor=s[4]*scale*grp[j/5]/36;
            candidates[j]={s0-factor+int(rng.roll(1+attempt*2400)),j};
        }
        sort(candidates.begin(),candidates.end());
        int count=(s[0]==0?clamp(3+scale/8,3,5):s[0]==1?3:s[0]==2?2:clamp(2+scale/10,2,4));
        if(attempt>1)count=2;
        int best=INT_MAX;U top=0;
        for(int z=0;z<min(30,s[6]+attempt);z++){
            int j=candidates[z].second;
            U start=d[j],m=start;
            if(s[0]==1||s[0]==3){
                U base=pull(start,count,rng);U src=x.h27.g[idx];
                U more=src&~base;
                int t=s[0]==1?0:min(6-count,2);
                if(t)base|=pull(more,t,rng);
                m=improve(base,idx,6-bits(base));
            }
            if(s[0]==2){
                U pref=0;
                int v=INT_MAX;
                for(U a=start;a;a&=a-1)for(U b=a&(a-1);b;b&=b-1){
                    U pair=(a&-a)|(b&-b);
                    int t=freq[low(a)]+freq[low(b)];
                    for(U y:g)if((pair&y)==pair)t+=10;
                    if(t<v)v=t,pref=pair;
                }
                m=improve(pref,idx,4);
            }
            int cur=rate(m,idx);U chosen=m;int minval=cur;
            for(int t=0;t<s[10];t++){
                U drop=bits(m&start)==count?m&~start:m;
                if(!drop)break;
                U v=m^sampleOne(drop,rng);U add=sampleOne(FULL^m,rng);
                if(t%2==0)for(int j=0;j<2;j++){
                    U q=sampleOne(FULL^m,rng);if(freq[low(q)]<freq[low(add)])add=q;
                }
                v|=add;
                int val=rate(v,idx);
                if(val<minval)chosen=v,minval=val;
                if(val<=cur||(s[0]==3&&val<cur+4500&&!rng.roll(6)))m=v,cur=val;
            }
            int val=minval-s[4]*scale*grp[j/5]/36;
            if(val<best&&minval<INT_MAX/4)best=val,top=chosen;
        }
        return top;
    }
    Pack propose(int attempt){
        g=old;fill(freq,freq+45,0);for(U m:g)for(;m;m&=m-1)freq[low(m)]++;
        auto positions=remove(attempt);
        for(int i:positions){
            U m=choose(i,attempt);
            if(!m)return old;
            put(i,m);
        }
        return g;
    }
};
struct Finished{Hand h;int fallback,speed;};
Finished buildHD(const BatchHD& z,int code,const Spec& s,bool flat){
    Transfer op(z,code,s,flat);auto& x=z.b;auto& old=x.orig.row.a;
    auto valid=[&](const Pack& g,Totals& a){
        if(!verifyHD(old,g,code))return false;
        for(int i:{2,1}){
            a[i]=upperArea(g,i+3);if(a[i]<x.orig.a[i])return false;
        }
        a[0]=area30(g);return a[0]>=x.orig.a[0];
    };
    for(int trial=0;trial<3;trial++){
        Pack h=op.propose(trial);Totals a{};
        if(valid(h,a))return {{h,a},trial,op.speed};
    }
    if(code==27||code==29){
        auto ref=code==27?x.h27:x.h29;
        assert(verifyHD(old,ref.g,code)&&safe(ref.area,x.orig.a));
        return {ref,3,op.speed};
    }
    if(code==28)for(int i=0;i<3;i++){
        Pack g=x.h27.g;copy_n(old.begin()+10*i,10,g.begin()+10*i);Totals a{};
        if(valid(g,a))return {{g,a},3,op.speed};
    }
    Spec robust{0,1,2,1300,0,2,360,1400,6,1000,4,0};
    for(int i=0;i<120;i++){
        robust[1]=op.rng.roll(6);robust[8]=op.rng.roll(9);
        auto g=Builder(x.orig.row,code==28?27:271,robust).finish();
        if(code==28)copy_n(old.begin()+10*(i%3),10,g.begin()+10*(i%3));
        Totals a{};
        if(valid(g,a))return {{g,a},4,op.speed};
    }
    throw runtime_error("No safe portfolio for this preservation level.");
}
