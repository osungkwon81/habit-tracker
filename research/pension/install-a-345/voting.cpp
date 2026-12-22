#include "walking.hpp"
constexpr int WIDTH=64;
struct Elect{
    int mode;
    uint64_t seed;
    vector<Online> track;
    int ballot[6][24]{};
    Elect(uint64_t s,int type):mode(type),seed(s){
        track.emplace_back(seed,WIDTH,0);
        if(mode>=2){
            track.emplace_back(seed,WIDTH,63);
            track.emplace_back(seed,WIDTH,126);
        }
    }
    void nominate(){
        for(int p=0;p<6;p++)for(int w=0;w<int(track.size());w++){
            const auto& board=track[w];
            array<int,WIDTH> ranks;
            iota(ranks.begin(),ranks.end(),p*WIDTH);
            partial_sort(ranks.begin(),ranks.begin()+8,ranks.end(),[&](int a,int b){
                auto sa=board.totals[a].rank(),sb=board.totals[b].rank();
                return sa!=sb?sa>sb:a<b;
            });
            copy(ranks.begin(),ranks.begin()+8,ballot[p]+w*8);
        }
    }
    int vote(int r,const Draw& d,int p,int z)const{
        int scores[10]={},order[10];
        for(int j=0;j<8*int(track.size());j++){
            int q=track[0].bank[ballot[p][j]].value(d,p,z);
            if(!p){for(;q;q&=q-1)++scores[__builtin_ctz(q)];}
            else ++scores[q];
        }
        uint64_t key=mix(seed+500009*r+1009*p+37*z);
        int priority[10];
        for(int x=0;x<10;x++){
            order[x]=x;priority[x]=scores[x]*65536+(mix(key+x)&65535);
            if(!p&&x==d.last)priority[x]=-1;
        }
        int n=p?1:4;
        partial_sort(order,order+n,order+10,[&](int a,int b){
            return priority[a]!=priority[b]?priority[a]>priority[b]:a<b;
        });
        if(p)return order[0];
        return (1<<order[0])|(1<<order[1])|(1<<order[2])|(1<<order[3]);
    }
    Pick issue(int r,const Draw& d){
        if(mode==0)return track[0].predict(d);
        if(mode!=3||r==2||(r>=31&&(r-31)%63==0))nominate();
        Pick answer;
        int mask=vote(r,d,0,0);
        for(int& x:answer.issued){
            x=__builtin_ctz(mask);mask&=mask-1;
            for(int p=1;p<6;p++)x+=pow10[p]*vote(r,d,p,digit(x,p-1));
        }
        return answer;
    }
    void add(int r,const Draw& day,Pick x,int y){for(auto& board:track)board.reveal(day,r,x,y);}
};
int main(int argc,char**args){
    assert(argc==2);
    int64_t stop=stoll(args[1]);assert(stop>time(nullptr));
    History y=load(),past{};past[1]=y[1];
    vector<Draw> days(N);
    for(int r=2;r<N;r++){days[r].prepare(past,r);past[r]=y[r];}
    ofstream log("votes-progress.csv"),out("votes.csv"),first("votes-first.csv");
    log<<"epoch,seeds\n"<<time(nullptr)<<",0"<<endl;
    first<<"mode,round,set1,set2,set3,set4\n";
    out<<"seed,mode,p7,p6,p5,p4,p3,p1,f7,f6,f5,f4,f3,f1,laterP7,laterP6,laterP5,laterP4,laterP3,laterP1,laterF7,laterF6,laterF5,laterF4,laterF3,laterF1";
    for(int i=0;i<6;i++)out<<",p7_"<<i<<",p6_"<<i<<",f7_"<<i<<",f6_"<<i;
    out<<'\n';
    int loops=0;int64_t next=time(nullptr)+30;
    do{
        uint64_t seed=root+10000019ULL*loops;
        for(int mode=0;mode<4;mode++){
            Elect judge(seed,mode);
            Counts all,intervals[6];
            for(int r=2;r<N;r++){
                auto pred=judge.issue(r,days[r]);
                if(!loops){first<<mode<<','<<r;for(int v:pred.issued)first<<','<<v;first<<'\n';}
                for(int x:pred.issued)assert(x%10!=days[r].last);
                int group=r<31?0:1+(r-31)/63;
                all.record(pred.issued,y[r]);
                intervals[group].record(pred.issued,y[r]);
                judge.add(r,days[r],pred,y[r]);
            }
            out<<seed<<','<<mode;all.write(out);intervals[5].write(out);
            for(auto& v:intervals)out<<','<<v.f[0]<<','<<v.f[1]<<','<<v.f[6]<<','<<v.f[7];
            out<<'\n';
        }
        loops++;
        if(loops==1)first.close();
        if(time(nullptr)>=next){out.flush();log<<time(nullptr)<<','<<loops<<endl;next=time(nullptr)+30;}
    }while(time(nullptr)<stop);
    log<<time(nullptr)<<','<<loops<<endl;
    out.close();assert(out);cout<<loops<<" paired seeds, 4 arms\n";
}
