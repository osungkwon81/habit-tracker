#include <array>
#include <cstdio>
#include <cstdlib>
#include <cassert>
#include <cstdint>
#include <fstream>
#include <vector>
using Mask=uint64_t;
using Games=std::array<Mask,10>;
int main(int argc,char** argv){
    if(argc!=4)return 4;
    std::ifstream in(argv[1],std::ios::binary);
    std::ofstream out(argv[2],std::ios::binary);
    int n=std::stoi(argv[3]);
    std::vector<uint8_t> anchor(8145060);
    Games row;
    while(in.read((char*)row.data(),sizeof(row))){
        for(int j=0;j<n;j++){
            if(j)in.read((char*)row.data(),sizeof(row));
            assert(in);int pos=0;
            int32_t hist[15]{};
            for(int a=0;a<40;a++)
            for(int b=a+1;b<41;b++)
            for(int c=b+1;c<42;c++)
            for(int d=c+1;d<43;d++)
            for(int e=d+1;e<44;e++)
            for(int f=e+1;f<45;f++){
                Mask x=(1ull<<a)|(1ull<<b)|(1ull<<c)|(1ull<<d)|(1ull<<e)|(1ull<<f);
                int hit=0;
                for(Mask v:row)hit+=__builtin_popcountll(v&x)>=3;
                if(!j)anchor[pos]=hit>0;
                hist[hit]++;hist[11+2*anchor[pos]+(hit>0)]++;pos++;
            }
            assert(pos==8145060);out.write((char*)hist,sizeof(hist));
        }
    }
    out.close();return out?0:9;
}
