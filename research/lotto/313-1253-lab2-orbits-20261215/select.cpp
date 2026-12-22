#include "models.hpp"
void forecast(const Bank& pool,const Input& src,Choices& out){
    controls(pool,src,out);
    array<ID,L> order; iota(order.begin(),order.end(),0);
    Rng r{src.seed^0x52454c4159535432ULL};
    for(int j=L-1;j>0;j--)swap(order[j],order[r.roll(j+1)]);
    for(int s=0;s<4;s++){
        vector<ID> buckets[28];for(auto& v:buckets)v.reserve(700);
        M g1=groups15[src.round-1][s][0],g2=groups15[src.round-1][s][1];
        for(ID i:order){
            int u=bits(pool[i]&g1),v=bits(pool[i]&g2);
            buckets[7*u-u*(u-1)/2+v].push_back(i);
        }
        for(int w=0;w<2;w++)for(int h=0;h<4;h++){
            int base=4+s*16+w*8+h*2;
            Selection found{pool};
            for(int b:orders[src.round-1][s][w][h]){
                for(ID ix:buckets[b])if(found.valid(pool[ix])){
                    found.accept(ix);
                    if(found.n==3){
                        auto fixed=found;
                        out[base+1]=fixed.fill(src.seed);
                    }
                    if(found.n==10)break;
                }
                if(found.n==10)break;
            }
            assert(found.n==10);
            out[base]=found.slots;
        }
    }
}
int main(int argc,char**argv){
    assert(argc==4);
    string work=argv[1],tag=argv[2];
    loadModel(work);initBank(work);
    ifstream source(work+"/../raw-"+tag+".dat",ios::binary);
    ofstream buffer(work+"/bank-"+string(argv[3])+".part",ios::binary),picks(work+"/select-"+tag+".part",ios::binary);
    Input src;
    auto banks=make_unique<Suite>();auto chosen=make_unique<Portfolio>();
    int panel,a,b;
    assert(sscanf(tag.c_str(),"%d-%d-%d",&panel,&a,&b)==3);
    for(int t=a;t<=b;t++){
        assert(source.read((char*)&src,108452));
        assert(t==src.round&&src.panel==panel&&src.seed==((0x4449524543543235ULL+panel*0x1D2BA63ULL)^(M(t)*1000003)));
        populate(*banks,src);
        for(int j=0;j<groups;j++)forecast((*banks)[j],src,(*chosen)[j]);
        buffer.write((char*)banks.get(),sizeof(Suite));picks.write((char*)chosen.get(),sizeof(Portfolio));
    }
    assert(source.peek()==EOF);buffer.close();picks.close();assert(buffer&&picks);
}
