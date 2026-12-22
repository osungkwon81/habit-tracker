#include <cmath>
#include <cstring>
#include <numeric>
#include <tuple>
#include <set>
#define main archived_main
#include "../1001-1250-case10-exact-swap-20261207/optimizer.cpp"
#undef main

using Group=std::vector<int>;
constexpr int N=12000;
struct Stream {
    Mask state;
    Mask next(){
        Mask z=(state+=0x9E3779B97F4A7C15ULL);
        z=(z^(z>>30))*0xBF58476D1CE4E5B9ULL;
        z=(z^(z>>27))*0x94D049BB133111EBULL;
        return z^(z>>31);
    }
    int below(Mask size) {
        Mask x; do{x=next();}while(x<(-size)%size);
        return x%size;
    }
};
struct Game{
    Mask m;
    double total,data,pattern,spread,gap;
};
static_assert(sizeof(Game)==48 && sizeof(int)==4);
struct Counts {
    int triple[14190]{},pair[990]{};
    std::pair<int,int> inspect(Mask m,bool add){
        int n[6],count=0,cost=0,fresh=0;
        while(m){n[count++]=__builtin_ctzll(m);m&=m-1;}
        for(int k=1;k<6;k++)for(int j=0;j<k;j++){
            int idx=n[j]+choose[n[k]][2];cost+=pair[idx];
            if(add)pair[idx]++;
            for(int i=0;i<j;i++){
                int index=n[i]+choose[n[j]][2]+choose[n[k]][3];
                fresh+=triple[index]==0;
                if(add)triple[index]++;
            }
        }
        return {fresh,-cost};
    }
};
struct Round {
    std::vector<Game> data=std::vector<Game>(N);
    Mask seed,focus;
    Set base,automatic;
    Group indices;
    static Mask read64(std::istream& in){
        Mask v;in.read(reinterpret_cast<char*>(&v),8);return __builtin_bswap64(v);
    }
    explicit Round(const std::string& path) {
        std::ifstream in(path,std::ios::binary);
        if(!in)throw std::runtime_error("Missing pool: "+path);
        seed=read64(in);in.seekg(64,std::ios::cur);
        for(auto& m:base)m=read64(in);
        in.seekg(80,std::ios::cur);
        for(auto& m:automatic)m=read64(in);
        focus=read64(in);assert(bits(focus)==15);
        in.read(reinterpret_cast<char*>(data.data()),N*sizeof(Game));
        assert(in);
        for(auto& g:data){
            auto bytes=reinterpret_cast<unsigned char*>(&g);
            for(int i=0;i<48;i+=8)std::reverse(bytes+i,bytes+i+8);
            assert(g.m<=full && bits(g.m)==6 && g.total>=0 && g.total<=100);
        }
        indices.resize(N);std::iota(indices.begin(),indices.end(),0);
    }
    Group order(int id)const {
        Group out=indices;
        if(id==0)return out;
        std::vector<double> score(N,0.);
        if(id==7){
            auto rank=[&](double Game::*value){
                Group byValue=indices;
                std::sort(byValue.begin(),byValue.end(),[&](int i,int j){return data[i].*value<data[j].*value;});
                for(int i=0,j;i<N;i=j){
                    j=i+1;
                    while(j<N && data[byValue[j]].*value==data[byValue[i]].*value)++j;
                    for(int k=i;k<j;k++)score[byValue[k]]+=i+j;
                }
            };
            rank(&Game::data);rank(&Game::pattern);rank(&Game::spread);
        }else{
            for(int i=0;i<N;i++){
                const auto& g=data[i];double s=g.total;
                switch(id){
                    case 1:s+=.20*g.data-.15*g.pattern-.05*g.spread;break;
                    case 2:s+=-.20*g.data+.20*g.pattern;break;
                    case 3:s+=-.15*g.data-.15*g.pattern+.30*g.spread;break;
                    case 4:s-=g.gap;break;
                    case 5:s-=.5*g.gap;break;
                    case 6:s+=-.30*g.data+.05*g.pattern+.25*g.spread;break;
                }
                score[i]=s;
            }
        }
        std::sort(out.begin(),out.end(),[&](int a,int b){return score[a]==score[b]?a<b:score[a]>score[b];});
        return out;
    }
    Group shortlist(const Group& order,int mode)const {
        constexpr int widths[]={260,520,1300,3000};
        if(mode<4)return Group(order.begin(),order.begin()+widths[mode]);
        Group out;
        if(mode==4){
            out.assign(order.begin(),order.begin()+160);
            Stream rng{seed^0x525342414E44ULL};
            for(auto [first,width,quota]:{std::tuple{160,1040,60},std::tuple{1200,10800,40}}){
                for(int i=0;i<quota;i++){
                    int a=i*width/quota,b=(i+1)*width/quota;
                    out.push_back(order[first+a+rng.below(b-a)]);
                }
            }
        }else{
            Counts counts;
            Stream rng{seed^0x537472617461ULL^1ULL};
            for(auto [first,width,quota]:{std::tuple{0,3600,96},std::tuple{3600,8400,64}}){
                for(int slot=0;slot<quota;slot++){
                    int lo=first+slot*width/quota,hi=first+(slot+1)*width/quota;
                    int sampled[16],best=-1;
                    std::pair<int,int> gain{-1,0};
                    for(int t=0;t<16;t++){
                        int pos;
                        do{pos=lo+rng.below(hi-lo);}while(std::find(sampled,sampled+t,pos)!=sampled+t);
                        sampled[t]=pos;
                        const auto g=counts.inspect(data[order[pos]].m,false);
                        if(g>gain){gain=g;best=order[pos];}
                    }
                    counts.inspect(data[best].m,true);
                    out.push_back(best);
                }
            }
        }
        return out;
    }
    int cost(int i,int j)const{return pairs[bits(data[i].m&data[j].m)];}
    int sumCost(const Ten& t)const{
        int total=0;
        for(int i=0;i<10;i++)for(int j=0;j<i;j++)total+=cost(t[i],t[j]);
        return total;
    }
    Ten pick(const Group& group,int mode,int start=0,int prefix=0)const{
        int n=group.size();
        std::vector<int> sum(n),worst(n),reuse(n);
        Ten picks{};
        for(int k=0;k<10;k++){
            int lo=mode==3?k*n/10:0,hi=mode==3?(k+1)*n/10:n;
            if(k<prefix)hi=260;
            int best=-1;
            std::tuple<int,int,int> value;
            if(k==0 && mode==0)best=start;
            else for(int i=lo;i<hi;i++){
                if(sum[i]<0)continue;
                int first=mode==1?worst[i]:mode==4?reuse[i]:0;
                int last=mode==7?std::abs(bits(data[group[i]].m&focus)-2):0;
                auto trial=std::make_tuple(first,sum[i],last);
                if(best<0 || trial<value){best=i;value=trial;}
            }
            assert(best>=0);sum[best]=-1;
            int next=picks[k]=group[best];
            if(k==9)break;
            for(int i=0;i<n;i++)if(sum[i]>=0){
                int shared=bits(data[group[i]].m&data[next].m);
                sum[i]+=pairs[shared]*((mode==2 && k<5)?2:1);
                if(mode==1)worst[i]=std::max(worst[i],shared);
                if(mode==4)reuse[i]+=shared;
            }
        }
        return picks;
    }
    Ten repair(Ten picks,const Group& group,int fixed,int limit)const{
        for(int pass=0;pass<limit;pass++){
            Ten burden{};
            for(int i=fixed;i<10;i++)for(int j=0;j<10;j++)if(i!=j)burden[i]+=cost(picks[i],picks[j]);
            int delta=0,slot=-1,enter=-1;
            for(int x:group){
                if(std::find(picks.begin(),picks.end(),x)!=picks.end())continue;
                int sum=0;Ten loss;
                for(int k=0;k<10;k++){loss[k]=cost(x,picks[k]);sum+=loss[k];}
                for(int k=fixed;k<10;k++){
                    int d=sum-loss[k]-burden[k];
                    if(d<delta){delta=d;slot=k;enter=x;}
                }
            }
            if(slot<0)break;
            picks[slot]=enter;
        }
        return picks;
    }
    Ten randomTen(int n,Mask salt)const{
        Stream rng{seed^salt};Ten t{};
        for(int i=0;i<10;i++){
            int j;do{j=rng.below(n);}while(std::find(t.begin(),t.begin()+i,j)!=t.begin()+i);
            t[i]=j;
        }
        return t;
    }
    Ten select(int id,const Group& group)const{
        if(id==384)return repair(pick(indices,0,0,5),indices,5,3);
        if(id==385)return randomTen(N,0x52414E443132ULL);
        if(id==386)return randomTen(260,0x52414E443236ULL);
        if(id==387)return pick(indices,0);
        int mode=id%8;
        if(mode==6)return repair(pick(group,0),group,0,100);
        if(mode!=5)return pick(group,mode);
        auto best=pick(group,0);
        int score=sumCost(best);
        for(int i:{3,11,31}){
            auto trial=pick(group,0,i);
            int s=sumCost(trial);
            if(s<score){best=trial;score=s;}
        }
        return best;
    }
};

