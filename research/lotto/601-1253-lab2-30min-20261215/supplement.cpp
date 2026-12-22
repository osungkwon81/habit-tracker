#define SUPPLEMENT
#include "direct.cpp"
struct Summary{First first; Mid mid; Picks last;int area;};
static_assert(sizeof(Summary)==440);
int main(int argc,char** argv){
    assert(argc>=10);tables();
    std::ifstream raw(argv[1],std::ios::binary);
    std::ofstream out(argv[2],std::ios::binary);
    std::ifstream history("draws.tsv");std::vector<Mask> prev;
    int panel=std::stoi(argv[3]),a=std::stoi(argv[4]),b=std::stoi(argv[5]);
    std::vector<int> ids;for(int i=6;i<argc;i++)ids.push_back(std::stoi(argv[i]));
    assert(ids[0]==0&&ids[1]==A*B*C);
    Input src;
    for(int round=a;round<=b;round++){
        assert(raw.read(reinterpret_cast<char*>(&src),inputBytes));
        assert(src.panel==panel && src.round==round && src.seed==((0x4C41423231323135ULL+panel*0x1D2BA63ULL)^(round*1000003ULL)));
        while(int(prev.size())<round-1){
            int r,no;history>>r;assert(r==int(prev.size())+1);Mask w=0;
            for(int k=0;k<6;k++){history>>no;w|=Mask(1)<<(no-1);}
            history>>no;assert(history&&bits(w)==6);prev.push_back(w);
        }
        auto z=std::make_unique<Experiment>(src,prev);
        std::vector<Summary> record(ids.size());
        for(int j=0;j<int(ids.size());j++){
            auto &v=record[j];
            int i=ids[j];
            if(i==A*B*C){
                Rng r{src.seed^0x434f4e54524f4cULL};Pool natural=z->natural;
                for(int k=0;k<10;k++){
                    std::swap(natural[k],natural[k+r.roll(L-k)]);
                    v.last[k]=natural[k];
                }
            }else{
                v.first=z->makeFirst(i/(B*C));z->prepare(v.first);
                auto m=z->middle(v.first,i/C%B);
                for(int k=0;k<M;k++)v.mid[k]=v.first[m[k]];
                Picks finals[C];z->finals(v.first,m,finals);v.last=finals[i%C];
            }
            Set ten;for(int k=0;k<10;k++)ten[k]=src.game[v.last[k]];
            v.area=Layout(ten).covered;
        }
        assert(record[0].last==src.end&&record[0].mid==src.mid&&record[0].first==src.first);
        auto alt=compare(src,record[2].last);
        out.write((char*)record.data(),sizeof(Summary)*ids.size());
        out.write((char*)&alt,sizeof(alt));
    }
    assert(raw.peek()==EOF);out.close();assert(out);
}
