#include "groups.hpp"
// The optimizer does not load history, seeds for scoring, or observed outcomes.
struct MapStats{int mx=0,edges=0,excess=0,var=0;};
MapStats describe(const Pack& g){
    int freq[45]{};MapStats s;
    for(int i=0;i<30;i++){
        for(U a=g[i];a;a&=a-1)freq[low(a)]++;
        for(int j=0;j<i;j++){
            int n=bits(g[i]&g[j]);s.mx=max(n,s.mx);s.edges+=n>0;s.excess+=C[n][2];
        }
    }
    for(int a:freq)s.var+=(a-4)*(a-4);
    return s;
}
// Inclusion and exclusion end at four tickets for a linear system of sixes.
// A winning triple needs three different pair intersections and four choices of a private ball per ticket.
// Four winning tickets require six distinct shared balls, making a fifth hit impossible.
int linearCount(const Pack& g){
    U neighbors[30]{},members[45]{};
    int e=0,tri=0,quad=0;
    for(int a=0;a<30;a++){
        U linked=0;
        for(U v=g[a];v;v&=v-1){
            int k=low(v);assert(!(linked&members[k]));linked|=members[k];members[k]|=1ULL<<a;
        }
        e+=bits(linked);neighbors[a]=linked;
    }
    for(int a=0;a<30;a++){
        for(U y=neighbors[a];y;y&=y-1){
            int b=low(y);
            U ab=members[low(g[a]&g[b])];
            U cs=neighbors[a]&neighbors[b]&~ab;tri+=bits(cs);
            for(U z=cs;z;z&=z-1){
                int c=low(z);
                U ds=cs&neighbors[c];
                ds&=~(members[low(g[a]&g[c])]|members[low(g[b]&g[c])]);
                quad+=bits(ds);
            }
        }
    }
    return 30*SINGLE-435*400-3300*e+64*tri-quad;
}
using Pair=pair<int,int>;
using Edges=array<Pair,15>;
vector<array<int,4>> shapes;
void patterns(){
    for(int a=1;a<13;a++)for(int b=a+1;b<14;b++)for(int c=b+1;c<15;c++){
        array<int,4> q{0,a,b,c};int seen=0;
        for(int i:q)for(int j:q)if(i!=j)seen|=1<<((15+i-j)%15);
        if(bits(seen)==12)shapes.push_back(q);
    }
    assert(!shapes.empty());
}
Edges layer(Pack& g,int offset,Rng& r){
    auto q=shapes[r.roll(shapes.size())];Edges left{};int k=0;
    for(int j=0;j<15;j++)for(int a:q)g[offset+(j+a)%15]|=1ULL<<(offset+j);
    for(int i=0;i<15;i++)for(int j=0;j<i;j++)if(!(g[offset+i]&g[offset+j]))left.at(k++)={offset+i,offset+j};
    assert(k==15);
    return left;
}
Pack paired(Rng& r){
    Pack base{};auto a=layer(base,0,r),b=layer(base,15,r);
    for(;;){
        r.shuffle(a);r.shuffle(b);Pack g=base;
        int i=0;
        for(;i<15;i++){
            int idx=-1,n=0;auto [x,y]=a[i];
            for(int j=i;j<15;j++){
                auto [s,t]=b[j];
                if((g[x]|g[y])&(g[s]|g[t]))continue;
                if(r.roll(++n)==0)idx=j;
            }
            if(idx<0)break;
            swap(b[i],b[idx]);auto [s,t]=b[i];U bit=1ULL<<(30+i);
            for(int k:{x,y,s,t})g[k]|=bit;
        }
        if(i==15){assert(validPack(g));return g;}
    }
}
Pack uniformFrequency(Rng& r){
   auto v=r.perm();Pack a{};
   for(int k=0;k<4;k++){
      r.shuffle(v);
      for(int j=0;j<45;j++)a[(45*k+j)/6]|=v[j];
   }
   if(!validPack(a))return uniformFrequency(r);
   return a;
}
// Repair repeated pairs using two complementary exchanges without changing the frequency of any ball.
bool repair(Pack& g,Rng& r,int limit){
    int e=describe(g).excess;
    for(int k=0;k<limit&&e>0;k++){
        int a=r.roll(30),b=-1;
        for(int j=0;j<30;j++)if(j!=a&&bits(g[a]&g[j])>1){b=j;break;}
        if(b<0)continue;
        U x=sampleOne(g[a]&g[b],r);
        int d=r.roll(30);
        if(g[d]&x)continue;
        U y=sampleOne(g[d]&~g[a],r);U m=x|y;
        int diff=0;
        for(int j=0;j<30;j++)if(j!=a&&j!=d&&bits(g[j]&m)==1){
            int s=bits(g[a]&g[j]),t=bits(g[d]&g[j]);
            diff+=C[bits((g[a]^m)&g[j])][2]+C[bits((g[d]^m)&g[j])][2]-C[s][2]-C[t][2];
        }
        if(diff<=0||(diff==1&&!r.roll(10))){
            g[a]^=m;g[d]^=m;e+=diff;
        }
    }
    return !e;
}
bool mutate(Pack& v,Rng& r,int mode){
    int i=r.roll(30),j=(i+1+r.roll(29))%30;
    U x=sampleOne(v[i]&~v[j],r),y=sampleOne(v[j]&~v[i],r);
    if(mode==0){
        v[i]^=x|y;v[j]^=x|y;
    }else if(mode==1){
        v[i]^=x|sampleOne(FULL^v[i],r);
    }else if(mode==2){
        int n=1+r.roll(min(4,bits(v[i]&~v[j])));
        U a=pull(v[i]&~v[j],n,r),b=pull(v[j]&~v[i],n,r);v[i]^=a|b;v[j]^=a|b;
    }else{
        int k=0;do{k=r.roll(30);}while(k==i||k==j);
        U z=sampleOne(v[k]&~v[j],r);U q=sampleOne(v[i]&~v[k],r);
        v[i]^=q|y;v[j]^=y|z;v[k]^=z|q;
    }
    return validPack(v);
}
int main(int argc,char**argv){
    tables();patterns();
    int phase=stoi(argv[1]),branch=stoi(argv[2]),refine=stoi(argv[3]);
    long long stop=stoll(argv[4]);assert(stop>time(nullptr));
    Rng rng{0x8741613162391a37ULL+U(phase)*100000007ULL};
    Pack champion{};int best;
    if(phase==13){
        champion=random30(0x1234424553543031ULL);best=area30(champion);
    }else{
        ifstream f("records/layout"+to_string(phase-1)+".tsv");long prev;int old;long long steps;
        f>>prev>>old>>steps>>best;for(U& v:champion)f>>v;
        assert(f&&validPack(champion)&&area30(champion)==best);
    }
    int initial=best,top=0;long long tests=0,numExact=0,numLinear=0,skipped=0;long mark=time(nullptr);
    ofstream trace("records/gains"+to_string(phase)+".tsv");assert(trace);
    auto evaluate=[&](const Pack& a){
        assert(validPack(a));auto s=describe(a);int v;
        if(s.mx<=1){
            v=linearCount(a);
            if(numLinear++%4000==0)assert(v==area30(a));
        }else{
            v=area30(a);numExact++;
        }
        ++tests;top=max(top,v);
        if(v>best){
            assert(v==area30(a));best=v;champion=a;
            trace<<time(nullptr)<<'\t'<<tests<<'\t'<<best;
            for(U z:a)trace<<'\t'<<z;
            trace<<endl;
        }
        return v;
    };
    while(time(nullptr)<stop){
        Pack a{};
        if(branch==0)a=paired(rng);
        if(branch==1)a=uniformFrequency(rng);
        if(branch==2)a=(rng.roll(2)?paired(rng):champion);
        if(branch==3)a=champion;
        if(branch==4)a=rng.roll(3)?champion:random30(rng.next());
        if(branch==5)a=uniformFrequency(rng);
        if(branch==1||branch==5){
            if(!repair(a,rng,3600)){skipped++;continue;}
        }
        if(refine&&!rng.roll(3))a=champion;
        int current=evaluate(a);
        int steps=branch==0?(refine?140:36):branch<=2?124:220;
        for(int i=0;i<steps&&time(nullptr)<stop;i++){
            Pack b=a;
            int span=branch==5?2+rng.roll(7):1;
            bool ok=true;
            for(int j=0;j<span&&ok;j++){
                int kind=branch==0?2:branch==1?0:branch==2?3:branch==3?1:branch==4?rng.roll(4):rng.roll(2)*2;
                ok=mutate(b,rng,kind);
            }
            if(!ok||a==b)continue;
            if((branch<3||branch==5)&& !repair(b,rng,branch==5?1900:460))continue;
            if(a==b)continue;
            int w=evaluate(b);
            double temp=(branch==4?15000.0:branch==3?4000.0:branch==5?1250.0:370.0)*pow(.003,double(i)/steps);
            if(w>=current||rng.roll(1000000)<1000000*exp(double(w-current)/temp)){a=b;current=w;}
        }
        if(time(nullptr)-mark>=180){
            mark=time(nullptr);cout<<mark<<' '<<phase<<' '<<tests<<' '<<top<<' '<<best<<' '<<numLinear<<' '<<numExact<<endl;
        }
    }
    assert(tests>0&&validPack(champion)&&best==byEnumeration(champion)&&best==area30(champion));
    ofstream dst("records/layout"+to_string(phase)+".tsv");
    dst<<time(nullptr)<<'\t'<<initial<<'\t'<<tests<<'\t'<<best;
    for(U v:champion)dst<<'\t'<<v;
    dst<<'\t'<<top<<'\t'<<numLinear<<'\t'<<numExact<<'\t'<<skipped<<endl;
    cout<<phase<<" best "<<best<<" tested "<<tests<<endl;
}
