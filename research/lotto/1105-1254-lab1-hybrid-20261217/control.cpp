#define main hybrid_program
#include "hybrid.cpp"
#undef main
#include "scratch/fit.inc"
#include "scratch/search.inc"
#include "scratch/relabel.inc"
int main(int argc,char**argv) {
    assert(argc==3);tables();
    int p=stoi(argv[1]);string tag=to_string(p);assert(p>=2101&&p<=2171&&(p-2101)%5==0);
    string base="../1105-1254-lab1-coverage-20261217/";
    ifstream in(base+"fixed/"+tag+".tsv"),chosen(base+"chosen/"+tag+".bin",ios::binary),hashes(base+"chosen/"+tag+".pool",ios::binary);
    assert(in&&chosen&&hashes&&!filesystem::exists(argv[2]));
    ofstream save(argv[2],ios::binary);assert(save);
    for(int r=1105;r<=1254;r++){
        Row row{};string line;assert(getline(in,line));istringstream s(line);
        s>>row.r>>row.p>>row.seed;
        for(U& m:row.anchor)s>>m;
        for(U& m:row.old)s>>m;
        assert(s&&row.r==r&&row.p==p);
        array<Ten,67> cand{};array<array<U,2>,9> h{};
        assert(chosen.read((char*)&cand,sizeof(cand))&&hashes.read((char*)&h,sizeof(h)));
        Plan pl(row);Evolution evo;
        auto model=evo.next(pl).first;
        ostringstream fg(ios::binary|ios::out);
        Ten gf=Fit{row}.pick(model,seen,fg);
        assert(fg.tellp()==8*L);
        Memory mem;ostringstream stage1(ios::binary|ios::out),pools(ios::binary|ios::out);
        rowrun(row,gf,cand[38],h[4],mem,stage1,pools);
        assert(stage1.tellp()==sizeof(Result)&&pools.tellp()==16*L);
        Result parent{};
        istringstream check(stage1.str(),ios::binary|ios::in);
        assert(check.read((char*)&parent,sizeof(parent)));
        Archive bank;Search engine{pl,Rng{row.seed^0x3FADD0BB91E7D19FULL}};
        Secondary a{};engine.get(bank,a,parent);
        PairSearch pairEngine{pl,Rng{row.seed^0xCAC019BDCDE26B82ULL}};
        Third b{};int limit=0;pairEngine.run(b,parent,a,limit);
        assert(engine.store.size()==L&&pairEngine.pool.size()==L);
        emit(save,parent);emit(save,a);emit(save,b);
    }
    save.close();assert(save);
}
