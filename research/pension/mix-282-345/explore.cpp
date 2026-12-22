#include "mix.hpp"
constexpr int N=281;
using Weights=array<int,N>;
const int VALUE[6][6]={
    {0,1,1,1,1,1},{0,6,4,3,2,1},{0,1,2,4,8,16},
    {0,2,4,6,8,45},{0,0,1,4,12,80},{0,6,7,2,1,25}
};
struct State{
    string bits;
    int score=0,edits=0;
    vector<int> alive;
};
bool preferred(const State& a,const State& b){
    if(a.score!=b.score)return a.score>b.score;
    if(a.edits!=b.edits)return a.edits<b.edits;
    return a.bits<b.bits;
}
struct Entry{
    int merit=0,iteration=0;
    string bits;
    int before=0,after=0,loss=0,changed=0;
    bool operator<(const Entry& other)const{
        if(merit!=other.merit)return merit>other.merit;
        if(changed!=other.changed)return changed<other.changed;
        return bits<other.bits;
    }
};
mt19937_64 rng(20261218282345ULL);
vector<Draw> training;
using Pool=vector<Entry>;
map<array<int,4>,Pool> bank;
Weights sample(int iter){
    int size=array<int,7>{1,3,6,9,13,21,32}[rng()%7];Weights freq{};
    if(iter<540){freq.fill(1);return freq;}
    for(int j=0;j<N;j+=size){
        int start=rng()%N;
        for(int k=0;k<size&&j+k<N;k++)freq[(start+k)%N]++;
    }
    return freq;
}
string build(int g,int arm,int guard,int obj,const Weights& weights,int width){
    vector<vector<int>> rows(GROUPS[g]);
    for(int r=0;r<N;r++){
        auto& d=training[r];if(d.slot==-1||!weights[r])continue;
        rows[d.t[d.slot].group(g)].push_back(r);
    }
    int end=arm==0?4:arm==1?20:K;
    string bits;
    int keep=65+rng()%36;
    for(auto& ids:rows){
        vector<State> cur(1);
        cur[0].alive=ids;
        for(int p=1;p<=5;p++){
            vector<State> next;
            next.reserve(cur.size()*end);
            for(int o=0;o<end;o++){
                if(o!=0&&int(rng()%100)>=keep)continue;
                for(auto& s:cur){
                    State n;
                    n.bits=s.bits+char('A'+o);
                    n.score=s.score;n.edits=s.edits;
                    n.alive.reserve(s.alive.size());
                    bool legal=true;
                    for(int r:s.alive){
                        auto& d=training[r];
                        auto& q=d.t[d.slot].q[p];
                        int x=q[o],wt=weights[r]*(d.slot<2?5:4);
                        n.edits+=(x!=q[0])*wt;
                        if(x==digit(d.y,p)){
                            n.score+=VALUE[obj][p]*wt;n.alive.push_back(r);
                        }else if((guard==1&&d.base==6)||(guard==2&&d.base>p)){
                            legal=false;break;
                        }
                    }
                    if(legal)next.push_back(std::move(n));
                }
            }
            sort(next.begin(),next.end(),preferred);
            cur.clear();
            for(auto& n:next){
                bool duplicate=false;
                for(auto& s:cur)if(s.alive==n.alive){duplicate=true;break;}
                if(!duplicate)cur.push_back(std::move(n));
                if(int(cur.size())>=width)break;
            }
            assert(!cur.empty());
        }
        bits+=cur[0].bits;
    }
    return bits;
}
int value(int n){const int v[]={0,0,2,5,9,14,29};return v[n];}
void propose(int j){
    int token=j%540,g=token%10,arm=(token/10)%3,guard=token/30%3,obj=token/90;
    auto w=sample(j);
    int width=array<int,5>{2,4,6,9,14}[rng()%5];
    Entry item;item.bits=build(g,arm,guard,obj,w,width);item.iteration=j;
    auto& pool=bank[{g,arm,guard,obj}];
    for(auto& s:pool)if(s.bits==item.bits)return;
    int n=0;
    for(int r=0;r<N;r++){
        auto& d=training[r];
        if(d.slot<0)continue;
        auto& t=d.t[d.slot];int x=t.from(item.bits,g);
        int now=level(x,d.y);
        int diff=value(now)-value(d.base);
        item.before+=diff;
        item.changed+=x!=t.x[0];
        if(w[r]==0){item.after+=diff;n++;}
        if(now<d.base)item.loss+=d.base==6?10:1;
    }
    item.merit=item.before*4+(n>0?item.after*151*3/n:0)-item.loss*10;
    if(pool.size()==24&&!(item<pool.back()))return;
    pool.insert(lower_bound(pool.begin(),pool.end(),item),item);
    if(pool.size()>24)pool.pop_back();
}
int main(int argc,char**argv){
    assert(argc==2);
    long long until=stoll(argv[1]);
    training=loadFeatures("train",2,282);labels(training,"train");
    int j=0;
    if(ifstream("beam.csv")||ifstream("iterations.csv"))return 3;
    ofstream log("iterations.csv");log<<"iteration,seconds,pool\n";auto start=time(nullptr);
    while(time(nullptr)<until){
        propose(j);j++;
        if(j==540||j%100000==0){
            size_t total=0;for(auto& entry:bank)total+=entry.second.size();
            log<<j<<","<<time(nullptr)-start<<","<<total<<endl;
            if(j==540||j%1000000==0)cout<<j<<" proposals "<<total<<" positions "<<time(nullptr)-start<<" s"<<endl;
        }
    }
    ofstream file("beam.csv");file<<"layout,arm,guard,objective,rank,path,step,merit,gain,outgain,loss,edits\n";
    long long n=0;
    for(auto& pair:bank){
        int rank=0;
        for(auto& item:pair.second){
            for(int a:pair.first)file<<a<<",";
            file<<++rank<<","<<stamp(item.bits)<<","<<item.iteration<<","<<item.merit<<","<<item.before
                <<","<<item.after<<","<<item.loss<<","<<item.changed<<"\n";n++;
        }
    }
    file.close();assert(file&&j>=540);
    log<<j<<","<<time(nullptr)-start<<","<<n<<endl;
    cout<<j<<" training proposals retained "<<n<<endl;
}
