#include "../1105-1254-lab1-l7273-20261218/increment.hpp"
struct SelectedForAudit {
    array<U,20> fixed;
    U draw,bonus;
    int anchor,n;
};
static_assert(sizeof(SelectedForAudit)==184);
int main(){
    int tests=0;
    for(int r=0;r<150;r++){
        SelectedForAudit x;assert(cin.read((char*)&x,sizeof(x)));
        assert(x.n>=1&&x.n<=298&&bits(x.draw)==6&&bits(x.bonus)==1&&!(x.draw&x.bonus));
        Avoid base;base.attach(x.fixed);
        for(int i=0;i<x.n;i++){
            Game g;assert(cin.read((char*)&g,sizeof(g)));
            Avoid own,combined=base;
            int j=x.anchor,k=0;
            array<uint8_t,5> ranked{};
            for(U m:g.g){
                int hits=bits(x.draw&m);
                if(hits>=3)ranked[hits==6?4:(hits==5?(m&x.bonus?3:2):hits-3)]++;
                k+=own.gain(m);own.add(m);
                j+=combined.gain(m);combined.add(m);
            }
            assert(k==g.v.a&&j==g.v.j);
            cout.write((char*)ranked.data(),5);
            ++tests;
        }
    }
    assert(cin.peek()==EOF&&cout&&tests>0);
}
