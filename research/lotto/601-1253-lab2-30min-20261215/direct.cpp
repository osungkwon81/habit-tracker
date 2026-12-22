#include "frozen.hpp"
using Six=std::array<Picks,6>;
struct Extra{Six picks;int area[6];};
static_assert(sizeof(Extra)==144);
int overlap(Mask a,Mask b){return pairs[bits(a&b)]-400;}
Picks direct(const Input& src,const Picks& prior,int fixed){
    Picks picks{};auto g=src.game;
    int sum[L]{};bool used[L]{};
    for(int k=0;k<10;k++){
        int next=-1;
        if(k<fixed)next=prior[k];
        else{
            int best=1000000000;
            for(int j=0;j<L;j++)if(!used[j]&&sum[j]<best){
                best=sum[j];next=j;
            }
        }
        assert(next>=0&&!used[next]);picks[k]=next;used[next]=true;
        for(int j=0;j<L;j++)sum[j]+=overlap(g[j],g[next]);
    }
    for(int move=0;move<6;move++){
        int best=0,next=-1,slot=-1;
        for(int k=fixed;k<10;k++){
            int x=picks[k],value=sum[x]-overlap(g[x],g[x]);
            for(int j=0;j<L;j++)if(!used[j]){
                int delta=sum[j]-overlap(g[j],g[x])-value;
                if(delta<best){best=delta;next=j;slot=k;}
            }
        }
        if(slot<0)break;
        int old=picks[slot];used[old]=false;used[next]=true;picks[slot]=next;
        for(int j=0;j<L;j++)sum[j]+=overlap(g[j],g[next])-overlap(g[j],g[old]);
    }
    for(int k=0;k<fixed;k++)assert(picks[k]==prior[k]);
    return picks;
}
Extra compare(const Input& src,const Picks& primary){
    Extra out{};
    Rng r{src.seed^0x4452435453454544ULL};
    Picks high{},donor{};
    high[0]=r.roll(3600);
    bool retained[L]{};for(int i:src.origin)retained[i]=true;
    do{donor[0]=r.roll(L);}while(retained[donor[0]]);
    for(int i=0;i<6;i++){
        auto& x=out.picks[i];
        x=direct(src,i<2?src.end:i<4?primary:i==4?high:donor,i>=4?1:i%2?7:3);
        Set masks;for(int k=0;k<10;k++)masks[k]=src.game[x[k]];
        out.area[i]=Layout(masks).covered;
        if(src.round==601&&src.panel==1)assert(out.area[i]==exhaustive(masks));
    }
    return out;
}
#ifndef SUPPLEMENT
int main(int argc,char** argv){
    assert(argc==5);tables();
    std::ifstream raw(argv[1],std::ios::binary),ix(argv[2],std::ios::binary);
    std::ofstream out(argv[3],std::ios::binary);int focus=std::stoi(argv[4]);
    Input in;Output selection;
    while(raw.read(reinterpret_cast<char*>(&in),inputBytes)){
        assert(ix.read(reinterpret_cast<char*>(&selection),sizeof(selection)));
        auto extra=compare(in,selection.last[focus]);
        out.write(reinterpret_cast<const char*>(&extra),sizeof(extra));
    }
    assert(!raw.bad()&&ix.peek()==EOF);out.close();assert(out);
}
#endif
