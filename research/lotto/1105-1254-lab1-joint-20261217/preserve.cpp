#define main previous_stage
#include "../1105-1254-lab1-hybrid-20261217/hybrid.cpp"
#undef main
#include "../1105-1254-lab1-hybrid-20261217/scratch/search.inc"
#include "../1105-1254-lab1-hybrid-20261217/scratch/relabel.inc"
struct PairOut{array<Ten,2> g;array<Score,2> s;};
int main(int argc,char**argv){
    assert(argc==2);tables();int p=stoi(argv[1]);string tag=to_string(p);
    string prefix="../1105-1254-lab1-coverage-20261217/";if(p>=3001)prefix+="extra/";
    ifstream in(prefix+"fixed/"+tag+".tsv"),parent("../1105-1254-lab1-hybrid-20261217/refined/"+tag+".dat",ios::binary);
    assert(parent&&in);string fn="runs/p"+tag+".dat";assert(!filesystem::exists(fn));ofstream file(fn,ios::binary);
    int floor[2]{};
    for(int r=1105;r<=1254;r++){
        string line;assert(getline(in,line));istringstream s(line);
        Row row{};s>>row.r>>row.p>>row.seed;for(U& m:row.anchor)s>>m;assert(s&&row.r==r&&row.p==p);
        Third prev;assert(parent.read((char*)&prev,sizeof(prev)));
        Plan pl(row);Exclusion ref;ref.attach(row.anchor);PairOut out{};
        for(int i=0;i<2;i++){
            Ten src=prev.g[6-i];out.g[i]=src;out.s[i]=prev.s[6-i];assert(linearArea(src)>=floor[i]);floor[i]=linearArea(src);
            for(U k:{0x514BE35785B20F3BULL,0xFF54DC2091078DA1ULL}){
                PairSearch opt{pl,Rng{row.seed^k}};opt.setup();Ten t=opt.improve(src);
                assert(linearArea(t)==out.s[i].a);
                if(t==src||t==out.g[i])continue;
                Exclusion trial=ref;trial.attach(t);int exact=trial.exact();
                if(exact>out.s[i].j){out.s[i].j=exact;out.g[i]=t;}
            }
        }
        emit(file,out);
    }
    file.close();assert(file);
}
