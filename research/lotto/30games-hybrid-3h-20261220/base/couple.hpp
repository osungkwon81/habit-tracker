#pragma once
#include "groups.hpp"
long long mismatch(int n,int style){
    if(n==6)return 100000000;
    if(n==0)return 0;
    switch(style){
      case 0:return cost[n]-400;
      case 1:return 2000*n*n;
      case 2:return 1000*n+6000*n*(n-1);
      case 3:return 1000*n+10000*C[n][3]+100*C[n][2];
      case 4:return 100*n+5000*(n>=2)+9000*(n>=3);
      case 5:return 20*n+3000*C[n][2]+20000*C[n][3];
      default:return 3000*n+30*(n>1);
    }
}
U exchange(U g,U v){
    return bits(g&v)==1?g^v:g;
}
int retained(const Pack& a,const Pack& b){
    int keep=0;for(U x:b)keep+=find(a.begin(),a.end(),x)!=a.end();return keep;
}
// Group relabelling preserves every within-group overlap. Other proposals change individual tickets.
Pack coordinate(const Pack& original,int block,const Spec& s,U seed){
    Pack g=original;
    if(s[0]<0)return g;
    Rng rng{seed^0x91714c70982f140dULL};
    int groups=30/block;int freq[45]{};
    for(U u:g)for(;u;u&=u-1)freq[low(u)]++;
    const int modes[]={16,36,72,120,180,300,450,600,880,1200,1800,2600};
    int trials=modes[s[1]],style=s[2],kind=s[0];
    auto penalty=[&](int i,int j,int n)->long long {
        int a=i/block,b=j/block;
        return mismatch(n,style)*(a==b?s[5]:4);
    };
    Pack best=g;long long running=0,minval=0;
    for(int step=0;step<trials;step++){
        int group=rng.roll(groups);
        if(s[6]&&group==0)group=1+rng.roll(groups-1);
        int lo=group*block,hi=lo+block;
        int idx=lo+rng.roll(block),alt=lo+rng.roll(block);
        if(idx==alt)alt=lo+(alt+1-lo)%block;
        int op=kind<3?kind:kind==3?rng.roll(3):kind==4?int(rng.roll(5)==0):kind==5?1+int(rng.roll(3)!=0):kind==6?int(step>trials/2):int(step<=trials/3?1:0);
        U u=sampleOne(g[idx],rng),v=sampleOne(FULL^g[idx],rng);
        if(op==2){
            u=sampleOne(g[idx]&~g[alt],rng);v=sampleOne(g[alt]&~g[idx],rng);
        }else if(rng.roll(100)<s[3]){
            for(int k=0;k<3;k++){
               auto q=sampleOne(g[idx],rng);if(freq[low(q)]>freq[low(u)])u=q;
               q=sampleOne(FULL^g[idx],rng);if(freq[low(q)]<freq[low(v)])v=q;
            }
        }
        int x=low(u),y=low(v);U flip=u|v;
        int changed[10],num=0,du=0;unsigned int mask=0;
        for(int i=lo;i<hi;i++)if((op==0||i==idx||(op==2&&i==alt))&&bits(flip&g[i])==1){
            changed[num++]=i;mask|=1u<<i;du+=g[i]&u?-1:1;
        }
        assert(num>0&&num<=10);
        long long score=0;
        bool okay=true;
        for(int k=0;k<num&&okay;k++){
           int i=changed[k];auto m=g[i]^flip;
           for(int j=0;j<30;j++)if(!(mask&(1u<<j))&&bits(g[j]&flip)==1){
               int count=bits(g[j]&m);if(count==6){okay=false;break;}
               score+=penalty(i,j,count)-penalty(i,j,bits(g[i]&g[j]));
           }
           score+=s[4]*((m!=original[i])-(g[i]!=original[i]));
        }
        if(!okay)continue;
        score+=2LL*s[7]*du*(du+freq[x]-freq[y]);
        bool accept=score<0||(score==0 && rng.roll(100)<s[8]);
        if(score>0&&s[9]>0)accept=rng.roll(1000000)<1.e6*exp(-score/(s[9]*(1.-double(step)/trials)));
        if(accept){
            for(int j=0;j<num;j++)g[changed[j]]^=flip;
            freq[x]+=du;freq[y]-=du;running+=score;
            if(running<minval)best=g,minval=running;
        }
    }
    assert(validPack(best));
    return best;
}
