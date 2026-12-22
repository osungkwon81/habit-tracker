#include "parent.hpp"
struct Record{Ten g;int own,both,extra,four,three,flag;};
int main(){
    init(); Spec s;ifstream cfg("base/case.txt");for(auto& x:s)assert(cfg>>x);
    ifstream c("base/C.bin",ios::binary),a("base/R5.bin",ios::binary);
    for(int j=0;j<3;++j){
        auto frames=load(j);string path="data/c"+to_string(j)+".bin";
        assert(!filesystem::exists(path));ofstream out(path+".tmp",ios::binary);
        int common=0,overflow=0,check=0;
        for(int i=0;i<frames.size();i++){
            auto& f=frames[i];Scene scene(f,false);Ten g{};
            if(j==2){
                Record b,r;assert(c.read((char*)&b,sizeof b)&&a.read((char*)&r,sizeof r));
                assert(r.g==f.second&&!b.flag&&!r.flag);g=b.g;
            }
            if(j<2||i%137==0){
                auto b=Complement(scene,s).run();assert(!b.backup);
                if(j==2)assert(b.games==g);
                g=b.games;++check;
            }
            assert(validPack(bundle(f,g))&&validPack(bundle(f,f.second)));
            for(int m=0;m<10;m++){
                common+=hasTicket(g,f.second[m]);
                for(int n=0;n<m;n++)overflow+=(bits(g[m]&g[n])>1||bits(f.second[m]&f.second[n])>1);
            }
            emit(out,g);
        }
        out.close();assert(out&&overflow==0);filesystem::rename(path+".tmp",path);
        cout<<j<<" rows="<<frames.size()<<" equal="<<common<<" overflow="<<overflow<<" reproduced="<<check<<endl;
    }
    assert(c.peek()==EOF&&a.peek()==EOF);
}
