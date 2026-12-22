#pragma once
#include "pairs.hpp"

struct OutcomeHT{ Hand hand;int path; };
struct Fusion{
    const PairHT& d;
    const Pack& a;
    int k;
    const Spec& s;
    Rng r;
    Pack g;
    int from[2][3]{},pos[3]{},pairW[7]{},w[7]{},freq[45]{},orig[45]{},open=0;
    U parent[2][3]{};
    Fusion(const PairHT& z,int tier,const Spec& rule):d(z),a(z.a.row.a),k(tier),s(rule),r{z.a.row.seed^0x146ec2dd714df8bbULL},g(a){
        for(int i=0;i<30;i++){
            for(U v=a[i];v;v&=v-1)++orig[low(v)];
            for(int m=0;m<2;m++){
                U y=m?d.t.g[i]:d.h.g[i];if(y==a[i])continue;
                from[m][i/10]=i;parent[m][i/10]=y;
            }
        }
        copy_n(orig,45,freq);
        for(int i=0;i<=6;i++){
            pairW[i]=penalty(i,s[1])+(i>=4?1200000:0)+(i==5?1000000:0);
            w[i]=penalty(i,s[2])+s[5]*C[i][2]+(i>=4?1400000:0);
        }
    }
    void setg(int j,U u){
        for(U m=g[j];m;m&=m-1)--freq[low(m)];
        for(U m=u;m;m&=m-1)++freq[low(m)];
        g[j]=u;
    }
    void positions(){
        int val[30]{},costs[30][30]{};
        for(int i=0;i<30;i++){
            for(int j=0;j<i;j++){
                int v=pairW[bits(a[i]&a[j])];costs[i][j]=costs[j][i]=v;
                val[i]+=v;val[j]+=v;
            }
            for(U x=a[i];x;x&=x-1)val[i]+=s[3]*(orig[low(x)]-4);
            val[i]+=s[6]*(from[0][i/10]==i)+s[7]*(from[1][i/10]==i)+r.roll(47);
            if(s[0]==2)val[i]+=s[8]*(i%10);
            if(s[0]==3)for(int h=0;h<2;h++)val[i]+=w[bits(a[i]&parent[h][i/10])]/3;
            if(s[0]==5)val[i]+=r.roll(12000);
        }
        int best=INT_MIN;
        auto consider=[&](int x,int y,int z){
            int score=val[x]+val[y]+val[z]-costs[x][y]-costs[y][z]-costs[z][x];
            if(score<=best)return;
            best=score;pos[0]=x;pos[1]=y;pos[2]=z;
        };
        if(s[0]==0){
            for(int j=0;j<8;j++)consider(from[j&1][0],from[(j>>1)&1][1],from[j>>2][2]);
        }else{
            for(int x=0;x<10;x++)for(int y=10;y<20;y++)for(int z=20;z<30;z++)consider(x,y,z);
        }
        for(int i:pos)setg(i,0);
    }
    int price(U m,int j)const{
        int value=0;
        for(U x:g)if(x)value+=w[bits(x&m)];
        for(U y=m;y;y&=y-1)value+=s[4]*(2*freq[low(y)]-7);
        value-=s[8]*bits(m&(parent[0][j]|parent[1][j]));
        return value;
    }
    bool unused(U m)const{
        return find(a.begin(),a.end(),m)==a.end()&&find(g.begin(),g.end(),m)==g.end();
    }
    U fillGreedy(U base,int j){
        for(int t=bits(base);t<6;t++){
            int best=INT_MAX;U chosen=0;
            for(U b=FULL^base;b;b&=b-1){
                U q=b&-b;
                int v=s[4]*(2*freq[low(b)]-7)-s[8]*bool(q&(parent[0][j]|parent[1][j]));
                for(U x:g)if(x&q){int c=bits(x&base);v+=w[c+1]-w[c];}
                if(t==5&&!unused(base|q))continue;
                v+=r.roll(s[11]+1);
                if(v<best)best=v,chosen=q;
            }
            if(!chosen)return 0;
            base|=chosen;
        }
        return base;
    }
    U refine(U start,int j){
        U winner=start,v=start;
        int best=price(v,j),current=best;
        if(s[0]==2||s[0]==5){
            for(U x=start;x;x&=x-1)for(U y=FULL^start;y;y&=y-1){
                U m=start^(x&-x)^(y&-y);
                int val=price(m,j);
                if(val<best&&unused(m))winner=m,best=val;
            }
            v=winner;current=best;
        }
        for(int b=0;b<s[9];b++){
            U off=sampleOne(v,r),on=sampleOne(FULL^v,r);
            if(b%2==1){
                U p=sampleOne(v,r);if(freq[low(p)]>freq[low(off)])off=p;
                p=sampleOne(FULL^v,r);if(freq[low(p)]<freq[low(on)])on=p;
            }
            U m=v^off^on;int val=price(m,j);
            if(val>current+s[11]||!unused(m))continue;
            if(val<=current||!r.roll(8))current=val,v=m;
            if(val<best)best=val,winner=m;
        }
        return winner;
    }
    bool anchor(){
        if(k==0)return true;
        int best=INT_MAX,x=-1,y=-1;
        for(int j=0;j<3;j++)for(int l=0;l<3;l++){
            if(l==j)continue;
            U p=parent[1][j],q=parent[0][l];
            if(!unused(p)||(k==2&&!unused(q))||(p==q&&k==2))continue;
            int v=price(p,j)-s[8]*(from[1][j]==pos[j])+r.roll(s[11]+1);
            if(k==2)v+=price(q,l)+w[bits(p&q)]-s[8]*(from[0][l]==pos[l]);
            if(v<best)best=v,x=j,y=l;
        }
        if(x<0)return false;
        setg(pos[x],parent[1][x]);
        if(k==2)setg(pos[y],parent[0][y]);
        return true;
    }
    bool populate(){
        array<int,3> order{0,1,2};r.shuffle(order);
        for(int j:order)if(!g[pos[j]])open|=1<<j;
        for(int stage=0;stage<s[10];stage++){
            for(int j:order)if(open&(1<<j)){
                int slot=pos[j];U old=g[slot];setg(slot,0);
                U m=old;int best=m?price(m,j):INT_MAX;
                auto take=[&](U v){
                    if(!v||!unused(v))return;
                    int value=price(v,j);if(value<best)m=v,best=value;
                };
                take(parent[0][j]);take(parent[1][j]);
                if(s[0]==3){
                    U x=parent[0][j],y=parent[1][j];
                    take(fillGreedy(x&y,j));
                    for(int p=0;p<3;p++){
                        U u=pull(x,2,r);
                        take(fillGreedy(u|pull(y&~u,2,r),j));
                    }
                }else if(s[0]==4){
                    for(int b=0;b<3;b++)for(int h=0;h<2;h++)take(parent[h][b]);
                    take(fillGreedy(0,j));
                }else if(s[0]!=0){
                    take(fillGreedy(0,j));
                    for(int h=0;h<2;h++)take(fillGreedy(pull(parent[h][j],1+r.roll(3),r),j));
                }
                if(!m)return false;
                setg(slot,refine(m,j));
            }
            reverse(order.begin(),order.end());
            if(s[0]==4||s[0]==5){
                for(int j=0;j<3;j++)for(int l=0;l<j;l++)if((open&(1<<j))&&(open&(1<<l))){
                    U a1=g[pos[j]],a2=g[pos[l]],b1=a1,b2=a2;
                    setg(pos[j],0);setg(pos[l],0);int best=price(a1,j)+price(a2,l);
                    for(U x=a1&~a2;x;x&=x-1)for(U y=a2&~a1;y;y&=y-1){
                        U change=(x&-x)|(y&-y),x1=a1^change,x2=a2^change;
                        int val=price(x1,j)+price(x2,l);
                        if(val<best&&unused(x1)&&unused(x2))best=val,b1=x1,b2=x2;
                    }
                    setg(pos[j],b1);setg(pos[l],b2);
                }
            }
        }
        return true;
    }
    OutcomeHT run(){
        const Hand& h=parentHT(d,k);
        if(k==3)return {h,0};
        positions();
        if(!anchor()||!populate()||!verifyHD(a,g,27))return {h,0};
        Totals t{};
        t[2]=upperArea(g,5);
        if(t[2]<h.area[2])return {h,0};
        t[1]=upperArea(g,4);if(t[1]<d.a.a[1])return {h,0};
        t[0]=area30(g);
        if(t[0]<d.a.a[0])return {h,0};
        if(k!=2&&!beatsHT(t,h.area))return {h,0};
        return {{g,t},1};
    }
};
