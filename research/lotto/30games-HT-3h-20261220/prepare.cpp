#include "pairs.hpp"
int main(){
    setup();Spec s;
    ifstream conf("base/t27.txt");for(int& u:s)conf>>u;assert(conf);
    ifstream saved("base/T27.raw",ios::binary);assert(saved);
    for(int id=0;id<3;id++){
        string name="data/pairs"+to_string(id)+".bin";assert(!filesystem::exists(name));
        ofstream out(name+".part",ios::binary);assert(out);
        long long n=0,gap[3]{},cert=0;
        vector<array<int,3>> seq={{655,3321,1},{805,3341,6},{955,2001,16},{1106,2101,100},{1106,3001,10}};
        for(int j=id;j<=(id==2?4:id);j++){
            auto [t,p,c]=seq[j];
            for(int a=p;a<p+c;a++){
                ifstream src("../30games-HD-2h-20261220/data/"+to_string(a)+".sample",ios::binary);
                for(int u=0;u<150;u++){
                    BatchHD z{};assert(src.read((char*)&z.b,sizeof(RowHD)));
                    auto& b=z.b;auto& row=b.orig.row;
                    assert(row.t==u+t&&row.p==a&&row.seed==experimentSeed(a,u+t));
                    PairHT v{b.orig,b.h27,{}};
                    if(id==2){
                        int status,speed;
                        assert(saved.read((char*)&v.t.g,sizeof(Pack))&&saved.read((char*)&v.t.area,sizeof(Totals)));
                        assert(saved.read((char*)&status,4)&&saved.read((char*)&speed,4)&&!speed);
                    }
                    if(id!=2||u==a%150){
                        auto fresh=buildHD(z,27,s,true).h;
                        if(id!=2)v.t=fresh;
                        else assert(fresh.g==v.t.g&&fresh.area==v.t.area);
                        ++cert;
                    }
                    assert(fits(v,v.h)&&fits(v,v.t));
                    if(u==a%150)assert(cover(v.h.g)==v.h.area&&cover(v.t.g)==v.t.area);
                    gap[0]+=7050-v.h.area[2];gap[1]+=7050-v.t.area[2];gap[2]+=7050-parentHT(v,0).area[2];
                    emit(out,v);++n;
                }
                assert(src.peek()==EOF);
            }
        }
        out.close();assert(out);filesystem::rename(name+".part",name);
        cout<<id<<" "<<n<<" "<<cert<<" "<<gap[0]<<" "<<gap[1]<<" "<<gap[2]<<endl;
    }
    assert(saved.peek()==EOF);
}
