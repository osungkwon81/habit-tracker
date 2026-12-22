#include "old_family.hpp"
#include <set>

struct Random {
    Mask state;
    unsigned below(unsigned n) {
        const Mask threshold=(Mask(0)-n)%n;
        Mask v;
        do {state+=0x9E3779B97F4A7C15ULL;v=mix(state);} while(v<threshold);
        return v%n;
    }
    Mask draw() {
        Mask m=0;
        while(bits(m)<6)m|=Mask(1)<<below(45);
        return m;
    }
};

struct Subsets {
    std::array<int,20> triples;
    std::array<int,15> pairs;
    explicit Subsets(Mask m) {
        int n[6],k=0,t=0,p=0;
        while(m){n[k++]=__builtin_ctzll(m);m&=m-1;}
        for(int c=1;c<6;c++)for(int b=0;b<c;b++){
            pairs[p++]=n[b]+choose[n[c]][2];
            for(int a=0;a<b;a++)triples[t++]=n[a]+choose[n[b]][2]+choose[n[c]][3];
        }
    }
};

struct Exposure {
    std::array<int,14190> triples{};
    std::array<int,990> pairs{};
    std::pair<int,int> gain(const Subsets& s)const {
        int fresh=0,cost=0;
        for(int i:s.triples)fresh+=triples[i]==0;
        for(int i:s.pairs)cost+=pairs[i];
        return {fresh,-cost};
    }
    void add(const Subsets& s) {
        for(int i:s.triples)++triples[i];
        for(int i:s.pairs)++pairs[i];
    }
};

using Arms=std::array<Initial,9>;
void drawStrata(const Pool& pool,int mode,const std::vector<Mask>& simulated,Arms& arms) {
    Random lottery{pool.seed^0x537472617461ULL^Mask(mode)};
    Exposure coverage[2];
    auto remaining=simulated;
    for(int slot=0;slot<160;slot++) {
        int lo=slot*75,hi=lo+75;
        if(mode==1){
            if(slot<96){lo=slot*3600/96;hi=(slot+1)*3600/96;}
            else{lo=3600+(slot-96)*8400/64;hi=3600+(slot-95)*8400/64;}
        }
        std::array<Id,16> ids;
        for(int i=0;i<16;i++){
            Id x;
            do{x=lo+lottery.below(hi-lo);}while(std::find(ids.begin(),ids.begin()+i,x)!=ids.begin()+i);
            ids[i]=x;
        }
        int arm=3*mode,bestCount=-1;
        std::pair<int,int> best[2]={{-1,0},{-1,0}};
        arms[arm][slot]=ids[0];
        for(Id i:ids){
            Mask mask=pool.masks[i];
            Subsets s(mask);
            auto gain=coverage[0].gain(s);
            if(gain>best[0]){best[0]=gain;arms[arm+1][slot]=i;}
            int count=0;
            for(Mask test:remaining)count+=bits(test&mask)>=3;
            gain=coverage[1].gain(s);
            if(count>bestCount || (count==bestCount && gain>best[1])){
                bestCount=count;best[1]=gain;arms[arm+2][slot]=i;
            }
        }
        for(int method=0;method<2;method++)coverage[method].add(Subsets(pool.masks[arms[arm+1+method][slot]]));
        Mask chosen=pool.masks[arms[arm+2][slot]];
        remaining.erase(std::remove_if(remaining.begin(),remaining.end(),[&](Mask m){return bits(chosen&m)>=3;}),remaining.end());
    }
}

Arms selectArms(const Pool& pool){
    Arms arms;
    Random virtualDraws{pool.seed^0x5649525455414CULL};
    std::vector<Mask> simulated(2048);
    for(auto& m:simulated)m=virtualDraws.draw();
    drawStrata(pool,0,simulated,arms);
    drawStrata(pool,1,simulated,arms);
    Family family(pool);arms[6]=family.select(818);arms[7]=pool.initial(221);
    Random control{pool.seed^0x5531363043544CULL};
    for(auto it=arms[8].begin();it!=arms[8].end();++it){
        Id x;do{x=control.below(12000);}while(std::find(arms[8].begin(),it,x)!=it);
        *it=x;
    }
    return arms;
}

int main(int argc,char** argv){
    if(argc!=3)return 2;
    tables();
    std::string folder=argv[1],panel=argv[2];
    std::ifstream draws(folder+"/draws.tsv");
    std::ofstream out(folder+"/coverage-"+panel+".out",std::ios::binary);
    int r,n,rounds=0;
    while(draws>>r){
        Mask win=0;for(int i=0;i<6;i++){draws>>n;win|=Mask(1)<<(n-1);}draws>>n;
        if(r<1001)continue;
        std::ifstream input(folder+"/"+panel+"-"+std::to_string(r)+".bin",std::ios::binary);
        Pool pool(input);
        auto arms=selectArms(pool);
        std::array<uint8_t,12000> grades{};
        for(int i=0;i<12000;i++){
            Mask m=pool.masks[i];int h=bits(m&win);
            grades[i]=h==6?1:h==5?((m&(Mask(1)<<(n-1)))?2:3):h==4?4:h==3?5:0;
        }
        for(const auto& a:arms){
            auto b=pool.middle(a);auto c=pool.final(b);
            assert(std::set<Id>(a.begin(),a.end()).size()==160);
            writeCounts(out,a,grades);writeCounts(out,b,grades);writeCounts(out,c,grades);
            for(Id i:c){out.put(i&255);out.put(i>>8);}
        }
        ++rounds;
    }
    out.close();return rounds==253 && out?0:2;
}
