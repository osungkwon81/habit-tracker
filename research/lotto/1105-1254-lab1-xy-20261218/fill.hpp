#pragma once
#include "study.hpp"
struct Builder{
    Bag& b;
    const Baselines& r;
    Builder(Bag& bag,const Baselines& ref):b(bag),r(ref){}
    void start(){
        for(int i:{1,2,3,4})for(U x:r[i].g)b.put(x);
        b.reserved=b.cards.size();
    }
    void geometric(){
        int used[45]{};
        auto use=[&](U x){for(;x;x&=x-1)++used[low(x)];};
        for(U x:b.cards)use(x);
        while(b.cards.size()+10<=L){
            Ten g=graph(b.rng,false),h{};
            int count[45]{};
            for(U x:g)for(;x;x&=x-1)++count[low(x)];
            auto perm=b.rng.perm();
            array<int,45> v{};iota(v.begin(),v.end(),0);b.rng.shuffle(v);
            stable_sort(v.begin(),v.end(),[&](int a,int b){return used[a]<used[b];});
            int z=0;
            for(int k=2;k>=1;k--)for(int j=0;j<45;j++)if(count[j]==k)perm[j]=1ULL<<v[z++];
            for(int j=0;j<10;j++)h[j]=relabel(g[j],perm);
            if(b.append(h))for(U x:h)use(x);
        }
        b.fill(-1);
    }
    static const Pool& tpl(int n){
        static map<int,Pool> cache;
        if(!cache.count(n)){
            ifstream f("state/"+to_string(n)+".tpl");U m;
            auto& q=cache[n];while(f>>m)q.push_back(m);
            assert(q.size()==n);
        }
        return cache[n];
    }
    void cyclic(int limit,int tries){
        b.reserved=b.cards.size();
        int n=min(limit,(int(L)-b.reserved-15)/45);
        assert(n>0);
        int use=0;for(int x:{206,236,251,259,264})if(x>=n){use=x;break;}
        auto& v=tpl(use);auto perm=b.rng.perm();
        for(int i=0;i<n;i++)for(int j=0;j<45;j++)
            b.put(relabel(((v[i]<<j)&FULL)|(v[i]>>(45-j)),perm));
        int f[45]{},pairs[45][45]{};
        auto add=[&](U x){
            for(;x;x&=x-1){
                int a=low(x);f[a]++;
                for(U r=x&(x-1);r;r&=r-1){int j=low(r);pairs[a][j]++;pairs[j][a]++;}
            }
        };
        for(U x:b.cards)add(x);
        for(int trial=0;b.cards.size()<L;trial++){
            assert(trial<30000);
            U y=0;
            for(int i=0;i<6;i++){
                int best=INT32_MAX,k=-1;
                for(int j=0;j<tries;j++){
                    int q=b.rng.roll(45);if(y&(1ULL<<q))continue;
                    int score=f[q]*9+b.rng.roll(12);
                    for(U u=y;u;u&=u-1)score+=pairs[q][low(u)]*4;
                    if(score<best){best=score;k=q;}
                }
                if(k<0){U q=FULL^y;k=low(q);}
                y|=1ULL<<k;
            }
            if(!seen.present(y)){b.put(y);add(y);}
        }
    }
};
struct Choices{
    Bag& b;
    const Baselines& r;
    vector<Game> candidates;
    Choices(Bag& bag,const Baselines& ref):b(bag),r(ref){
        for(int j:{1,2,3,4})add(r[j]);
    }
    void add(Game a){
        if(b.memo.emplace(sortKey(a.g),a.v).second)candidates.push_back(a);
    }
    void measure(Ten g){
        auto key=sortKey(g);if(!b.memo.count(key))candidates.push_back({g,b.measure(g)});
    }
    void scan(Game base,int budget){
        Ten g=base.g;
        int price[10]{},e[10]{};
        for(int k=0;k<10;k++){
            for(U x=g[k];x;x&=x-1)price[k]+=b.plan.freq[low(x)];
            for(int i=0;i<10;i++)if(k!=i&&(g[k]&g[i]))e[k]++;
        }
        using Rated=pair<int,U>;
        Rated slot[10][10][4]{};int size[10][10]{};
        for(U card:b.cards){
            if(!b.legal(card))continue;
            int n=0,ov=0,at=-1,j=0;
            for(;j<10;j++){
                int q=bits(card&g[j]);
                if(q>=2){if(at>=0||q==6)break;at=j;}
                if(q==1){n++;ov|=1<<j;}
            }
            if(j!=10)continue;
            int cost=0;for(U x=card;x;x&=x-1)cost+=b.plan.freq[low(x)];
            for(int i=at<0?0:at;i<(at<0?10:at+1);i++){
                int d=n-((ov>>i)&1),gap=d+cost-e[i]-price[i];
                if(gap>0||d>e[i]+1)continue;
                auto& m=size[i][d];auto& v=slot[i][d];int val=gap*2048+b.rng.roll(1024);
                if(m==budget&&val>=v[m-1].first)continue;
                int p=min(m,budget-1);while(p&&val<v[p-1].first){v[p]=v[p-1];p--;}
                v[p]={val,card};m=min(m+1,budget);
            }
        }
        for(int i=0;i<10;i++){
            int cnt=0;for(int m:size[i])cnt+=m;if(!cnt)continue;
            Avoid y;y.attach(b.d.fixed);for(int j=0;j<10;j++)if(i!=j)y.add(g[j]);
            int partial=base.v.j-y.gain(g[i]);
            for(int d=0;d<10;d++)for(int j=0;j<size[i][d];j++){
                Ten h=g;h[i]=slot[i][d][j].second;
                if(!b.memo.count(sortKey(h)))add({h,{linearArea(h),partial+y.gain(h[i])}});
            }
        }
    }
    void finish(ostream& out,int width,bool full){
        auto head=scoreRaw(b.cards,b.d,b.reserved,full);
        verifyGames(candidates);
        vector<Game> good;
        for(auto& x:candidates)if(ok(x.v,r[1].v))good.push_back(x);
        stable_sort(good.begin(),good.end(),[](const Game& a,const Game& b){return make_pair(a.v.a,a.v.j)>make_pair(b.v.a,b.v.j);});
        vector<Game> top;
        for(auto& x:good)if(top.empty()||x.v.j>top.back().v.j)top.push_back(x);
        assert(!top.empty()&&top.size()<=width);
        while(top.size()<width)top.push_back(top[0]);
        emit(out,head);
        out.write((char*)top.data(),sizeof(Game)*width);assert(out);deliver(b.cards);
    }
};
template<class F>int makeBank(int argc,char**argv,F fn){
    assert(argc==5);ios::sync_with_stdio(false);tables();
    string p=argv[1];int id=stoi(argv[3]),width=stoi(argv[4]);
    Data data(p);assert(!filesystem::exists(argv[2]));ofstream dest(argv[2],ios::binary);assert(dest);
    for(int t=1105;t<=1254;t++){
        Source s;Baselines r;data.read(s,r,t);
        Row row{};row.seed=s.seed;row.anchor=s.fixed;row.p=stoi(p);row.r=t;Plan pl(row);
        Bag b(s,pl,id,false);Builder src(b,r);
        Choices opt(b,r);
        fn(id,src,opt);
        opt.finish(dest,width,p=="2101"&&t==1105);
    }
    dest.close();cout.flush();assert(dest&&cout);return 0;
}
