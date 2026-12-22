#include "area.hpp"
struct Record {
    Picks slots;
    Areas area;
};
static_assert(sizeof(Record)==32);
void solve(Input& in,std::ofstream& out) {
    bool original[L]{};
    ID bank[2][6000];int size[2]{};
    for(auto i:in.origin)original[i]=true;
    for(int i=0;i<L;i++){int b=original[i]; bank[b][size[b]++]=i;}
    assert(size[0]==6000&&size[1]==6000);
    for(int q:{0,2,5,8,10})for(int method=0;method<2;method++) {
        int used[2]{};
        bool taken[L]{};
        Record item{};
        Set games;Mask seen=0,twice=0;
        for(int t=0;t<10;t++){
            int src=((t+1)*q+5)/10-(t*q+5)/10;
            RNG rng{in.seed^0x4F524947494E3344ULL^((2*(used[src]++)+src+1)*0xD6E8FEB86659FD93ULL)};
            int best=1000000000,ix=-1;
            if(!method) {
                do{ix=bank[src][rng.roll(6000)];}while(taken[ix]);
            } else {
                int offset=rng.roll(6000),step;
                do{step=rng.roll(5999)+1;}while(std::gcd(step,6000)!=1);
                for(int j=0;j<256;j++){
                    int k=bank[src][offset];
                    offset=(offset+step)%6000;
                    if(taken[k])continue;
                    Mask m=in.game[k];
                    int maxShare=0,excess=0;
                    for(int i=0;i<t;i++){
                        int shared=bits(games[i]&m);
                        maxShare=std::max(shared,maxShare);
                        excess+=std::max(0,shared-1);
                    }
                    int v=10000*std::max(0,maxShare-1)+200*excess+9*bits(m&twice)+bits(m&seen);
                    if(v<best){best=v;ix=k;if(v==0)break;}
                }
            }
            assert(ix>=0&&!taken[ix]&&original[ix]==src);taken[ix]=1;
            item.slots[t]=ix;games[t]=in.game[ix];
            twice|=seen&games[t];seen|=games[t];
        }
        assert(used[1]==q);item.area=countExactly(games);
        out.write((char*)&item,sizeof(item));
    }
}
int main(int argc,char**argv) {
    tables();std::string folder=std::string(argv[1])+"/",tag;
    while(std::cin>>tag){
        std::ifstream src(folder+"raw-"+tag+".dat",std::ios::binary);
        std::ofstream out(folder+"origin-"+tag+".dat",std::ios::binary);
        Input in;
        while(src.read((char*)&in,inputSize))solve(in,out);
        assert(src.eof()&&!src.bad());
        out.close();assert(out);
    }
}
