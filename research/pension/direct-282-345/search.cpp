#include "core.hpp"
using Gene=array<int,5>;
struct Trial{
    Recipe x;
    int merit=0,train=0,low=0,spare=0,early=0;
    uint64_t signature=0;
    long long iteration=0;
    bool operator<(const Trial& v) const {
        if(merit!=v.merit)return merit>v.merit;
        return signature<v.signature;
    }
};
struct Node{
    Gene choice{};
    int score=0;
    vector<int> alive;
};
constexpr int CATEGORIES=2*8*4*3*3;
constexpr int utility[][6]={{0,1,1,1,1,1},{0,1,2,3,4,10},{0,6,5,3,2,1},{0,2,5,9,18,60}};
vector<Trial> best[CATEGORIES];
vector<Ticket> events;
mt19937_64 gen(seed);
int rnd(int n){return gen()%n;}
struct Draws{
    int weights[252]{};
    Draws(int mode){
        if(mode==0)fill_n(weights,252,1);
        else if(mode==1){
            int n=array<int,6>{1,4,7,9,14,21}[rnd(6)];
            for(int block=0;block<4;block++)
                for(int i=0;i<63;i+=n){
                    int s=rnd(63);
                    for(int j=0;j<n&&i+j<63;j++)weights[block*63+(s+j)%63]++;
                }
        }else{
            int omit=rnd(4);
            for(int i=0;i<252;i++)weights[i]=i/63==omit?0:1+rnd(3);
        }
    }
};
Gene fit(const vector<int>& ids,const Draws& sample,int kind,int obj,int style,int width){
    vector<Node> pending(1);pending[0].alive=ids;
    int anchor=rnd(F);
    int ruleMode=rnd(V);
    int limit=array<int,5>{9,16,24,48,72}[rnd(5)];
    for(int p=kind==0?2:1;p<=5;p++){
        int col=kind==0&&p==2?0:p;
        vector<Node> candidates;
        int key=col==0?0:p-1;
        if(pending.empty())throw runtime_error("No training path");
        bool seen[R]={};
        for(int i=0;i<limit;i++){
            int rule=style==0?rnd(R):style==1?(anchor*W+rnd(W))*V+rnd(V):rnd(F*W)*V+ruleMode;
            if(seen[rule])continue;
            seen[rule]=true;
            for(const auto& last:pending){
                Node curr;curr.choice=last.choice;curr.choice[key]=rule;curr.score=last.score;
                curr.alive.reserve(last.alive.size());
                for(int j:last.alive){
                    auto& t=events[j];int gold=hist[t.r];
                    int w=sample.weights[t.r-START]*(4+int(t.k<2));
                    int v=bank[t.i][col][rule];
                    if(!col){
                        if(v%10!=gold/10%10)continue;
                        curr.score+=w*utility[obj][1];
                        if(v!=gold/10%100)continue;
                    }else if(v!=gold/powers[p]%10)continue;
                    curr.score+=w*utility[obj][p];curr.alive.push_back(j);
                }
                candidates.push_back(std::move(curr));
            }
        }
        sort(candidates.begin(),candidates.end(),[](const Node&a,const Node&b){
            if(a.score!=b.score)return a.score>b.score;
            return a.choice<b.choice;
        });
        pending.clear();
        for(auto& item:candidates){
            bool duplicate=false;
            for(auto& known:pending)if(item.alive==known.alive){duplicate=true;break;}
            if(!duplicate)pending.push_back(std::move(item));
            if(int(pending.size())==width||p==5)break;
        }
    }
    return pending[0].choice;
}
void trial(long long iteration){
    int bin=iteration%CATEGORIES,kind=bin%2,layout=bin/2%8,obj=bin/16%4,mode=bin/64%3,style=bin/192;
    int width=array<int,5>{1,2,3,5,7}[rnd(5)];
    Draws sample(mode);
    vector<int> live[4];
    for(int i=0;i<int(events.size());i++){
        auto& t=events[i];if(sample.weights[t.r-START]>0)live[t.group(layout)].push_back(i);
    }
    Trial v;v.iteration=iteration;auto& x=v.x;
    x.kind=kind;x.layout=layout;x.family=23+kind+2*mode;
    for(int j=0;j<sizes[layout];j++){
        Gene g=fit(live[j],sample,kind,obj,style,width);
        copy(g.begin(),g.end(),x.a.begin()+5*j);
    }
    int score[4]={},n=0;
    uint64_t h=0;
    for(auto& t:events){
        int z=x.gen(t);
        int k=grd(z,hist[t.r]);
        int pts=points[k];
        h=hash64(h+z);
        v.train+=pts;
        score[(t.r-START)/63]+=pts;
        if(t.k<2)v.early+=pts;
        if(!sample.weights[t.r-START]){n++;v.spare+=pts;}
    }
    v.signature=h;v.low=*min_element(score,score+4);
    v.merit=4*v.train+8*v.low+v.early+(n?v.spare*int(events.size())*3/n:0);
    auto& pool=best[bin];
    if(pool.size()>=36&&!(v<pool.back()))return;
    for(auto& item:pool)if(item.signature==v.signature)return;
    pool.insert(lower_bound(pool.begin(),pool.end(),v),v);
    if(pool.size()>36)pool.pop_back();
}
int main(int argc,char**argv){
    assert(argc==2);
    long long deadline=stoll(argv[1]);
    loadInputs();readBank();
    for(int r=START;r<=TRAIN;r++)for(int k=0;k<4;k++)if(hist[r]%10==ones[r][k])events.emplace_back(r,k);
    if(ifstream("search.csv")||ifstream("trained.lst")||ifstream("retained.csv"))return 3;
    auto start=time(nullptr);long long i=0;
    ofstream log("search.csv");log<<"iterations,kept,seconds\n";
    auto count=[](){int n=0;for(auto& pool:best)n+=pool.size();return n;};
    while(time(nullptr)<deadline){
        for(int j=0;j<64;j++)trial(i++);
        if(i==CATEGORIES||i%50048==0){
            log<<i<<','<<count()<<','<<time(nullptr)-start<<endl;
            if(i==CATEGORIES||i%1000960==0)cout<<i<<" trials, "<<count()<<" retained, "<<time(nullptr)-start<<" seconds"<<endl;
        }
    }
    log<<i<<','<<count()<<','<<time(nullptr)-start<<endl;
    ofstream file("trained.lst"),info("retained.csv");
    info<<"id,bin,step,merit,train,minimum,omitted,first2\n";
    int ids[29]={};
    for(int j=0;j<CATEGORIES;j++)for(auto& entry:best[j]){
        auto& x=entry.x;x.id=850000000+x.family*1000000+ids[x.family]++;
        x.write(file);
        info<<x.id<<','<<j<<','<<entry.iteration<<','<<entry.merit<<','<<entry.train<<','<<entry.low<<','<<entry.spare<<','<<entry.early<<'\n';
    }
    info.close();file.close();assert(info&&file);
    cout<<i<<" total training proposals, "<<count()<<" retained"<<endl;
}
