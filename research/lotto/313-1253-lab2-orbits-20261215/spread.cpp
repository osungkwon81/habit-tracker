#include "models.hpp"
struct TicketBlock {M values[10];};
using Rows=array<array<TicketBlock,8>,groups>;
constexpr int tests[8][3]={{1,0,0},{1,0,1},{1,0,2},{1,0,3},{0,0,0},{0,0,1},{1,1,0},{2,1,1}};
constexpr int wanted[10]={0,0,0,1,1,2,2,3,3,3};
void spread(const Input& src,const Bank& v,array<TicketBlock,8>& target){
    array<ID,L> order;iota(order.begin(),order.end(),0);
    Rng r{src.seed^0x52454c4159535432ULL};
    for(int j=L-1;j>0;j--)swap(order[j],order[r.roll(j+1)]);
    for(int s=0;s<3;s++){
        vector<ID> buckets[28];for(auto& b:buckets)b.reserve(640);
        M g1=groups15[src.round-1][s][0],g2=groups15[src.round-1][s][1];
        for(ID i:order){
            int a=bits(v[i]&g1),b=bits(v[i]&g2);
            buckets[7*a-a*(a-1)/2+b].push_back(i);
        }
        for(int k=0;k<8;k++)if(tests[k][0]==s){
            auto priorities=orders[src.round-1][s][tests[k][1]][tests[k][2]];
            Selection chosen{v};
            for(int j=0;j<10;j++){
                int best=1024,ix=-1;
                for(int t=0;t<28&&best;t++){
                    for(int id:buckets[priorities[t]]){
                        M x=v[id];
                        int cost=8*bits(x&chosen.twice)+abs(bits(x&chosen.seen)-wanted[j]);
                        if(cost<best&&chosen.valid(x)){
                            best=cost;ix=id;
                            if(!best)break;
                        }
                    }
                }
                assert(ix>=0);chosen.accept(ix);
                target[k].values[j]=v[ix];
            }
        }
    }
}
int main(int argc,char**argv){
    string work=argv[1],tag=argv[2];loadModel(work);initBank(work);
    ifstream f(work+"/../raw-"+tag+".dat",ios::binary);
    ofstream out(work+"/wide-"+tag+".bin",ios::binary);
    auto pool=make_unique<Suite>();Rows rows;Input src;
    while(f.read((char*)&src,108452)){
        populate(*pool,src);
        for(int u=0;u<groups;u++)spread(src,(*pool)[u],rows[u]);
        out.write((char*)&rows,sizeof(rows));
    }
    out.close();assert(out&&f.eof());
}
