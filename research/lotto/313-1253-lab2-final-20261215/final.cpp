#include "models.hpp"
using Compact=array<uint8_t,28>;
struct Result{M game[10];int area;int span;};
static_assert(sizeof(Result)==88);
array<V,4> source;
void catalog(int r,Compact* rank){
    int scores[6][28]{};
    auto include=[&](int slot,int sig,int w,int t,int weight){
        for(int j=0;j<28;j++)scores[slot][orders[r-1][sig][w][t-3][j]]+=j*weight;
    };
    include(0,1,0,5,1);include(1,1,0,6,1);
    include(2,1,0,5,1);include(2,1,0,6,1);
    include(3,1,0,4,1);include(3,1,0,5,2);include(3,1,0,6,1);
    include(4,1,0,5,2);include(4,1,1,5,1);
    include(5,1,0,5,2);include(5,0,0,5,1);
    for(int base=0;base<6;base++){
        auto& v=rank[base];iota(v.begin(),v.end(),0);
        stable_sort(v.begin(),v.end(),[&](int i,int j){return scores[base][i]<scores[base][j];});
    }
}
int measure(M* g){
    int edges=0,tri=0,four=0;
    for(int i=0;i<10;i++)for(int j=0;j<i;j++){
        M a=g[i]&g[j];assert(bits(a)<2);
        if(!a)continue;
        edges++;
        for(int k=0;k<j;k++){
            M b=g[k]&g[i],c=g[k]&g[j];
            if(!b||!c||a==b)continue;
            ++tri;
            for(int l=0;l<k;l++){
                M d=g[l]&g[i],e=g[l]&g[j],f=g[l]&g[k];
                if(d&&e&&f&&bits(a|b|c|d|e|f)==6)++four;
            }
        }
    }
    return 1941300-400*45-3300*edges+64*tri-four;
}
void generate(const Bank& v,int r,M seed,Compact* rank,Result* out){
    array<ID,L> seq;iota(seq.begin(),seq.end(),0);
    Rng rng{seed^0x52454c4159535432ULL};
    for(int j=L-1;j>0;j--)swap(seq[j],seq[rng.roll(j+1)]);
    vector<ID> bucket[28];for(auto& t:bucket)t.reserve(700);
    auto group=groups15[r-1][1];
    for(int j:seq){
        int a=bits(v[j]&group[0]),b=bits(v[j]&group[1]);
        bucket[a*7-a*(a-1)/2+b].push_back(j);
    }
    constexpr int target[10]={0,0,0,1,1,2,2,3,3,3};
    for(int m=0;m<6;m++)for(int u=0;u<6;u++){
        Selection line{v};
        Result& res=out[m*6+u];
        for(int j=0;j<10;j++){
            int weight=(u==0||(u==2&&j<2)||(u==3&&j<4))?0:(u==4?2:u==5?6:32);
            int best=100000,id=-1;
            for(int b=0;b<28&&b<best;b++){
                for(int k:bucket[rank[m][b]]){
                    M x=v[k];
                    int cost=b+weight*(8*bits(x&line.twice)+abs(bits(x&line.seen)-target[j]));
                    if(cost<best&&line.valid(x)){
                        id=k;best=cost;if(cost==b)break;
                    }
                }
            }
            assert(id>=0);line.accept(id);res.game[j]=v[id];
        }
        res.area=measure(res.game);res.span=bits(line.seen);
    }
}
int main(int argc,char**argv){
    string work=argv[1];int panel=stoi(argv[2]);loadModel(work);
    string labels[]={"R5","R6","R9","R10"};
    for(int j=0;j<4;j++)source[j]=getpool(labels[j],work);
    int a=panel<=6?313:panel<=12?701:1001,b=panel<=6?700:panel<=12?1000:1253;
    for(int t=a;t<=b;t++){
        M seed=(0x4449524543543235ULL+M(panel)*0x1D2BA63ULL)^(M(t)*1000003);
        Rng rng{seed^0x52494e4731323030ULL};
        array<M,45> perm;
        for(int j=0;j<45;j++)perm[j]=M(1)<<j;
        for(int j=44;j>0;j--)swap(perm[j],perm[rng.roll(j+1)]);
        M lut[5][512]{};
        for(int j=0;j<5;j++)for(int v=1;v<512;v++)lut[j][v]=lut[j][v&(v-1)]|perm[9*j+low(v)];
        Compact rank[6];catalog(t,rank);
        for(int j=0;j<4;j++){
            Bank v;int n=0;
            for(M x:source[j])v[n++]=lut[0][x&511]|lut[1][(x>>9)&511]|lut[2][(x>>18)&511]|lut[3][(x>>27)&511]|lut[4][x>>36];
            Result out[36];generate(v,t,seed,rank,out);
            cout.write((char*)&out,sizeof(out));
        }
    }
    cout.flush();assert(cout);
}
