#include "old_first160.hpp"
#include <tuple>
#include <unordered_map>
namespace fair {
#define main archived_optimizer_main
#include "../1001-1250-case10-exact-swap-20261207/optimizer.cpp"
#undef main
}
using Choice=std::array<uint8_t,10>;
using Methods=std::array<Choice,7>;
constexpr int Simulations=6144;

struct Slate {
    std::vector<Mask> games;
    std::array<int,48> rank{};
    int joint[48][48]{};
    std::array<std::array<uint64_t,3>,48> recent{};

    Slate(const Pool& pool,const Middle& middle,const std::vector<Mask>& history){
        for(int i=0;i<48;i++){
            rank[i]=middle[i];games.push_back(pool.masks[middle[i]]);
            for(int k=0;k<156;k++)
                if(bits(games[i]&history[history.size()-1-k])>=3)recent[i][k/64]|=Mask(1)<<(k%64);
            for(int j=0;j<i;j++)joint[i][j]=joint[j][i]=fair::pairs[bits(games[i]&games[j])];
        }
    }
    fair::Set masks(const Choice& c)const{
        fair::Set s;for(int k=0;k<10;k++)s[k]=games[c[k]];return s;
    }
    int cost(int x,const Choice& c,int size,int skip=-1)const{
        int sum=0;for(int i=0;i<size;i++)if(i!=skip)sum+=joint[x][c[i]];return sum;
    }
    int seen(const Choice& picks,int n)const{
        std::array<Mask,3> h{};
        for(int j=0;j<n;j++)for(int k=0;k<3;k++)h[k]|=recent[picks[j]][k];
        return bits(h[0])+bits(h[1])+bits(h[2]);
    }
    Choice refine(Choice c)const{
        int expected=-1;
        for(;;){
            fair::Layout layout(masks(c));
            assert(expected<0 || layout.covered==expected);
            auto m=fair::bestMove(layout,games);
            if(!m.bound)return c;
            c[m.slot]=m.index;
            expected=layout.covered+m.bound;
        }
    }
    Choice greedy(bool stratify)const{
        std::array<int,48> order;
        std::iota(order.begin(),order.end(),0);
        if(stratify)std::sort(order.begin(),order.end(),[&](int i,int j){return rank[i]<rank[j];});
        Choice c{};
        for(int j=0;j<10;j++){
            int lo=stratify?48*j/10:0,hi=stratify?48*(j+1)/10:48;
            std::pair<int,int> best{-1,-10000000};
            for(int pos=lo;pos<hi;pos++){
                int i=order[pos];
                if(std::find(c.begin(),c.begin()+j,i)!=c.begin()+j)continue;
                auto trial=c;trial[j]=i;
                std::pair<int,int> score{stratify?0:seen(trial,j+1),-cost(i,c,j)};
                if(score>best){best=score;c[j]=i;}
            }
        }
        return c;
    }
    Choice hybrid(const Choice& c)const{
        int score=seen(c,10),base=fair::Layout(masks(c)).covered;
        struct Swap{int gain,delta,slot,x;};
        std::vector<Swap> moves;
        for(int i=0;i<48;i++)if(std::find(c.begin(),c.end(),i)==c.end()){
            for(int k=0;k<10;k++){
                auto trial=c;trial[k]=i;int gain=seen(trial,10)-score;
                if(gain>0)moves.push_back({gain,cost(i,c,10,k)-cost(c[k],c,10,k),k,i});
            }
        }
        std::sort(moves.begin(),moves.end(),[](const Swap& a,const Swap& b){
            return std::make_tuple(-a.gain,a.delta,a.slot,a.x)<std::make_tuple(-b.gain,b.delta,b.slot,b.x);
        });
        auto best=c;std::pair<int,int> chosen{0,base};
        for(int j=0;j<std::min(int(moves.size()),12);j++){
            auto m=moves[j];auto trial=c;trial[m.slot]=m.x;
            int cover=fair::Layout(masks(trial)).covered;
            std::pair<int,int> value{m.gain,cover};
            if((base-cover)*2000LL<=fair::D && value>chosen){best=trial;chosen=value;}
        }
        return best;
    }
    Choice isolated(Mask seed)const{
        Random rng{seed^0x53494E474C4532ULL};
        std::array<std::array<Mask,6>,48> inside;
        std::array<std::array<Mask,39>,48> outside;
        for(int i=0;i<48;i++){
            int a=0,b=0;
            for(int j=0;j<45;j++){Mask v=Mask(1)<<j;if(games[i]&v)inside[i][a++]=v;else outside[i][b++]=v;}
        }
        int counts[48]{},pair[48][48]{},cum[7]{};
        for(int h=3;h<=6;h++)cum[h]=cum[h-1]+choose[6][h]*choose[39][6-h];
        assert(cum[6]==fair::one);
        for(int k=0;k<Simulations;k++){
            int anchor=rng.below(48),v=rng.below(cum[6]),h=3;
            while(v>=cum[h])++h;
            Mask draw=0;
            while(bits(draw)<h)draw|=inside[anchor][rng.below(6)];
            while(bits(draw)<6)draw|=outside[anchor][rng.below(39)];
            int other=-1;bool many=false;
            for(int i=0;i<48;i++)if(i!=anchor && bits(games[i]&draw)>=3){
                if(other>=0){many=true;break;}other=i;
            }
            if(many)continue;
            if(other<0)counts[anchor]+=2;
            else{++counts[anchor];++counts[other];++pair[anchor][other];++pair[other][anchor];}
        }
        Choice c{};bool used[48]{};
        for(int k=0;k<10;k++){
            std::pair<int,int> best{-1,-10000000};int next=-1;
            for(int i=0;i<48;i++)if(!used[i]){
                std::pair<int,int> v{counts[i],-cost(i,c,k)};
                if(v>best){best=v;next=i;}
            }
            c[k]=next;used[next]=true;
            for(int i=0;i<48;i++)counts[i]-=pair[i][next];
        }
        return c;
    }
};

