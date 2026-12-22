#define INSPECT
#include "tourney.cpp"
struct Upper{
    unsigned membership[L]{};
    Picks line[M][2]{};
};
static_assert(sizeof(Upper)==49280);
bool feasible(Mask v,const Mask* games,int count){
    for(int i=0;i<count;i++){
        Mask common=games[i]&v;
        if(common&(common-1))return false;
    }
    return true;
}
void select(const Forecast& z, Upper& out){
    auto g=z.g;
    constexpr int wanted[10]={0,0,0,1,1,2,2,3,3,3};
    std::array<uint64_t,L> rank;
    for(int s=0;s<M;s++){
        RNG rng{z.raw.seed^0x5550504552353030ULL};
        for(int i=0;i<L;i++)rank[i]=(Mask(5000-z.score[s][i])<<48)|((rng.next()&0xffffffffULL)<<16)|i;
        auto first=rank.begin();
        std::sort(first,rank.end());
        for(int i=0;i<1200;i++)out.membership[ID(rank[i])]|=1U<<s;
        Mask p[10]{},v[10]{},seen=0,twice=0;
        int next=0;
        for(int k=0;k<10;k++){
            while(next<L){
                int ix=ID(rank[next++]);
                if(feasible(g[ix],p,k)){
                    p[k]=g[ix];out.line[s][0][k]=ix;break;
                }
            }
            assert(p[k]!=0);
            int best=10000,ix=-1;
            for(int j=0;j<L;j++){
                int id=ID(rank[j]);Mask x=g[id];
                int penalty=8*bits(x&twice)+abs(bits(x&seen)-wanted[k]);
                if(penalty<best&&feasible(x,v,k)){
                    ix=id;best=penalty;
                    if(!penalty)break;
                }
            }
            assert(ix>=0);
            v[k]=g[ix];twice|=seen&v[k];seen|=v[k];
            out.line[s][1][k]=ix;
        }
    }
}
int main(int argc,char**argv){
    assert(argc==6);
    replay(argv,[](const Forecast& z,std::ofstream& out){
        Upper results{};
        select(z,results);
        out.write((char*)&results,sizeof(results));
    });
}
