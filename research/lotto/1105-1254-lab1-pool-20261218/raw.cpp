#include "../1105-1254-lab1-coverage-20261217/common.hpp"
int main(int argc,char**argv){
    assert(argc==4);ios::sync_with_stdio(false);tables();
    int width=stoi(argv[1]); ifstream gen(argv[2],ios::binary),state("state/"+string(argv[3])+".in",ios::binary);
    ifstream answers("../1105-1254-lab1-coverage-20261217/draws.tsv");
    assert(gen&&state&&answers);
    Index idx;
    for(int r=1;r<=1254;r++){
        int id,k;answers>>id;assert(answers&&id==r);
        U win=0;for(int t=0;t<6;t++){answers>>k;win|=1ULL<<(k-1);}
        answers>>k;U bonus=1ULL<<(k-1);assert(answers&&bits(win)==6&&!(win&bonus));
        if(r<1105)continue;
        Pool cards(L);U h[2],actual[2]={0x10244812bbc78d92ULL,0x842108e8754bc321ULL};
        int count,protected0;U anchors[20];
        state.seekg(8,ios::cur);assert(state.read((char*)anchors,sizeof(anchors)));state.seekg(360,ios::cur);
        assert(cin.read((char*)cards.data(),8*L));
        assert(gen.read((char*)h,16)&&gen.read((char*)&count,4)&&gen.read((char*)&protected0,4)&&count==12000);
        idx.reset();int stats[12]{},degree[45]{};
        for(U x:cards){
            assert(x<=FULL&&bits(x)==6&&idx.add(x));
            actual[0]=(actual[0]^x)*1099511628211ULL;
            actual[1]^=(x+0x21444de670be67c5ULL+(actual[1]<<6)+(actual[1]>>2));
            for(U a=x;a;a&=a-1)degree[low(a)]++;
            int k=bits(win&x);
            if(k>=3)stats[k==6?4:k==5?(x&bonus?3:2):k-3]++;
            stats[5]+=k;
        }
        for(auto z:anchors)assert(!idx.present(z));
        assert(h[0]==actual[0]&&h[1]==actual[1]);
        stats[6]=*min_element(degree,degree+45);stats[7]=*max_element(degree,degree+45);
        for(int n:degree)stats[8]+=(n-1600)*(n-1600);
        stats[9]=protected0;
        for(int j=0;j<width;j++){
            Ten g;int scores[2];
            assert(gen.read((char*)&g,80)&&gen.read((char*)scores,8));
            for(int i=0;i<10;i++){
                assert(idx.present(g[i]));
                for(int l=0;l<i;l++)assert(bits(g[i]&g[l])<=1);
            }
            assert(linearArea(g)==scores[0]);
        }
        cout.write((char*)stats,sizeof(stats));
    }
    assert(cin.peek()==EOF&&gen.peek()==EOF&&cout);
}
