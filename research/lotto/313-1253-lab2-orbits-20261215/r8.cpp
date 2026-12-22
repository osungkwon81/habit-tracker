#include "select.hpp"
int main(int argc,char**argv){
    string work=argv[1],tag;loadModel(work);
    V v=getpool("R8",work);
    while(cin>>tag){
        ifstream source(work+"/../raw-"+tag+".dat",ios::binary);
        Input src;Bank raw;Choices picks;
        while(source.read((char*)&src,108452)){
            Rng rng{src.seed^0x52494e4731323030ULL};
            array<M,45> perm;
            for(int j=0;j<45;j++)perm[j]=M(1)<<j;
            for(int j=44;j>0;j--)swap(perm[j],perm[rng.roll(j+1)]);
            for(int i=0;i<L;i++){
                M val=0;for(M y=v[i];y;y&=y-1)val|=perm[low(y)];
                raw[i]=val;
            }
            forecast(raw,src,picks);
            cout.write((char*)raw.data(),8*L);
            cout.write((char*)picks.data(),sizeof(picks));
        }
        assert(cout&&source.eof());
    }
}