int main(int argc,char** argv){
    if(argc!=7)return 2;
    tables();
    int p=std::stoi(argv[2]),a=std::stoi(argv[3]),b=std::stoi(argv[4]);
    std::vector<int> ids;
    if(std::string(argv[5])=="all"){ids.resize(389);std::iota(ids.begin(),ids.end(),0);}
    else{
        std::string token;std::istringstream list(argv[5]);
        while(std::getline(list,token,','))ids.push_back(std::stoi(token));
    }
    std::ofstream out(argv[6],std::ios::binary);
    for(int r=a;r<=b;r++){
        Round pool(std::string(argv[1])+"/"+std::to_string(p)+"-"+std::to_string(r)+".bin");
        Group order,group;int prevRank=-1,prevGroup=-1;
        for(int id:ids){
            if(id<384){
                int rank=id/48,slice=id/8%6;
                if(rank!=prevRank){order=pool.order(rank);prevRank=rank;prevGroup=-1;}
                if(slice!=prevGroup){group=pool.shortlist(order,slice);prevGroup=slice;}
            }
            Set games;
            if(id==388)games=pool.automatic;
            else{
                Ten picks=pool.select(id,group);
                for(int i=0;i<10;i++)games[i]=pool.data[picks[i]].m;
            }
            if(id==0)assert(games==pool.base);
            if(id==384)assert(std::equal(games.begin(),games.begin()+5,pool.base.begin()));
            Set copy=games;
            std::sort(copy.begin(),copy.end());
            assert(std::adjacent_find(copy.begin(),copy.end())==copy.end());
            int32_t numerator=(std::string(argv[5])=="all")?0:Layout(games).covered;
            if(r==1001 && p==2 && (id==0 || id==384 || id==388))assert(exhaustive(games)==numerator);
            out.write(reinterpret_cast<const char*>(games.data()),80);
            out.write(reinterpret_cast<const char*>(&numerator),4);
        }
    }
    out.close();return out?0:2;
}
