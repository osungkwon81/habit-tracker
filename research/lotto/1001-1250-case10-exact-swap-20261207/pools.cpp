#include "inputs.hpp"
#include <fstream>
int main(int argc,char**argv) {
    if(argc!=2) return 2;
    std::ofstream output(argv[1],std::ios::binary);
    std::ios::sync_with_stdio(false);
    int draw;
    Mask seed;
    while(std::cin>>draw>>seed) {
        std::vector<third::Panel> panels;
        for(int width:{15,12,18,21,24,15,15}) {
            Mask m; if(!(std::cin>>m)||count(m)!=width||m>>45) return 2;
            panels.emplace_back(m);
        }
        Pool past(312);
        for(auto& m:past) m=read_mask();
        auto raw=hybrid::source(panels,past,seed).pool10;
        if(raw.size()!=12000) return 2;
        output.write(reinterpret_cast<const char*>(raw.data()),raw.size()*sizeof(Mask));
        std::cout<<draw<<' '<<hash(raw)<<'\n';
    }
    output.close();
    return output && std::cin.eof()?0:2;
}
