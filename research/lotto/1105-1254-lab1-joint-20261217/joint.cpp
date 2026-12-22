#define main primary_program
#include "../1105-1254-lab1-hybrid-20261217/hybrid.cpp"
#undef main
#include "../1105-1254-lab1-hybrid-20261217/scratch/search.inc"
#include "../1105-1254-lab1-hybrid-20261217/scratch/relabel.inc"
constexpr int ED[5]={27,29,30,31,32};
constexpr int Q[5]={3,3,4,4,4};
struct New {
    array<Ten,8> g;
    array<Score,8> s;
    array<U,2> fp;
};
static_assert(sizeof(New)==720);
struct State{array<Ten,3> w{};int floor[3]{};};
void build(const Row& row,const Third& ref,const Result& primary,State& mem,ostream& f,ostream& raw){
    Plan pl(row);pl.reset();
    New out{};
    Search opt{pl,Rng{row.seed^0xC34A3962D0E4712BULL}};
    for(int i=0;i<45;i++)opt.multiplier[i]=3300*pl.freq[i];
    for(int j=0;j<5;j++){
        opt.bound=0;opt.best=Assigned{};opt.edge=ED[j];
        for(int t=0;t<9||!opt.best.a;t++){
            if(t>100)throw runtime_error("profile");
            Ten model=opt.propose({Q[j],1});
            opt.improve(opt.rename(model),120,false);
        }
        out.g[j]=opt.best.t;
        if(j<2)continue;
        int k=j-2;
        opt.bound=mem.floor[k];
        if(opt.best.a<opt.bound)opt.best=Assigned{};
        if(opt.bound>0){
            for(int t=0;t<5||!opt.best.a;t++){
                if(t>100)throw runtime_error("history");
                opt.improve(opt.rename(mem.w[k]),120,t%3!=2);
            }
        }
        assert(opt.best.a>=opt.bound);out.g[5+k]=opt.best.t;
    }
    PairSearch local{pl,Rng{row.seed^0x775e021a2074c215ULL}};local.setup();
    for(int i=0;i<7;i++)local.include(ref.g[i]);
    local.include(primary.g[2]);
    for(int i=0;i<8;i++)out.g[i]=local.improve(out.g[i]);
    for(U x:opt.store)if(seen.add(x))local.pool.push_back(x);
    assert(local.pool.size()<L);
    while(local.pool.size()<L){U x=local.rng.draw();if(pl.disjoint(x)&&seen.add(x))local.pool.push_back(x);}
    out.fp=hashCodes(local.pool);
    List bank(local.pool,pl);Exclusion prior;prior.attach(row.anchor);
    for(int i=0;i<8;i++){
        auto& g=out.g[i];
        g=bank.refine(g,1,linearArea(g),true);
        assert(edges(g)==ED[i<5?i:i-3]);
        for(U x:g)assert(seen.present(x)&&pl.disjoint(x));
        int area=linearArea(g);
        if(i>=5){int k=i-5;assert(area>=mem.floor[k]);mem.floor[k]=area;mem.w[k]=g;}
        int all=0;
        for(int j=0;j<i;j++)if(g==out.g[j])all=out.s[j].j;
        if(!all){Exclusion merged=prior;merged.attach(g);all=merged.exact();}
        out.s[i]={area,all};
    }
    emit(f,out);raw.write((char*)local.pool.data(),sizeof(U)*L);
}
int main(int argc,char**argv){
    assert(argc==2);tables();
    int p=stoi(argv[1]);string tag=to_string(p);
    string base="../1105-1254-lab1-coverage-20261217/",last="../1105-1254-lab1-hybrid-20261217/";
    if(p>=3001)base+="extra/";
    ifstream in(base+"fixed/"+tag+".tsv"),third(last+"refined/"+tag+".dat",ios::binary),one(last+"runs/"+tag+".dat",ios::binary);
    assert(in&&third&&one);
    string fn="runs/"+tag+".dat",temp="scratch/"+tag+".tmp";
    assert(!filesystem::exists(fn)&&!filesystem::exists(temp));
    ofstream f(fn,ios::binary),raw(temp,ios::binary);assert(f&&raw);
    State mem;
    for(int r=1105;r<=1254;r++){
        Row row{};string line;assert(getline(in,line));istringstream s(line);
        s>>row.r>>row.p>>row.seed;for(U& m:row.anchor)s>>m;
        assert(s&&row.r==r&&row.p==p&&row.seed==((0x4449524543543235ULL+U(p)*0x1D2BA63ULL)^(U(r)*1000003ULL)));
        Third ref;Result primary;
        assert(third.read((char*)&ref,sizeof(ref))&&one.read((char*)&primary,sizeof(primary)));
        build(row,ref,primary,mem,f,raw);
    }
    f.close();raw.close();assert(f&&raw);
}
