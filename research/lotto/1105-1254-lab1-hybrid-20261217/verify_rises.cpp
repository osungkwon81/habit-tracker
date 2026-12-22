#define main read_all
#include "audit.cpp"
#undef main
int main(){
    ios::sync_with_stdio(false);cin.tie(nullptr);
    for(int n=0;n<=45;n++){choose[n][0]=1;if(n)for(int k=1;k<=6;k++)choose[n][k]=choose[n-1][k-1]+choose[n-1][k];}
    Field hits(words);int checked=0,p,r,expect,prev=0;U m;
    while(cin>>p>>r>>expect){
        fill(hits.begin(),hits.end(),0);
        for(int i=0;i<10;i++){cin>>m;mark(hits,m);}
        int area=0;for(U bits:hits)area+=__builtin_popcountll(bits);
        assert(cin&&area==expect&&(r==1105||area>prev));prev=area;
        cout<<p<<','<<r<<','<<area<<'\n';checked++;
    }
    assert(checked==1446);
}
