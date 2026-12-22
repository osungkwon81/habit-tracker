#include <cassert>
#include <array>
#include <fstream>
#include <iostream>
#include <string>
using M=uint64_t;
long exact(std::array<M,10> g){
    long n=0;
    for(M x=63;x<(M(1)<<45);){
        for(M v:g)if(__builtin_popcountll(x&v)>=3){n++;break;}
        M a=x&-x,z=x+a;x=z|(((x^z)>>2)/a);
    }
    return n;
}
int main(int argc,char**argv){
    for(int p:{1,13,37,73}){
        std::ifstream f(std::string(argv[1])+"/check-"+std::to_string(p)+".bin",std::ios::binary);
        for(int k=0;k<144;k++){
            std::array<M,10> g;
            assert(f.read((char*)g.data(),80));
            if(p==13||k%12==1||k%12==6)std::cout<<p<<' '<<k<<' '<<exact(g)<<'\n';
        }
        assert(f.peek()==EOF);
    }
}
