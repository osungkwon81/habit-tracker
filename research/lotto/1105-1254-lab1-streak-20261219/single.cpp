#define REPLAY_ONLY
#include "evaluate.cpp"
using Byte=unsigned char;
struct Series{
    Byte pair=0,high=0,better=0,top=0,best=0,wins=0,joint=0;
    void log(int level,int prior,int streak,bool anchor){
        pair+=level&&prior;
        high+=(level>=2);
        better+=(prior&&level>prior);
        top=max(top,Byte(level));
        best=max(best,Byte(streak));
        wins+=level>0;
        joint+=(anchor||level);
    }
};
int main(int argc,char**argv){
    assert(argc==4);
    ios::sync_with_stdio(false);cin.tie(nullptr);
    int trials=stoi(argv[1]),seed=stoi(argv[2]),count=stoi(argv[3]);
    vector<int> gate(count);for(auto& it:gate){take(cin,it);assert(it==0||it==1);}
    array<array<U,20>,150> anchors;take(cin,anchors);
    using Pair=array<Ten,2>;vector<Pair> row(150*count);
    assert(cin.read((char*)row.data(),sizeof(Pair)*row.size())&&cin.peek()==EOF);
    vector<Series> stats(2*count);vector<int> prior(count),chain(count);
    for(int h=0;h<trials;h++){
        Rng rng{0x43F82D4A9901FE23ULL^((U(seed)*65536+h)*0x6A89CC85418DE713ULL)};
        fill(stats.begin(),stats.end(),Series{});
        fill(prior.begin(),prior.end(),0);fill(chain.begin(),chain.end(),0);
        for(int t=0;t<150;t++){
            U draw=rng.draw(),bonus;
            do{bonus=1ULL<<rng.roll(45);}while(bonus&draw);
            bool base=false;for(U g:anchors[t])if(bits(g&draw)>=3){base=true;break;}
            for(int j=0;j<count;j++){
                int q=0;auto& menu=row[t*count+j][gate[j]&&prior[j]];
                for(U g:menu)q=max(q,rankHit(g,draw,bonus));
                chain[j]=q?chain[j]+1:0;
                stats[j].log(q,prior[j],chain[j],base);
                if(t>=100)stats[j+count].log(q,t>100?prior[j]:0,min(chain[j],t-99),base);
                prior[j]=q;
            }
        }
        cout.write((char*)stats.data(),sizeof(Series)*stats.size());
    }
    cout.flush();assert(cout);
}
