#include "frozen.hpp"
#include <chrono>
#include <ctime>
constexpr int keys=A*B*C;
struct DrawPlan {
    std::vector<Mask> games;
    std::array<Picks,keys> tickets;
    void load(const Input &row,const Output &selected){
        int index[L];std::fill_n(index,L,-1);
        for(int j=0;j<keys;j++)for(int k=0;k<10;k++){
            int id=selected.last[j][k];
            if(index[id]<0){index[id]=int(games.size());games.push_back(row.game[id]);}
            tickets[j][k]=index[id];
        }
    }
};
template<class Op> inline void eachTriple(Mask x,const Op &op){
    for(Mask a=x;a;a&=a-1){
        int start=low(a);
        for(Mask b=a&(a-1);b;b&=b-1){
            int prefix=start+choose[low(b)][2];
            for(Mask c=b&(b-1);c;c&=c-1)op(prefix+choose[low(c)][3]);
        }
    }
}
struct Score{
    Mask v[14]{};
    void add(Mask line){
        for(int k=0;line;k++){
            Mask carry=v[k]&line;
            v[k]^=line;line=carry;
        }
    }
    int count(int i)const{
        int n=0;for(int j=0;j<14;j++)n+=((v[j]>>i)&1)<<j;return n;
    }
};
struct Trial{
    Score score[keys];
    Mask w[L],triple[14190];
    void simulate(Rng& r,const DrawPlan* list,bool check){
        std::fill_n(triple,14190,0);
        Mask draw[64]{};
        for(int j=0;j<64;j++){
            while(bits(draw[j])<6)draw[j]|=Mask(1)<<r.roll(45);
            eachTriple(draw[j],[&](int v){triple[v]|=Mask(1)<<j;});
        }
        for(int i=0;i<40;i++){
            auto &plan=list[i];int n=0;
            for(auto game:plan.games){
                Mask won=0;
                eachTriple(game,[&](int v){won|=triple[v];});
                if(check&&i==0){
                    Mask slow=0;
                    for(int j=0;j<64;j++)if(bits(game&draw[j])>=3)slow|=Mask(1)<<j;
                    assert(slow==won);
                }
                w[n++]=won;
            }
            for(int t=0;t<keys;t++){
                Mask reached=0;
                for(int k:plan.tickets[t])reached|=w[k];
                score[t].add(reached);
            }
        }
    }
    void finish(std::ofstream& stream,int start){
        for(int k=0;k<64;k++){
            int best=0,ix=0;
            for(int i=0;i<keys;i++){
                int n=score[i].count(k);assert(n<=40*253);
                if(n>best){best=n;ix=i;}
            }
            stream<<start+k<<','<<score[0].count(k)<<','<<best<<','<<ix<<'\n';
        }
        stream.flush();
    }
};
int main(int argc,char** argv){
    if(argc!=3)return 2;
    std::string dir=std::string(argv[1])+"/";
    long end=std::stol(argv[2]);
    tables();
    auto plans=std::make_unique<DrawPlan[]>(40*253);
    for(int p=9;p<=48;p++)for(int start=1001;start<=1253;start+=50){
        int last=std::min(1253,start+49);
        std::string suffix=std::to_string(p)+"-"+std::to_string(start)+"-"+std::to_string(last)+".dat";
        std::ifstream file(dir+"raw-"+suffix,std::ios::binary),sel(dir+"idx-"+suffix,std::ios::binary);
        Input row;Output selected;
        for(int t=start;t<=last;t++){
            assert(file.read((char*)&row,inputBytes)&&sel.read((char*)&selected,sizeof(selected)));
            assert(row.round==t&&row.panel==p);
            plans[(t-1001)*40+p-9].load(row,selected);
        }
    }
    std::ofstream count("distinct.csv");count<<"round,methods,installed\n";
    for(int t=0;t<253;t++){
        std::vector<Mask> all,base;
        for(int i=0;i<40;i++){
            auto& plan=plans[t*40+i];all.insert(all.end(),plan.games.begin(),plan.games.end());
            for(int j:plan.tickets[0])base.push_back(plan.games[j]);
        }
        auto distinct=[](std::vector<Mask>& v){
            std::sort(v.begin(),v.end());return std::unique(v.begin(),v.end())-v.begin();
        };
        count<<t+1001<<','<<distinct(all)<<','<<distinct(base)<<'\n';
    }
    count.close();assert(count);
    Rng r{0x4E554C4C31323135ULL};
    std::ofstream out("uniform-trials.csv");out<<"trial,current,best,idx\n";
    int n=0;long lastcheck=std::time(nullptr);
    std::cout<<"start "<<lastcheck<<std::endl;
    while(std::time(nullptr)<end){
        auto trial=std::make_unique<Trial>();
        for(int t=0;t<253;t++)trial->simulate(r,&plans[40*t],n==0&&t<2);
        trial->finish(out,n);n+=64;
        if(std::time(nullptr)-lastcheck>=30){
            lastcheck=std::time(nullptr);
            std::cout<<n<<" "<<lastcheck<<std::endl;
        }
    }
    out.close();assert(out);
    std::cout<<"complete "<<n<<" "<<std::time(nullptr)<<std::endl;
}
