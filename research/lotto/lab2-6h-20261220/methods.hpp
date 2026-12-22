#pragma once
#include "inputs.hpp"
using Twenty=array<U,20>;
struct Scene {
    Frame x;
    Twenty base{};
    int freq[45]{};
    vector<U> ordered;
    explicit Scene(const Frame& f,bool need=true):x(f){
        copy_n(x.first.begin(),10,base.begin());copy_n(x.third.begin(),10,base.begin()+10);
        for(U m:base)for(U y=m;y;y&=y-1)freq[low(y)]++;
        if(need)ordered=orbit(x);
    }
};
struct Response{Ten games;int backup;};
struct SearchLab {
    const Scene& z;
    const Spec& s;
    Rng rng;
    int branch,alone,load[45]{},ext[7]{},within[7]{};
    SearchLab(const Scene& data,const Spec& spec):z(data),s(spec),rng{z.x.seed^0x5c3324d6e9b0185bULL},branch(s[0]),alone(s[1]){
        for(int j=0;j<=6;j++){
            int v=penaltyValue(j,s[2]);
            ext[j]=v+(j>=3?s[4]:0);
            within[j]=v*alone/100+(j>=2?1000000:0);
        }
    }
    int penaltyValue(int v,int mode)const{
        if(v>=5)return 250000;
        if(mode==0)return cost[v]-400;
        if(mode==1)return v*3500+C[v][2]*9000;
        if(mode==2)return v*1900+C[v][2]*14000+C[v][3]*28000;
        if(mode==3)return v*700+C[v][2]*21500;
        if(mode==4)return v*4000+(v>=2?5500:0)+(v>=3?18000:0);
        return v*3200+C[v][2]*4500;
    }
    int external(U m)const{
        int score=0;
        for(U v:z.base)score+=ext[bits(m&v)];
        for(U y=m;y;y&=y-1)score+=s[3]*z.freq[low(y)];
        return score;
    }
    bool allowed(const Ten& a,U m,int skip=-1)const{
        if(matchesOther(z.x,m))return false;
        for(int j=0;j<10;j++)if(j!=skip&&a[j]&&bits(a[j]&m)>1)return false;
        return true;
    }
    int ownCost(const Ten& a,U m,int skip)const{
        int score=0;
        for(int j=0;j<10;j++)if(j!=skip&&a[j])score+=within[bits(a[j]&m)];
        return score;
    }
    Response improve(){
        const auto& pool=z.ordered;Ten a{};
        int n=s[5],size=s[6],stride=s[7],jitter=s[10];
        if(branch==0)n=0;
        if(branch==1)n=max(n,3);
        if(branch==4)n=0;
        if(branch==6)n=min(n,3);
        for(int i=0;i<n;i++){
            int idx=i;
            if(branch==2||branch==7)idx=9-i;
            if(branch==8)idx=(3*i+4)%10;
            a[i]=z.x.second[idx];
        }
        vector<pair<int,U>> options;options.reserve(size);
        int start=(branch==3||branch==10)?rng.roll(12000):0;
        for(int j=0;j<size;j++){
            int id=j;
            switch(branch){
                case 1:id=(j*stride)%12000;break;
                case 2:id=(12000-1-j*stride%12000);break;
                case 3:id=(start+j*stride)%12000;break;
                case 4:id=(12000*j+rng.roll(12000))/size;break;
                case 5:id=(j%10)*1200+j/10;break;
                case 6:id=(j%2)?11999-j/2:j/2;break;
                case 7:id=j%3?j*3%12000:(j*stride+5000)%12000;break;
                case 8:id=(j*stride+17)%12000;break;
                case 9:id=(j*12000/size+((j%3)*137))%12000;break;
                case 10:id=(start+j*17)%12000;break;
                case 11:id=rng.roll(12000);break;
            }
            U m=pool[id];if(matchesOther(z.x,m))continue;
            int v=external(m)+s[8]*id/100+rng.roll(jitter+1);
            if(branch==6||branch==8){
                int align=0;for(U y:z.x.second)align=max(align,bits(y&m));
                v-=align*s[11];
            }
            if(branch==4||branch==9){
                for(U y=m;y;y&=y-1)v+=s[11]*max(0,z.freq[low(y)]-2);
            }
            options.emplace_back(v,m);
        }
        auto fill=[&](int i){
            int best=INT_MAX;U chosen=0;
            for(auto [v,m]:options){
                if(v>=best)continue;
                int val=v;
                for(int j=0;j<10;j++)if(i!=j&&a[j]){
                    int h=bits(m&a[j]);
                    if(h>1){val=INT_MAX;break;}
                    val+=within[h];
                }
                if(val<best)best=val,chosen=m;
            }
            if(!chosen&&a[i])return true;
            if(!chosen)for(U m:pool)if(allowed(a,m,i)){chosen=m;break;}
            if(!chosen)return false;
            a[i]=chosen;return true;
        };
        for(int j=n;j<10;j++)if(!fill(j))return {z.x.second,1};
        for(int sweep=0;sweep<s[9];sweep++)for(int j=9;j>=n;j--)if(!fill(j))return {z.x.second,1};
        return {a,0};
    }
    Ten graph(){
        if(branch==0)return direct(0);
        if(branch==1)return direct(2);
        if(branch==2)return direct(3);
        if(branch==3)return direct(5);
        if(branch==4)return direct(1);
        vector<Edge> edges;
        if(branch==5){
            for(int j=0;j<5;j++)for(int l=0;l<5;l++)if((l+j)%5<3)edges.emplace_back(j,l+5);
        }else if(branch==6){
            for(int j=0;j<10;j++)edges.emplace_back(j,(j+1)%10);
            for(int i:{0,2,4,6,8})edges.emplace_back(i,(i+3)%10);
        }else if(branch==7){
            for(int i=0;i<5;i++)for(int j=0;j<i;j++)edges.emplace_back(i,j);
            for(int j=0;j<5;j++)edges.emplace_back(j,j+5);
        }else{
            vector<Edge> all;
            for(int i=0;i<10;i++)for(int j=0;j<i;j++)all.emplace_back(i,j);
            rng.shuffle(all);int capacity[10]{};
            int cap=(branch==8?4:branch==9?5:6);
            for(auto [i,j]:all)if(capacity[i]<cap&&capacity[j]<cap){
                edges.emplace_back(i,j);++capacity[i];++capacity[j];if(edges.size()==15)break;
            }
        }
        if(edges.size()!=15)return direct(2);
        return design(edges);
    }
    Response fresh(){
        auto g=graph();int count[45]{};
        for(U v:g)for(;v;v&=v-1)++count[low(v)];
        auto base=rng.perm(),v=rng.perm();
        stable_sort(base.begin(),base.end(),[&](U a,U b){return count[low(a)]>count[low(b)];});
        int order[45];
        for(int i=0;i<45;i++){
            int risk=0;
            for(U a:z.base)if(a&(1ULL<<i))for(U m=a;m;m&=m-1)risk+=z.freq[low(m)];
            order[i]=s[6]*z.freq[i]+s[7]*risk+rng.roll(1+s[8]);
        }
        stable_sort(v.begin(),v.end(),[&](U x,U y){return order[low(x)]<order[low(y)];});
        array<U,45> p{};for(int i=0;i<45;i++)p[low(base[i])]=v[i];
        Ten a=permuteAll(g,p);
        int value=0;
        auto price=[&](U m){return external(m)+(matchesOther(z.x,m)?10000000:0);};
        int w[10];for(int j=0;j<10;j++)value+=w[j]=price(a[j]);
        Ten champion=a;int best=value;
        for(int j=0;j<s[9];j++){
            int b=rng.roll(45),c=rng.roll(44);if(c>=b)++c;
            if((s[5]==1||branch==7)&&j%3==0){
                b=low(v[rng.roll(15)]);c=low(v[15+rng.roll(30)]);
            }
            U change=(1ULL<<b)|(1ULL<<c);int next=value,delta[10]{};
            for(int i=0;i<10;i++)if(bits(a[i]&change)==1){
                delta[i]=price(a[i]^change)-w[i];next+=delta[i];
            }
            if(next>value&&(next-value>s[10]*(s[9]-j)/s[9]||rng.roll(11)))continue;
            for(int i=0;i<10;i++)if(bits(a[i]&change)==1){a[i]^=change;w[i]+=delta[i];}
            value=next;
            if(value<best){champion=a;best=value;}
        }
        a=champion;
        if(branch>=10){
            for(int pass=0;pass<s[11];pass++){
                int i=rng.roll(10);U m=a[i];
                int bestVal=price(m)+ownCost(a,m,i);
                U chosen=m;
                for(U y=FULL^m;y;y&=y-1){
                    U t=m^sampleOne(m,rng)^(y&-y);
                    if(!allowed(a,t,i))continue;
                    int val=price(t)+ownCost(a,t,i);
                    if(val<bestVal)bestVal=val,chosen=t;
                }
                a[i]=chosen;
            }
        }
        for(U m:a)if(matchesOther(z.x,m))return {z.x.second,1};
        return {a,0};
    }
};
Response choose2(const Scene& z,int k,const Spec& s){
    if(k<0)return {z.x.second,0};
    SearchLab opt(z,s);
    return k<2?opt.improve():opt.fresh();
}
