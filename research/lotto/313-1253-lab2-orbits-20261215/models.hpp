#include "pool.hpp"
using ID=uint16_t;
using Ten=array<ID,10>;
constexpr int L=12000,methods=68,groups=11;
using Bank=array<M,L>;
using Suite=array<Bank,groups>;
using Choices=array<Ten,methods>;
using Portfolio=array<Choices,groups>;
M groups15[1253][4][2];uint8_t gap[1253][45],orders[1253][4][2][4][28];
struct Input{
    int round,panel;M seed;Bank pool;
    array<ID,160> first;
    array<ID,48> middle;
    Ten end;
    array<ID,6000> origin;
};
static_assert(offsetof(Input,origin)+sizeof(Input::origin)==108452);
void loadModel(string work){
    for(int n=0;n<=45;n++){
        C[n][0]=1;
        if(n)for(int k=1;k<=6;k++)C[n][k]=C[n-1][k]+C[n-1][k-1];
    }
    ifstream f(work+"/criteria.bin",ios::binary);
    f.read((char*)groups15,sizeof(groups15));f.read((char*)gap,sizeof(gap));f.read((char*)orders,sizeof(orders));assert(f);
}
array<V,9> templates;
void initBank(string work){
    templates[0]=getpool("U",work);
    for(int i=0;i<8;i++)templates[i+1]=getpool("R"+to_string(i),work);
}
void populate(Suite& row,const Input& src){
    row[0]=src.pool;
    Rng rng{src.seed^0x52494e4731323030ULL};
    array<M,45> perm;
    for(int j=0;j<45;j++)perm[j]=M(1)<<j;
    for(int j=44;j>0;j--)swap(perm[j],perm[rng.roll(j+1)]);
    M look[5][512]{};
    for(int j=0;j<5;j++)for(int v=1;v<512;v++)look[j][v]=look[j][v&(v-1)]|perm[9*j+low(v)];
    for(int i=0;i<9;i++){
        int n=0;
        for(M x:templates[i])row[1+i][n++]=look[0][x&511]|look[1][(x>>9)&511]|look[2][(x>>18)&511]|look[3][(x>>27)&511]|look[4][x>>36];
        assert(n==L);
    }
    auto &target=row[10],&base=row[8];
    unordered_set<M> seen;seen.reserve(16384);
    int n=0;
    for(int j:src.origin){M v=src.pool[j];target[n++]=v;seen.insert(v);}
    assert(seen.size()==6000);
    for(int j=0;j<L&&n<L;j++){
        int k=j<15?j:j<11985?j+15:j-11970;
        if(seen.insert(base[k]).second)target[n++]=base[k];
    }
    assert(n==12000&&seen.size()==12000);
}
struct Selection{
    const Bank& bank;
    M seen=0,twice=0;
    M x[10]{};
    int n=0;
    Ten slots{};
    bool valid(M y) const {
        for(int j=0;j<n;j++)if(bits(y&x[j])>=2)return false;
        return true;
    }
    void accept(ID i){
        M v=bank[i];twice|=v&seen;seen|=v;
        slots[n]=i;x[n++]=v;
    }
    Ten fill(M seed){
        Rng r{seed^0x434f564552303035ULL};
        for(;n<10;){
            int j=r.roll(L),step;do{step=r.roll(L-1)+1;}while(gcd(step,L)!=1);
            int cost=10000,index=-1;
            int wanted=max(0,6-(45-bits(seen)));
            for(int z=0;z<128||index<0;z++){
                assert(z<L);
                M y=bank[j];
                int penalty=bits(y&twice)*8+bits(y&seen);
                if(penalty<cost&&valid(y)){
                    index=j;cost=penalty;if(cost==wanted)break;
                }
                j+=step;if(j>=L)j-=L;
            }
            assert(index>=0);accept(index);
        }
        return slots;
    }
};
void controls(const Bank& v,const Input& src,Choices& out){
    Rng r{src.seed^0x756e69666f726d32ULL};
    for(int j=0;j<10;j++){
        ID x;do{x=r.roll(L);}while(find(out[0].begin(),out[0].begin()+j,x)!=out[0].begin()+j);
        out[0][j]=x;
    }
    out[3]=Selection{v}.fill(src.seed);
    int z[L];double total=0,square=0;
    for(int i=0;i<L;i++){
        int g=0;
        for(M x=v[i];x;x&=x-1)g-=abs(int(gap[src.round-1][low(x)])-7);
        g*=1000;total+=g;square+=double(g)*g;z[i]=g;
    }
    double avg=total/L,sd=sqrt(max(0.,square/L-avg*avg));
    array<M,L> rank;
    Rng tie{src.seed^0x5550504552353030ULL};
    for(int i=0;i<L;i++){
        int value=clamp(int(round((z[i]-avg)*1000/max(1.,sd))),-4250,4250);
        rank[i]=(M(5000-value)<<48)|((tie.next()&0xffffffffULL)<<16)|i;
    }
    sort(rank.begin(),rank.end());
    Selection p{v},b{v};int t=0;
    constexpr int wanted[]={0,0,0,1,1,2,2,3,3,3};
    for(int j=0;j<10;j++){
        while(t<L&&!p.valid(v[ID(rank[t])]))t++;assert(t<L);p.accept(ID(rank[t++]));
        int best=1000,index=-1;
        for(M key:rank){
            int i=ID(key);M y=v[i];
            int penalty=8*bits(y&b.twice)+abs(bits(y&b.seen)-wanted[j]);
            if(penalty<best&&b.valid(y)){best=penalty;index=i;if(!best)break;}
        }
        assert(index>=0);b.accept(index);
    }
    out[1]=p.slots;out[2]=b.slots;
}
