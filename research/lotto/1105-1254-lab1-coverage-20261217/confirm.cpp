#include "common.hpp"
// Directly list all C(45,6) main-number outcomes in independent six nested loops.
int main(){
    for(int panel:{2101,2136,2171}){
        string s=to_string(panel);
        auto x=fixed(panel);ifstream c("chosen/"+s+".bin",ios::binary),ex("fit/"+s+".bin",ios::binary),area("area/"+s+".dat",ios::binary);
        for(int t:{0,49,50,99,100,149}){
            array<int,145> expected{};
            area.seekg(t*141*4);
            assert(area.read((char*)expected.data(),141*4));
            const int dv=3+4*8+6;
            array<Ten,3> g;g[0]=x[t].old;
            c.seekg((t*67+dv-3)*80);
            assert(c.read((char*)&g[1],80));
            ex.seekg(t*176);
            assert(ex.read((char*)&g[2],80));
            assert(ex.read((char*)&expected[141],8));
            int count[3]{},total[3]{},base=0,n=0;
            auto win=[](const auto& tickets,U result){
                for(U m:tickets)if(bits(m&result)>=3)return true;
                return false;
            };
            for(U a=1;a<(U(1)<<40);a<<=1)
            for(U b=2*a;b<(U(1)<<41);b<<=1)
            for(U d=2*b;d<(U(1)<<42);d<<=1)
            for(U e=2*d;e<(U(1)<<43);e<<=1)
            for(U f=2*e;f<(U(1)<<44);f<<=1)
            for(U h=2*f;h<(U(1)<<45);h<<=1){
                U result=a|b|d|e|f|h;
                bool fixedHit=win(x[t].anchor,result);base+=fixedHit;++n;
                for(int j=0;j<3;j++){bool hit=win(g[j],result);count[j]+=hit;total[j]+=(hit||fixedHit);}
            }
            assert(n==ALL&&expected[0]==base);
            cout<<s<<','<<t+1105<<','<<n<<','<<base;
            int ids[]={2,dv,70};
            for(int j=0;j<3;j++){
                assert(expected[1+2*ids[j]]==count[j]&&expected[2+2*ids[j]]==total[j]);
                cout<<','<<count[j]<<','<<total[j];
            }
            cout<<endl;
        }
    }
}
