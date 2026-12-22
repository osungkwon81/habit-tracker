#include "increment.hpp"
constexpr int BCOUNT=32,NSRC=8,DEPTH=5;
struct Ticket{U m;int price,original;};
struct Assortment{
    Scope& src;
    vector<Ticket> bank;
    vector<Game> options;
    vector<Ten> starts;
    long long considered=0,scored=0;
    Assortment(Scope& s):src(s){
        bank.reserve(L);
        for(U m:s.bank)bank.push_back({m,s.pl.conflict(m),int(find(s.ref.g[0].begin(),s.ref.g[0].end(),m)!=s.ref.g[0].end())});
        stable_sort(bank.begin(),bank.end(),[](const Ticket& x,const Ticket& y){return x.price<y.price;});
    }
    void propose(const Game& top){
        if(starts.size()>=NSRC)return;
        Ten key=sortKey(top.g);if(find(starts.begin(),starts.end(),key)!=starts.end())return;
        starts.push_back(key);
        const auto& base=src.ref.g[0];
        const auto& g=top.g;
        int old[10],ret=0,deg[10]{},edge=0;
        for(int i=0;i<10;i++){
            ret+=old[i]=find(base.begin(),base.end(),g[i])!=base.end();
            for(int j=0;j<i;j++)if(g[i]&g[j]){edge++;deg[i]++;deg[j]++;}
        }
        assert(ret>=7&&edge<=30);
        U slot[10][11][DEPTH];int n[10][11]{};
        int minPrice[10][11]{};
        for(auto& m:bank){
            int f=-1,z=0,i=0,links=0;
            for(;i<10;i++){
                int b=bits(m.m&g[i]);
                if(b>1){if(f>=0||b==6)break;f=i;}
                else if(b){z++;links|=1<<i;}
            }
            if(i<10)continue;
            int begin=f<0?0:f,end=f<0?10:f+1;
            for(int a=begin;a<end;a++){
                if(ret-old[a]+m.original<7)continue;
                int d=z-((links>>a)&1);
                if(edge-deg[a]+d>30)continue;
                considered++;
                if(n[a][d]>=DEPTH)continue;
                if(!n[a][d])minPrice[a][d]=m.price;
                if(m.price>minPrice[a][d]+6600)continue;
                slot[a][d][n[a][d]++]=m.m;
            }
        }
        for(int a=0;a<10;a++){
            Avoid u;u.attach(src.pl.row.anchor);
            for(int i=0;i<10;i++)if(i!=a)u.add(g[i]);
            int origin=top.v.j-u.gain(g[a]);
            int bound=src.ref.v[0].j;
            for(int d=0;d<=9;d++)for(int h=0;h<n[a][d];h++){
                Ten t=g;t[a]=slot[a][d][h];
                int own=linearArea(t);
                if(own<src.ref.v[0].a)continue;
                Ten id=sortKey(t);
                if(src.memo.find(id)!=src.memo.end())continue;
                int whole=origin+u.gain(t[a]);
                scored++;
                src.memo.emplace(id,Score{own,whole});
                if(whole>=bound)options.push_back({t,{own,whole}});
            }
        }
    }
    void choose(const array<Game,36>& prev,ostream& dst){
        const auto& r=src.ref;
        for(auto& a:prev)src.memo[sortKey(a.g)]=a.v;
        for(int i=0;i<3;i++)propose({r.g[i],r.v[i]});
        for(int w:{0,1,4,20,100,2,10}){
            vector<pair<int,int>> pick;
            for(int i=0;i<36;i++){
                auto& z=prev[i];
                int score=z.v.j*8+z.v.a*w;
                if(ok(z.v,r.v[1]))score+=10000000;
                pick.push_back({score,i});
            }
            sort(pick.rbegin(),pick.rend());
            size_t before=starts.size();
            for(auto [cost,i]:pick){
                propose(prev[i]);if(starts.size()>before||starts.size()>=NSRC)break;
            }
            if(starts.size()>=NSRC)break;
        }
        set<Ten> seen;int out=0;
        auto ship=[&](const Game& p){
            if(out>=BCOUNT||!seen.insert(sortKey(p.g)).second)return;
            for(U m:p.g)assert(::seen.present(m)&&src.pl.disjoint(m));
            emit(dst,p);out++;
        };
        // Keep trade-offs at all retention levels, including intermediate own areas.
        for(int mode=0;mode<5;mode++){
            map<int,pair<long long,int>> winner;
            for(int i=0;i<int(options.size());i++){
                auto& a=options[i];
                int keep=retain(a.g,r.g[0]);
                int e=edges(a.g);
                int group=mode==0?keep:mode==1?e:mode==2?keep*100+e:mode==3?int(a.v.a/500):int(a.v.a/128);
                if(seen.count(sortKey(a.g)))continue;
                long long score=10000000LL*a.v.j+a.v.a;
                if(ok(a.v,r.v[1]))score+=100000000000000LL;
                if(ok(a.v,r.v[1])&&ok(a.v,r.v[2])&&mode!=1)score+=100000000000000LL;
                if(score>winner[group].first)winner[group]={score,i};
            }
            vector<pair<long long,int>> rank;
            for(auto [group,win]:winner)rank.push_back(win);
            sort(rank.rbegin(),rank.rend());
            for(auto [score,i]:rank)ship(options[i]);
            if(out==BCOUNT)break;
        }
        sort(options.begin(),options.end(),[](auto &a,auto& b){return tie(a.v.j,a.v.a)>tie(b.v.j,b.v.a);});
        for(auto& a:options)ship(a);
        while(out<BCOUNT){emit(dst,Game{r.g[1],r.v[1]});out++;}
    }
};
int main(int argc,char** argv){
    string p=argv[1];ifstream in("runs/A/"+p+".bin",ios::binary);assert(in);
    long long count=0,tested=0,eligible=0;
    int rc=batch(argc,argv,[&](Scope& s,int round,ostream& out){
        array<Game,36> prev;assert(in.read((char*)&prev,sizeof(prev)));
        Assortment a(s);a.choose(prev,out);count+=a.considered;tested+=a.scored;eligible+=a.options.size();
        if(p=="2101"||round%25==0){
            Ten g=s.ref.g[1];
            assert(totalViaMarginal(s.pl.row.anchor,g)==s.ref.v[1].j);
            for(int i=0;i<int(a.options.size());i+=max(1,int(a.options.size())/4)){
                auto& b=a.options[i];Exclusion q=s.anchored;q.attach(b.g);assert(q.exact()==b.v.j);
            }
        }
    });
    cout<<"refine "<<p<<" "<<count<<" "<<tested<<" "<<eligible<<endl;
    return rc;
}
