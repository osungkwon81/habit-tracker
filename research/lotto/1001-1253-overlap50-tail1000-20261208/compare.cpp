#include <algorithm>
#include <array>
#include <cassert>
#include <cstdint>
#include <fstream>
#include <iostream>
#include <numeric>
#include <sstream>
#include <string>
#include <vector>

using Mask=uint64_t;
using Id=uint16_t;
using Initial=std::array<Id,160>;
using Middle=std::array<Id,48>;
using Final=std::array<Id,10>;
using Group=std::vector<Id>;
constexpr int quotas[]={4,8,12,16,20,24,32,40,48,64};
int choose[46][7],exposure[7],strides[10][161];
int bits(Mask m){return __builtin_popcountll(m);}
Mask mix(Mask x){
    x=(x^(x>>30))*0xBF58476D1CE4E5B9ULL;
    x=(x^(x>>27))*0x94D049BB133111EBULL;
    return x^(x>>31);
}
void tables(){
    for(int n=0;n<=45;n++){
        choose[n][0]=1;
        for(int k=1;k<=std::min(6,n);k++)choose[n][k]=choose[n-1][k-1]+choose[n-1][k];
    }
    for(int s=0;s<=6;s++){
        int total=0;
        for(int c=0;c<=s;c++)for(int l=0;l<=6-s;l++)for(int r=0;r<=6-s;r++){
            int rest=6-c-l-r;
            if(c+l>=3 && c+r>=3 && rest>=0)total+=choose[s][c]*choose[6-s][l]*choose[6-s][r]*choose[33+s][rest];
        }
        exposure[s]=total/32;
    }
    for(int i=0;i<10;i++)for(int size=1;size<=160;size++){
        int stride=15+3*i;
        while(std::gcd(stride,size)!=1)++stride;
        strides[i][size]=stride;
    }
}
Mask readBE(std::istream& in,int size){
    Mask v=0;
    for(int i=0;i<size;i++){int b=in.get();if(b==EOF)throw std::runtime_error("truncated input");v=(v<<8)|b;}
    return v;
}
struct Pool {
    std::array<Mask,12000> masks{},tie{};
    std::array<int,12000> bin{},jitter{},pairLoss{},quadLoss{};
    std::array<Mask,10> binOffset{};
    Mask seed,firstSeed,middleSeed;
    Initial baseline{},appFirst{};
    Middle appMiddle{};
    Final appFinal{};
    std::array<std::array<Group,5>,5> orders;
    std::array<int,160> headRepeat{};
    std::array<std::array<Initial,4>,10> heads;
    std::array<std::array<std::vector<int>,4>,10> holes;

