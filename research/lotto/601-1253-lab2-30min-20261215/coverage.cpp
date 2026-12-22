#include "frozen.hpp"
int main(int argc,char** argv){
    assert(argc>5);
    std::ifstream raw(argv[1],std::ios::binary),ix(argv[2],std::ios::binary);
    std::ofstream out(argv[3],std::ios::binary);
    Input in;Output selection;
    tables();
    int checked=0;
    while(raw.read(reinterpret_cast<char*>(&in),inputBytes)){
        assert(ix.read(reinterpret_cast<char*>(&selection),sizeof(selection)));
        for(int i=4;i<argc;i++){
            int id=std::stoi(argv[i]);Set games{};
            for(int j=0;j<10;j++)games[j]=in.game[selection.last[id][j]];
            int area=Layout(games).covered;
            if(in.round==1001 && in.panel==9){assert(area==exhaustive(games));checked++;}
            out.write((char*)&area,4);
        }
    }
    assert(!raw.bad()&&ix.peek()==EOF);out.close();assert(out);
    if(checked)std::cerr<<"verified "<<checked<<" against all 8145060 draws\n";
    return 0;
}
