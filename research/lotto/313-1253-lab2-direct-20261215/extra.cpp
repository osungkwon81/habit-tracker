#include "area.hpp"
int main(int argc,char**argv){
    assert(argc==5);tables();int n=std::stoi(argv[4]);
    std::ifstream raw(argv[1],std::ios::binary),records(argv[2],std::ios::binary);
    std::ofstream out(argv[3],std::ios::binary);
    Input in;
    while(raw.read((char*)&in,inputSize)){
        for(int j=0;j<n;j++){
            Picks ten;assert(records.read((char*)&ten,sizeof(ten)));
            Set games;
            for(int k=0;k<10;k++)games[k]=in.game[ten[k]];
            auto area=countExactly(games);
            out.write((char*)&area,sizeof(area));
        }
    }
    assert(records.peek()==EOF);out.close();assert(out);return 0;
}