    Pool(std::istream& in){
        seed=readBE(in,8);
        firstSeed=seed ^ (3ULL*0xDBF662A) ^ (10ULL*0x1D2BA63) ^ (10ULL*0x6216DBF3);
        middleSeed=firstSeed^(8ULL*0x41037BA);
        for(int i=0;i<10;i++)binOffset[i]=mix(middleSeed^(Mask(i+1)*0xC556BD39))>>13;
        std::vector<int> quad(choose[45][4]);
        std::vector<std::array<int,15>> keys(12000);
        for(int i=0;i<12000;i++){
            Mask m=masks[i]=readBE(in,8);
            assert(bits(m)==6 && m<(1ULL<<45));
            int sum=0,h=0,n[6],k=0;
            for(Mask a=m;a;a&=a-1){n[k++]=__builtin_ctzll(a);sum+=n[k-1]+1;}
            for(int a=0;a<3;a++)for(int b=a+1;b<4;b++)for(int c=b+1;c<5;c++)for(int d=c+1;d<6;d++){
                int key=n[a]+choose[n[b]][2]+choose[n[c]][3]+choose[n[d]][4];
                keys[i][h++]=key;++quad[key];
            }
            bin[i]=std::clamp((sum-52)/17,0,9);
            jitter[i]=mix(middleSeed^(38ULL*0x74FB9263)^m)%83;
            tie[i]=mix(seed^m^0x5441494CULL);
        }
        for(auto& x:appFirst)x=readBE(in,2);
        for(auto& x:appMiddle)x=readBE(in,2);
        for(auto& x:appFinal)x=readBE(in,2);
        for(int j=0;j<160;j++)baseline[j]=headPick(j,160);
        assert(baseline==appFirst && in.peek()==EOF);
        int pairs[45][45]{};
        for(Id idx:baseline)for(Mask a=masks[idx];a;a&=a-1)
            for(Mask b=a&(a-1);b;b&=b-1)++pairs[__builtin_ctzll(a)][__builtin_ctzll(b)];
        for(int i=0;i<12000;i++){
            for(Mask a=masks[i];a;a&=a-1)for(Mask b=a&(a-1);b;b&=b-1)
                pairLoss[i]+=pairs[__builtin_ctzll(a)][__builtin_ctzll(b)];
            for(int key:keys[i])quadLoss[i]+=quad[key];
        }
        std::iota(headRepeat.begin(),headRepeat.end(),0);
        std::stable_sort(headRepeat.begin(),headRepeat.end(),[&](int x,int y){return pairLoss[baseline[x]]>pairLoss[baseline[y]];});
        for(int scope=0;scope<5;scope++)fillScope(scope);
        for(int qi=0;qi<10;qi++)for(int h=0;h<4;h++){
            int q=quotas[qi];
            auto& vacant=holes[qi][h];
            for(int j=0;j<q;j++)vacant.push_back(h==1?160-q+j:h==2?headRepeat[j]:(2*j+1)*160/(2*q));
            std::sort(vacant.begin(),vacant.end());
            auto& head=heads[qi][h];head=baseline;
            if(h==3){int k=0;for(int j=0;j<160;j++)if(!std::binary_search(vacant.begin(),vacant.end(),j))head[j]=headPick(k++,160-q);}
        }
    }
    Id headPick(int j,int count)const{
        int first=j*3600/count,last=(j+1)*3600/count;
        return first+mix(firstSeed^Mask(j))%(last-first);
    }
    void fillScope(int s){
        auto& o=orders[s];auto& rank=o[0];
        for(int i=3600;i<12000;i++)if(s==0 || (s==1 && i<6000) || (s==2 && i>=6000 && i<9000)
            || (s==3 && i>=9000) || (s==4 && (i<7200 || i>=9600)))rank.push_back(i);
        o[1]=rank;
        std::sort(o[1].begin(),o[1].end(),[&](Id a,Id b){return tie[a]<tie[b];});
        for(int m=2;m<=3;m++){
            o[m]=o[1];const auto& loss=m==2?pairLoss:quadLoss;
            std::stable_sort(o[m].begin(),o[m].end(),[&](Id a,Id b){return loss[a]<loss[b];});
        }
        std::array<Group,10> buckets;
        for(Id i:o[1])buckets[bin[i]].push_back(i);
        int start=mix(seed^0x53554DULL)%10;
        for(int pass=0;o[4].size()<64;pass++)for(int j=0;j<10;j++){
            auto& g=buckets[(start+j)%10];if(pass<int(g.size()))o[4].push_back(g[pass]);
        }
    }
    Initial initial(int id) const{
        if(!id)return baseline;
        int v=id-1,h=v%4,method=(v/4)%5,scope=(v/20)%5,qi=v/100,q=quotas[qi];
        const auto& order=orders[scope][method];
        auto out=heads[qi][h];
        for(int j=0;j<q;j++){
            int pos=j;
            if(method==0 || method==2 || method==3){
                int width=method==0?int(order.size()):8*q;
                int lo=j*width/q,hi=(j+1)*width/q;
                pos=lo+mix(firstSeed ^ 0x4F55544552ULL ^ Mask(j))%(hi-lo);
            }
            out[holes[qi][h][j]]=order[pos];
        }
        return out;
    }
    Middle middle(const Initial& first) const{
        Id buckets[10][160];int sizes[10]{},offset[10]{};
        for(Id idx:first){int b=bin[idx];buckets[b][sizes[b]++]=idx;}
        for(int b=0;b<10;b++)if(sizes[b])offset[b]=binOffset[b]%sizes[b];
        Middle out;int k=0;
        for(int pass=0;;pass++)for(int slot=0;slot<10;slot++){
            int b=(slot+7)%10;if(pass>=sizes[b])continue;
            out[k++]=buckets[b][(offset[b]+pass*strides[b][sizes[b]])%sizes[b]];
            if(k==48)return out;
        }
    }
    Final final(const Middle& mid) const{
        int total[48]{},maximum[48]{},picks[10],noise[48];bool used[48]{};
        Mask games[48];
        for(int i=0;i<48;i++){games[i]=masks[mid[i]];noise[i]=jitter[mid[i]];}
        int weight[10][48];
        for(int s=0;s<10;s++){
            int next=24,score=1000000;
            if(s)for(int i=0;i<48;i++)if(!used[i]){
                int value=2*maximum[i]+total[i]/2+noise[i];
                if(value<score){score=value;next=i;}
            }
            picks[s]=next;used[next]=true;
            for(int i=0;i<48;i++){
                int w=weight[s][i]=i==next?0:exposure[bits(games[next]&games[i])];
                total[i]+=w;maximum[i]=std::max(maximum[i],w);
            }
        }
        int best=0,slot=-1,replacement=-1;
        for(int s=0;s<10;s++)for(int i=0;i<48;i++)if(!used[i]){
            int delta=total[i]-weight[s][i]-total[picks[s]];
            if(delta<best){best=delta;slot=s;replacement=i;}
        }
        if(slot>=0)picks[slot]=replacement;
        Final out;
        for(int i=0;i<10;i++)out[i]=mid[picks[i]];
        return out;
    }
};
template<size_t K> void writeCounts(std::ostream& out,const std::array<Id,K>& games,const std::array<uint8_t,12000>& grades){
    uint8_t tally[6]{};
    for(auto i:games)++tally[grades[i]];
    out.write(reinterpret_cast<const char*>(tally+1),5);
}
int main(int argc,char** argv){
    if(argc!=7)return 2;
    tables();std::string folder=argv[1];int p=std::stoi(argv[2]),first=std::stoi(argv[3]),last=std::stoi(argv[4]);
    std::vector<int> ids;
    if(std::string(argv[5])=="all"){ids.resize(1001);std::iota(ids.begin(),ids.end(),0);}
    else {std::istringstream list(argv[5]);std::string v;while(std::getline(list,v,','))ids.push_back(std::stoi(v));}
    assert(ids.front()==0);
    std::ifstream history(folder+"/draws.tsv");int round;
    std::ofstream out(argv[6],std::ios::binary);
    while(history>>round){
        Mask win=0;int n;
        for(int i=0;i<6;i++){history>>n;win|=1ULL<<(n-1);}history>>n;
        if(round<first || round>last)continue;
        Mask bonus=1ULL<<(n-1);
        std::ifstream in(folder+"/"+std::to_string(p)+"-"+std::to_string(round)+".bin",std::ios::binary);
        Pool pool(in);
        std::array<uint8_t,12000> grades{};
        for(int i=0;i<12000;i++){
            Mask m=pool.masks[i];int h=bits(m&win);
            grades[i]=h==6?1:h==5?(m&bonus?2:3):h==4?4:h==3?5:0;
        }
        for(int id:ids){
            auto a=pool.initial(id);auto b=pool.middle(a);auto c=pool.final(b);
            if(id==0)assert(a==pool.appFirst && b==pool.appMiddle && c==pool.appFinal);
            if(round==first || round==last){
                auto sorted=a;std::sort(sorted.begin(),sorted.end());
                assert(std::adjacent_find(sorted.begin(),sorted.end())==sorted.end());
                if(id)assert(std::count_if(a.begin(),a.end(),[](Id i){return i>=3600;})==quotas[(id-1)/100]);
            }
            writeCounts(out,a,grades);writeCounts(out,b,grades);writeCounts(out,c,grades);
            for(Id idx:c){out.put(idx&255);out.put(idx>>8);}
        }
    }
    out.close();return out?0:2;
}
