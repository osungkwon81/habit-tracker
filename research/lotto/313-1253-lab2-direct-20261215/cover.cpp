#define INSPECT
#include "tourney.cpp"
using Areas=std::array<int,3>;
Areas countExactly(const Set& games){
    Areas areas{Layout(games).covered,113500,2350};
    for(int level=4;level<=5;level++){
        std::unordered_map<Mask,unsigned> extra;
        for(int i=0;i<10;i++)for(int j=0;j<i;j++){
            int shared=bits(games[i]&games[j]);
            if(shared<2*level-6)continue;
            Mask cells[4]={games[i]&games[j],games[i]&~games[j],games[j]&~games[i],full&~(games[i]|games[j])};
            std::vector<Mask> opts[4][7];
            for(auto p:pairPatterns[shared]){
                if(p[0]+p[1]<level||p[0]+p[2]<level)continue;
                for(int a=0;a<4;a++)if(opts[a][p[a]].empty())subsets(cells[a],p[a],0,opts[a][p[a]]);
                for(auto a:opts[0][p[0]])for(auto b:opts[1][p[1]])for(auto c:opts[2][p[2]])for(auto d:opts[3][p[3]])
                    extra[a|b|c|d]|=(1<<i)|(1<<j);
            }
        }
        for(auto& z:extra)areas[level-3]-=bits(z.second)-1;
    }
    assert(areas[0]>=areas[1]&&areas[1]>=areas[2]&&areas[2]>10);
    return areas;
}
Areas brute(const Set& games){
    Areas ans{};
    for(Mask mask=63;mask<=full;){
        int mx=0;for(auto g:games)mx=std::max(mx,bits(mask&g));
        for(int t=0;t<=2;t++)ans[t]+=mx>=t+3;
        Mask low=mask&-mask,nxt=mask+low;mask=nxt|(((mask^nxt)>>2)/low);
    }return ans;
}
int main(int argc,char**argv){
    assert(argc>=6);tables();
    std::ifstream raw(argv[1],std::ios::binary),ix(argv[2],std::ios::binary);
    std::ofstream stream(argv[3],std::ios::binary);
    Input row;Output out;int count=0;
    while(raw.read((char*)&row,inputSize)){
        assert(ix.read((char*)&out,sizeof(out)));
        for(int a=4;a<argc;a++){
            int k=std::stoi(argv[a]);Set games;
            for(int j=0;j<10;j++)games[j]=row.game[out.line[k][j]];
            auto comp=countExactly(games);
            if(row.panel==13&&row.round==1001){
                assert(comp==brute(games));count++;
            }
            stream.write((char*)&comp,sizeof(comp));
        }
    }
    if(count)std::cerr<<count<<" methods checked for all 3 levels against 8145060 draws.\n";
    assert(ix.peek()==EOF&&!raw.bad());stream.close();assert(stream);
}
