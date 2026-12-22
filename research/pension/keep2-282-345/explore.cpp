#include "engine.hpp"
struct Entry{
    Method x;
    int score=0,total=0,low=0,early=0;
    uint64_t code=0;
    long long step=0;
    bool operator<(const Entry& b)const{
        if(score!=b.score)return score>b.score;
        return code<b.code;
    }
};
constexpr int K=4*10*3*4;
vector<Entry> bank[K];
mt19937_64 rng(seed);
int pick(int n){return rng()%n;}
int gain(int obj,int g){
    int m[][7]={{0,0,0,1,3,6,10},{0,0,0,6,7,8,9},{0,0,0,1,3,9,30},{0,0,0,3,7,10,17}};
    return m[obj][g];
}
void trial(long long i){
    int bin=i%K,type=bin%4,layout=bin/4%10,mode=bin/40%3,obj=bin/120;
    int weights[252]={};
    if(mode==0)fill_n(weights,252,1);
    if(mode==1){
        int size=array<int,4>{1,3,9,21}[pick(4)];
        for(int b=0;b<4;b++)for(int j=0;j<63;j+=size){
            int origin=pick(63);
            for(int h=0;h<size;h++)weights[b*63+(origin+h)%63]++;
        }
    }
    if(mode==2){
        int skipped=pick(4);
        for(int j=0;j<252;j++)if(j/63!=skipped)weights[j]=1+pick(3);
    }
    Entry e;e.step=i;
    auto& m=e.x;m.layout=layout;m.type=type;m.f=21+type+4*mode;
    auto& saved=bank[bin];
    int limit=array<int,5>{8,16,32,64,96}[pick(5)];
    for(int group=0;group<groups[layout];group++){
        vector<const Ticket*> live;
        for(auto& t:eligible)if(weights[t.r-31]&&t.group(layout)==group)live.push_back(&t);
        int* rules=m.rules+4*group;
        for(int p=0;p<4;){
            bool pair=(p==0&&(type%2))||(p==2&&type>=2);
            int col=pair?4+p/2:p;
            int index=pick(M),best=-1;
            for(int j=0;j<limit;j++){
                int rule=pick(M);
                if(j<3&&!saved.empty())rule=saved[pick(saved.size())].x.rules[group*4+p];
                int score=0;
                for(auto t:live){
                    int v=predictions[t->idx][col][rule],truth=history[t->r]/scale[p+2];
                    if(v%10!=truth%10)continue;
                    int g=p+3+(pair&&v==truth%100);
                    score+=weights[t->r-31]*(4+(t->k<2))*gain(obj,g);
                }
                if(score>best){best=score;index=rule;}
            }
            rules[p]=index;
            live.erase(remove_if(live.begin(),live.end(),[&](const Ticket* t){
                return predictions[t->idx][col][index]!=history[t->r]/scale[p+2]%(pair?100:10);
            }),live.end());
            p+=pair?2:1;
        }
    }
    int sums[4]={},spare=0;
    for(auto& t:eligible){
        int v=combine(t,m),g=match(v,history[t.r]);
        e.code=mix64(e.code+v);
        sums[(t.r-31)/63]+=pts[g];e.total+=pts[g];
        if(t.k<2)e.early+=pts[g];
        if(!weights[t.r-31])spare+=pts[g];
    }
    e.low=*min_element(sums,sums+4);
    e.score=e.total*4+e.low*8+e.early+spare*5;
    if(saved.size()==48&&!(e<saved.back()))return;
    for(auto& a:saved)if(a.code==e.code)return;
    saved.insert(lower_bound(saved.begin(),saved.end(),e),e);
    if(saved.size()>48)saved.pop_back();
}
int main(int argc,char**argv){
    assert(argc==2);load(true);long long deadline=stoll(argv[1]);
    if(ifstream("progress.csv")||ifstream("learned.lst"))return 1;
    ofstream progress("progress.csv");progress<<"iterations,retained,seconds\n";
    auto start=time(nullptr);
    auto size=[](){int n=0;for(auto& b:bank)n+=b.size();return n;};
    long long i=0;
    while(time(nullptr)<deadline){
        for(int j=0;j<K;j++)trial(i++);
        if(i==K||i%(K*1000)==0)progress<<i<<','<<size()<<','<<time(nullptr)-start<<endl;
        if(i==K||i%(K*10000)==0)cout<<i<<" proposals "<<size()<<" kept "<<time(nullptr)-start<<"s"<<endl;
    }
    ofstream file("learned.lst"),details("training.csv");
    details<<"id,bin,step,total,low,early\n";int ids[33]={};
    for(int j=0;j<K;j++)for(auto& e:bank[j]){
        auto& m=e.x;m.id=900000000+1000000*m.f+ids[m.f]++;
        m.write(file);details<<m.id<<','<<j<<','<<e.step<<','<<e.total<<','<<e.low<<','<<e.early<<'\n';
    }
    file.close();details.close();assert(file&&details);
    progress<<i<<','<<size()<<','<<time(nullptr)-start<<endl;
    cout<<"Finished "<<i<<" retained "<<size()<<endl;
}
