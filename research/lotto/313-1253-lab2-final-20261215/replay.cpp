#include "spread.hpp"
int main(int argc,char**argv){
    string work=argv[1];loadModel(work);
    auto bank=getpool("R5",work);
    Input src{};
    while(cin>>src.panel>>src.round){
        src.seed=(0x4449524543543235ULL+M(src.panel)*0x1D2BA63ULL)^(M(src.round)*1000003);
        Rng rng{src.seed^0x52494e4731323030ULL};
        array<M,45> perm;
        for(int j=0;j<45;j++)perm[j]=M(1)<<j;
        for(int j=44;j>0;j--)swap(perm[j],perm[rng.roll(j+1)]);
        Bank raw{};
        for(int j=0;j<12000;j++)for(M x=bank[j];x;x&=x-1)raw[j]|=perm[low(x)];
        array<TicketBlock,8> out;
        spread(src,raw,out);
        for(M x:out[2].values)cout<<x<<' ';
        cout<<'\n';
    }
}
