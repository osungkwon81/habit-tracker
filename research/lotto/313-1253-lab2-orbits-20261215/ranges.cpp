#include "area.hpp"
int main(int argc,char**argv){
    tables();
    std::string work=argv[1],tag;
    while(std::cin>>tag){
        std::ifstream tickets(work+"/screen-"+tag+".bin",std::ios::binary);
        std::ofstream areas(work+"/span-"+tag+".bin",std::ios::binary);
        Set g;
        while(tickets.read((char*)g.data(),80)){
            auto a=countExactly(g);
            areas.write((char*)&a,sizeof(a));
        }
        areas.close();assert(areas&&tickets.eof());
    }
}