template<typename T>void write(std::ofstream& out,const T& obj){
    out.write(reinterpret_cast<const char*>(&obj),sizeof(obj));
}
int main(int argc,char** argv){
    if(argc!=6)return 2;
    tables();fair::tables();
    std::string folder=argv[1],panel=argv[2];int p=std::stoi(argv[5]);
    std::ifstream draws(argv[3]);std::ofstream out(argv[4],std::ios::binary);
    std::vector<Mask> past;int r,n,done=0;
    while(draws>>r){
        Mask win=0;for(int k=0;k<6;k++){draws>>n;win|=Mask(1)<<(n-1);}draws>>n;
        if(r>=1001){
            std::ifstream raw(folder+"/"+panel+"-"+std::to_string(r)+".bin",std::ios::binary);
            Pool pool(raw);Arms arms;
            // C5 depends on the drawStrata triple selection only; simulated draws feed the separate C6 arm.
            drawStrata(pool,1,{},arms);
            auto mid=pool.middle(arms[4]);auto old=pool.final(mid);
            assert(past.size()==size_t(r-1));
            Slate slate(pool,mid,past);
            Methods methods{};
            for(int j=0;j<10;j++)methods[0][j]=std::find(mid.begin(),mid.end(),old[j])-mid.begin();
            methods[1]=slate.refine(methods[0]);methods[2]=slate.greedy(false);
            methods[3]=slate.greedy(true);methods[4]=slate.isolated(pool.seed);methods[5]=slate.hybrid(methods[1]);
            Random control{pool.seed^0x46494E414C524E47ULL};std::array<int,48> deck;std::iota(deck.begin(),deck.end(),0);
            for(int j=0;j<10;j++){int k=j+control.below(48-j);std::swap(deck[j],deck[k]);methods[6][j]=deck[j];}
            write(out,pool.seed);write(out,arms[4]);write(out,mid);
            for(auto m:slate.games)write(out,m);
            write(out,methods);
            std::array<int32_t,7> covered{};
            for(int i=0;i<7;i++){
                auto c=methods[i];std::sort(c.begin(),c.end());
                assert(c[9]<48 && std::adjacent_find(c.begin(),c.end())==c.end());
                if(p>=12){
                    auto ten=slate.masks(methods[i]);covered[i]=fair::Layout(ten).covered;
                    if((p==12 && r==1001 && i==1)||(p==15 && r==1253 && i==6))assert(covered[i]==fair::exhaustive(ten));
                }
            }
            assert(covered[1]>=covered[0]);write(out,covered);++done;
        }
        past.push_back(win);
    }
    out.close();return done==253 && out?0:2;
}
