#pragma once
#include "core.hpp"
int limit(int code){return code==29?1:(30-(code==271||code==272?27:code))/3;}
int changes(int code){return code==29?1:3*limit(code);}
int penalty(int m,int mode){
   if(m==6)return 10000000;
   switch(mode){
      case 0:return cost[m]-400;
      case 1:return 3300*m+10500*C[m][2];
      case 2:return 2200*m+5000*C[m][2]+22000*C[m][3];
      case 3:return 800*m+18000*C[m][2];
      case 4:return 4500*m+5000*(m>=2)+18000*(m>=3);
      default:return 3500*m+500*C[m][2];
   }
}
int shared(const Pack& a,const Pack& b){
   int n=0;for(int i=0;i<30;i++)n+=a[i]==b[i];return n;
}
void verify(const Pack& a,const Pack& b,int code){
    assert(validPack(b));int edited=0;
    for(int k=0;k<3;k++){
        int n=0;
        for(int i=k*10;i<k*10+10;i++){
            if(a[i]==b[i])continue;
            if(code==271)assert(i%10>=5);
            if(code==272)assert(bits(a[i]&b[i])==5);
            assert(find(a.begin(),a.end(),b[i])==a.end());n++;
        }
        assert(n<=limit(code));edited+=n;
    }
    assert(edited<=changes(code));
}
struct Builder{
    const Input& src;
    int code;const Spec& s;Rng r;
    Pack a;
    int freq[45]{},w[7]{},charge[7]{};
    array<U,45> mapped{};
    vector<int> positions;
    Builder(const Input& in,int c,const Spec& spec):src(in),code(c),s(spec),r{in.seed^0x5395c1db4f7b2039ULL},a(in.a){
        for(auto g:a)for(;g;g&=g-1)freq[low(g)]++;
        for(int i=0;i<=6;i++)w[i]=penalty(i,s[2]),charge[i]=penalty(i,s[1]);
    }
    void assign(int i,U u){
        for(U x=a[i];x;x&=x-1)--freq[low(x)];
        for(U x=u;x;x&=x-1)++freq[low(x)];
        a[i]=u;
    }
    int contribution(int i){
        int v=0;U m=a[i];
        for(int j=0;j<30;j++)if(i!=j&&a[j])v+=charge[bits(m&a[j])];
        for(;m;m&=m-1)v+=(freq[low(m)]-4)*s[9];
        return v;
    }
    void choose(){
        array<int,3> n{};int count=changes(code);
        int shift=s[8]%3;positions.reserve(count);
        for(int step=0;step<count;step++){
            int id=-1,best=INT_MIN;
            int group=(step+shift)%3;
            if(s[8]>=3&&s[8]<6)group=(shift+step/limit(code))%3;
            for(int i=0;i<30;i++){
                if(!a[i]||n[i/10]>=limit(code)||(code==271&&i%10<5))continue;
                if(code!=29&&s[8]<6&&i/10!=group)continue;
                int score=contribution(i)+s[11]*(i%10)+int(r.roll(251));
                if(score>best){best=score;id=i;}
            }
            assert(id>=0);positions.push_back(id);n[id/10]++;assign(id,0);
        }
        if(s[8]==7)reverse(positions.begin(),positions.end());
        if(s[8]==8)r.shuffle(positions);
        if(s[0]==1||s[0]==3){
            // Relabel E so that numbers least used by the frozen part occupy the most frequent open slots.
            int mult[45]{};for(int i:positions)for(U x=shape[i];x;x&=x-1)mult[low(x)]++;
            auto left=r.perm(),right=r.perm();
            stable_sort(left.begin(),left.end(),[&](U x,U y){return mult[low(x)]>mult[low(y)];});
            stable_sort(right.begin(),right.end(),[&](U x,U y){return freq[low(x)]<freq[low(y)];});
            for(int k=0;k<45;k++)mapped[low(left[k])]=right[k];
        }
    }
    int score(U m,int pos){
        if(m!=src.a[pos]&&find(src.a.begin(),src.a.end(),m)!=src.a.end())return INT_MAX/4;
        int v=s[4]*(6-bits(m&src.a[pos]));
        for(U g:a)if(g)v+=w[bits(g&m)];
        for(U x=m;x;x&=x-1)v+=s[3]*(2*freq[low(x)]-7);
        return v;
    }
    U greedy(int pos,int pass){
        U u=0;
        if(s[0]==4||s[0]==5){
            int keep=s[0]==4?min(5,1+s[10]):pass%4;
            u=pull(src.a[pos],keep,r);
        }
        for(int k=bits(u);k<6;k++){
            int best=INT_MAX;U pick=0;
            U left=FULL^u;int budget=pass==0?45:4+3*(s[10]+1);
            if(bits(left)>budget)left=pull(left,budget,r);
            for(;left;left&=left-1){
                U bit=left&-left;
                int v=(3300+2*s[3])*freq[low(bit)]-s[4]*int((bit&src.a[pos])!=0);
                for(U g:a)if(g&bit){
                    int l=bits(g&u);v+=w[l+1]-w[l]-3300;
                }
                v+=int(r.roll(150+pass*150));
                if(v<best)best=v,pick=bit;
            }
            assert(pick);u|=pick;
        }
        return u;
    }
    U one(int i,U original){
        int best=score(original,i);U chosen=original;
        if(s[0]==1||s[0]==3){
            U e=relabel(shape[i],mapped);
            for(U x=original;x;x&=x-1)for(U y=e&~original;y;y&=y-1){
                U m=original^(x&-x)^(y&-y);int v=score(m,i);
                if(v<best)chosen=m,best=v;
            }
        }
        for(U x=original;x;x&=x-1)for(U y=FULL^original;y;y&=y-1){
            U m=original^(x&-x)^(y&-y);int v=score(m,i);
            if(v<best)chosen=m,best=v;
        }
        return chosen;
    }
    void refill(){
        for(int i:positions){
            U current=src.a[i];int best=score(current,i);
            if(code==272||s[0]==2)current=one(i,current);
            else{
                auto consider=[&](U m){
                    int v=score(m,i);if(v<best)current=m,best=v;
                };
                if(s[0]==1||s[0]==3){
                    consider(relabel(shape[i],mapped));
                    for(int t=0;t<30;t++)consider(relabel(shape[t],mapped));
                    for(int k=0;k<s[5];k++){
                        U m=relabel(shape[r.roll(30)],mapped);
                        m^=sampleOne(m,r)|sampleOne(FULL^m,r);consider(m);
                    }
                }
                if(s[0]!=1)for(int t=0;t<s[5];t++)consider(greedy(i,t));
            }
            assign(i,current);
        }
    }
    int value(){
        int v=0;
        for(int i=0;i<30;i++){
            for(int j=0;j<i;j++)v+=w[bits(a[i]&a[j])];
            v+=s[4]*(6-bits(a[i]&src.a[i]));
        }
        for(int f:freq)v+=s[3]*(f-4)*(f-4);
        return v;
    }
    Pack finish(){
        choose();refill();
        if(code==272){
            if(s[6]>0)for(auto it=positions.rbegin();it!=positions.rend();it++){assign(*it,0);assign(*it,one(*it,src.a[*it]));}
            return a;
        }
        int n=positions.size(),rounds=n*s[6];
        Pack winner=a;int best=value(),curr=best;
        for(int t=0;t<rounds;t++){
            int i=positions[r.roll(n)],j=positions[r.roll(n)];
            U x=a[i],y=a[j],p=x,q=y;
            bool dual=i!=j&&r.roll(10)<(s[0]==3?7:2);
            if(dual){
                U flip=sampleOne(x&~y,r)|sampleOne(y&~x,r);
                p^=flip;q^=flip;if(p==y)continue;
            }else{
                U drop=sampleOne(x,r),add=sampleOne(FULL^x,r);
                if(r.roll(2))for(int k=0;k<3;k++){
                    U b=sampleOne(x,r);if(freq[low(b)]>freq[low(drop)])drop=b;
                    b=sampleOne(FULL^x,r);if(freq[low(b)]<freq[low(add)])add=b;
                }
                p^=drop|add;
            }
            if(find(src.a.begin(),src.a.end(),p)!=src.a.end()||find(a.begin(),a.end(),p)!=a.end())continue;
            if(dual&&(find(src.a.begin(),src.a.end(),q)!=src.a.end()||find(a.begin(),a.end(),q)!=a.end()))continue;
            assign(i,0);if(dual)assign(j,0);
            int change=score(p,i)-score(x,i);
            if(dual){
                change+=score(q,j)-score(y,j);
                // Relocating the two exchanged numbers leaves their joint overlap and total frequency fixed.
            }
            bool accept=change<0||(change==0&&r.roll(2));
            if(change>0&&s[7])accept=r.roll(1000000)<1e6*exp(-double(change)/(s[7]*(1.-double(t)/rounds)));
            assign(i,accept?p:x);if(dual)assign(j,accept?q:y);
            if(accept){
                curr+=change;
                if(curr<best)best=curr,winner=a;
            }
        }
        assert(curr==value());
        return winner;
    }
};
struct Output{ Pack g;Totals areas;bool reverted; };
Output combine(const Record& rec,int code,const Spec& s){
    Builder b(rec.row,code,s);auto v=b.finish();
    verify(rec.row.a,v,code);
    auto z=cover(v);
    if(!safe(z,rec.a))return {rec.row.a,rec.a,true};
    return {v,z,false};
}
