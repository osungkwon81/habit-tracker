#include <array>
#include <cassert>
#include <cstdint>
#include <fstream>
using U=uint64_t;
using Batch=std::array<U,10>;
int main(int argc,char** argv){
    if(argc!=3)return 1;
    std::ifstream input(argv[1],std::ios::binary);
    std::ofstream output(argv[2],std::ios::binary);
    if(!input||!output)return 2;
    Batch batch;
    while(input.read((char*)batch.data(),sizeof(batch))){
        int32_t bins[4][11]{};
        for(int a=0;a<40;a++)
        for(int b=a+1;b<41;b++)
        for(int c=b+1;c<42;c++)
        for(int d=c+1;d<43;d++)
        for(int e=d+1;e<44;e++)
        for(int f=e+1;f<45;f++){
            U x=(1ULL<<a)|(1ULL<<b)|(1ULL<<c)|(1ULL<<d)|(1ULL<<e)|(1ULL<<f);
            int n=0,u=0,v=0,w=0;
            for(U m:batch){
                int h=__builtin_popcountll(x&m);
                n+=h>=3;u+=h>=4;v+=h>=5;w+=h==6;
            }
            bins[0][n]++;bins[1][u]++;bins[2][v]++;bins[3][w]++;
        }
        output.write((char*)bins,sizeof(bins));
    }
    output.close();return output?0:3;
}
