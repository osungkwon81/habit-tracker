#define main archived_main
#include "../1001-1250-case10-exact-swap-20261207/optimizer.cpp"
#undef main
#include <cstring>
struct Row{unsigned short picks[10];int before,after,slot;};
static_assert(sizeof(Row)==32);
int main(int argc,char**argv){
    if(argc!=6)return 2;
    tables();int rows=std::stoi(argv[4]),cases=std::stoi(argv[5]);
    std::ifstream raw(argv[1],std::ios::binary),start(argv[2],std::ios::binary);
    std::ofstream out(argv[3],std::ios::binary);
    std::vector<Mask> source(12000);
    for(int i=0;i<rows;i++){
        raw.seekg(108452LL*i+16);
        assert(raw.read((char*)source.data(),source.size()*8));
        for(int j=0;j<cases;j++){
            Row x{};Set games;
            assert(start.read((char*)x.picks,20));
            for(int k=0;k<10;k++)games[k]=source.at(x.picks[k]);
            Layout initial(games);x.before=initial.covered;
            auto mv=bestMove(initial,source);x.slot=-1;
            if(mv.bound>0){
                games[mv.slot]=source[mv.index];x.slot=mv.slot;x.picks[mv.slot]=mv.index;
            }
            x.after=Layout(games).covered;
            assert(x.after==x.before+mv.bound&&x.after>=x.before);
            out.write((char*)&x,sizeof(x));
        }
    }
    assert(start.peek()==EOF);out.close();assert(out);
}
