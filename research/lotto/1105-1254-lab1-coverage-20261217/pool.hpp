#include "common.hpp"
const string BR="UPQWDHCK";
const string SEL="RSAXMLVZ";
constexpr int NB=8,NS=8,OTH=3,NC=NB*NS+OTH;
Pool temp[2];
Index seen;
void init(){
    tables();
    for(int i=0;i<2;i++){
        ifstream input(i?"template-Q.tsv":"template-P.tsv");
        U m;while(input>>m)temp[i].push_back(m);
        assert(temp[i].size()==L);
    }
}
Ten graph(Rng& rng,bool k6){
    Ten g{};int n=0;
    if(k6){
        for(int i=0;i<6;i++)for(int j=0;j<i;j++){
            U b=U(1)<<n++;g[i]|=b;g[j]|=b;
        }
    }else while(n<15){
        int i=rng.roll(10),j=rng.roll(10);
        if(i==j||bits(g[i])>=6||bits(g[j])>=6||(g[i]&g[j]))continue;
        U b=U(1)<<n++;g[i]|=b;g[j]|=b;
    }
    for(U &m:g)while(bits(m)<6)m|=U(1)<<n++;
    assert(n==45);
    return g;
}
struct Plan{
    Row row;
    array<int,45> freq{};
    array<int,45> sparse{};
    array<U,45> map{};
    Ten ideal{};
    int dual[45][45]{};
    Plan(const Row& r):row(r){
        Rng rng{r.seed^0x2178531a8d1e2049ULL};
        for(U a:r.anchor)for(U q=a;q;q&=q-1){
            int i=low(q);++freq[i];
            for(U z=q&(q-1);z;z&=z-1){int j=low(z);dual[i][j]++;dual[j][i]++;}
        }
        iota(sparse.begin(),sparse.end(),0);rng.shuffle(sparse);
        stable_sort(sparse.begin(),sparse.end(),[&](int i,int j){return freq[i]<freq[j];});
        transform(sparse.begin(),sparse.end(),map.begin(),[](int i){return U(1)<<i;});
        ideal=graph(rng,true);
    }
    void reset(){
        seen.reset();
        for(U m:row.anchor){assert(bits(m)==6&&m<=FULL&&seen.add(m));}
    }
    bool disjoint(U x) const{
        for(U a:row.anchor)if(bits(a&x)>=3)return false;
        return true;
    }
    int conflict(U x) const{
        int v=0;for(auto a:row.anchor)v+=cost[bits(x&a)]-400;return v;
    }
    bool place(const Ten& g,Rng& rng,Ten& pack){
        auto p=rng.perm();
        for(int i=0;i<10;i++){
            pack[i]=relabel(g[i],p);
            if(seen.present(pack[i]))return false;
        }
        for(U m:pack)assert(seen.add(m));
        return true;
    }
    U chooseBand(int start,int len,int n,Rng& rng){
        U m=0;while(bits(m)<n)m|=map[start+rng.roll(len)];
        return m;
    }
    Pool make(int bank){
        Rng rng{row.seed^0x1a5c5272e92db346ULL};reset();
        Pool v;v.reserve(L);
        auto perm=rng.perm();
        if(bank==1||bank==2){
            // Keep the fixed design intact if any of the twenty reserved tickets collides.
            do{
                reset();v.clear();perm=rng.perm();
                for(U x:temp[bank-1]){
                    U m=relabel(x,perm);if(!seen.add(m))break;
                    v.push_back(m);
                }
            }while(v.size()!=L);
        }else if(bank==7){
            Ten next;while(v.size()<L){
                if(!place(ideal,rng,next))continue;
                v.insert(v.end(),next.begin(),next.end());
            }
        }else{
            while(v.size()<L){
                U m=0;int i=int(v.size());
                if(bank==0)m=rng.draw();
                if(bank==3){
                    int rows=0;while(bits(rows)<6){
                        int r=rng.roll(9);if((rows>>r)&1)continue;
                        rows|=1<<r;m|=perm[r*5+rng.roll(5)];
                    }
                }
                if(bank==4){m=rng.draw();if(!disjoint(m))continue;}
                if(bank==5){
                    int n=i%3+2;
                    m=chooseBand(0,18,n,rng)|chooseBand(18,27,6-n,rng);
                }
                if(bank==6){
                    int a=0,b=i%28;
                    while(b>6-a){b-=7-a;a++;}
                    m=chooseBand(0,15,a,rng)|chooseBand(15,15,b,rng)|chooseBand(30,15,6-a-b,rng);
                }
                assert(bits(m)==6);
                if(seen.add(m))v.push_back(m);
            }
        }
        return v;
    }
};
struct Candidate{
    U m;int price,hard;
};
int pairCost(U x,U y){return cost[bits(x&y)]-400;}
struct Scores{
    vector<Candidate> v;
    Ten pack{};
    const Plan& plan;
    Scores(const Pool& g,const Plan& p):plan(p){
        v.reserve(L);
        int best=INT32_MAX,t=0;
        for(int i=0;i<L;i++){
            U m=g[i];int price=0,hard=0;
            for(U a:p.row.anchor){
                int z=bits(a&m);price+=cost[z]-400;hard+=z>=2?z*z:0;
            }
            v.push_back({m,price,hard});t+=price;
            if(i%10==9){if(t<best){best=t;copy_n(g.data()+i-9,10,pack.begin());}t=0;}
        }
        Rng rng{plan.row.seed^0x643d6e530cf454b7ULL};rng.shuffle(v);
    }
    // Equal-score ties use a common shuffle. Candidate loss accumulates exactly with each added game.
    Ten greedy(char type){
        Ten g{};
        vector<int> loss(L,0);
        if(type=='R'){for(int i=0;i<10;i++)g[i]=v[i].m;return g;}
        for(int j=0;j<10;j++){
            int best=INT32_MAX,pick=-1;
            for(int i=0;i<L;i++){
                int u=loss[i];if(u<0)continue;
                U m=v[i].m;
                if(j){
                    int s=bits(g[j-1]&m);
                    if(s>=2){loss[i]=-1;continue;}
                    u+=cost[s]-400;loss[i]=u;
                }
                int c=v[i].price;
                switch(type){
                    case 'S':c=u;break;
                    case 'A':c+=u;break;
                    case 'X':c+=4*u;break;
                    case 'M':c=j<5?u:2*c+u;break;
                    case 'L':c+=u+30000*v[i].hard;break;
                    default:assert(false);
                }
                if(c<best){pick=i;best=c;}
            }
            assert(pick>=0);g[j]=v[pick].m;
        }
        return g;
    }
    Ten swapRefine(Ten g){
        for(int it=0;it<6;it++){
            int delta=0,pos=-1;U replacement=0;
            int cur[10]{};
            for(int j=0;j<10;j++){
                cur[j]=plan.conflict(g[j]);
                for(int k=0;k<10;k++)if(j!=k)cur[j]+=pairCost(g[j],g[k]);
            }
            int cap=*max_element(cur,cur+10);
            for(auto a:v){
                if(a.price>=cap+delta)continue;
                int total=a.price,need=-1,over[10],j=0;
                for(;j<10;++j){
                    int z=bits(a.m&g[j]);
                    if(z>=2){if(need>=0)break;need=j;}
                    over[j]=cost[z]-400;total+=over[j];
                }
                if(j!=10)continue;
                for(int k=0;k<10;k++){
                    if(need>=0&&k!=need)continue;
                    int d=total-over[k]-cur[k];
                    if(d<delta){delta=d;pos=k;replacement=a.m;}
                }
            }
            if(pos<0)break;
            g[pos]=replacement;
        }
        return g;
    }
    Ten simulate(const Pool& missing){
        constexpr int WIDTH=384;constexpr int W=32;
        assert(missing.size()==64*W);
        array<array<U,W>,WIDTH> win{};
        auto promise=[&](int i){return v[i].price;};
        vector<int> idx(L);iota(idx.begin(),idx.end(),0);
        partial_sort(idx.begin(),idx.begin()+WIDTH/2,idx.end(),[&](int i,int j){
            return promise(i)<promise(j)||(promise(i)==promise(j)&&i<j);
        });
        int lower=WIDTH/2;
        for(int i=0;i<L&&lower<WIDTH;i++)if(find(idx.begin(),idx.begin()+WIDTH/2,i)==idx.begin()+WIDTH/2)idx[lower++]=i;
        for(int j=0;j<WIDTH;j++){
            U g=v[idx[j]].m;
            for(int t=0;t<W;t++){
                U z=0;
                for(int i=0;i<64;i++)z|=U(bits(g&missing[64*t+i])>=3)<<i;
                win[j][t]=z;
            }
        }
        Ten games{};array<U,W> known{};
        for(int k=0;k<10;k++){
            int best=INT32_MAX,who=-1;
            for(int j=0;j<WIDTH;j++){
                const auto& x=v[idx[j]];
                int c=x.price;
                bool ok=true;
                for(int z=0;z<k;z++){
                    int a=bits(x.m&games[z]);if(a>1){ok=false;break;}c+=cost[a]-400;
                }
                if(!ok)continue;
                int newhits=0;
                for(int t=0;t<W;t++)newhits+=bits(win[j][t]&~known[t]);
                c-=newhits*1200;
                if(c<best){who=j;best=c;}
            }
            assert(who>=0);games[k]=v[idx[who]].m;
            for(int t=0;t<W;t++)known[t]|=win[who][t];
        }
        return games;
    }
};
struct Record{
    Ten games;
};
struct Trial {
    array<Ten,NC> out{};
    array<array<U,2>,NB+1> fingerprints{};
};
struct Evolution{
    Ten holder{};int top=0;
    pair<Ten,Pool> next(Plan& plan){
        Rng rng{plan.row.seed^0x3b63e64cf286f08aULL};
        plan.reset();Pool raw;raw.reserve(L);Ten current{};int lowest=INT32_MAX;
        for(int i=0;i<1200;i++){
            Ten pattern=(i<200&&top)?holder:graph(rng,false);
            Ten g{};while(!plan.place(pattern,rng,g)){}
            raw.insert(raw.end(),g.begin(),g.end());
            int area=linearArea(g);if(area<top)continue;
            int loss=0;for(U m:g)loss+=plan.conflict(m);
            if(area>top||loss<lowest){
                top=area;holder=pattern;current=g;lowest=loss;
            }
        }
        assert(lowest<INT32_MAX&&top==linearArea(current));
        return {current,raw};
    }
};
array<U,2> hashCodes(const Pool& g){
    U x=0x10244812bbc78d92ULL,y=0x842108e8754bc321ULL;
    for(U m:g){x=(x^m)*1099511628211ULL;y^=(m+0x21444de670be67c5ULL+(y<<6)+(y>>2));}
    return {x,y};
}
Trial generate(const Row& r,Evolution& evo,vector<Pool>* saved=nullptr){
    Plan plan(r);Trial trial;
    Rng rng{r.seed^0x4f4c4c4543544956ULL};Pool missing;
    while(missing.size()<2048){U m=rng.draw();if(plan.disjoint(m))missing.push_back(m);}
    for(int i=0;i<NB;i++){
        auto g=plan.make(i);
        assert(g.size()==L);trial.fingerprints[i]=hashCodes(g);
        Scores sc(g,plan);
        Ten a{};
        for(int k=0;k<NS;k++){
            char c=SEL[k];
            auto z=c=='V'?sc.swapRefine(a):c=='Z'?sc.simulate(missing):sc.greedy(c);
            if(c=='A')a=z;
            if(c!='R')assert(linearArea(z)>0);
            trial.out[i*NS+k]=z;
        }
        if(i==7){
            trial.out[NS*NB]=sc.pack;
            Ten byseed;copy_n(g.data(),10,byseed.begin());trial.out[NS*NB+1]=byseed;
        }
        for(int j=0;j<NS;j++)for(U m:trial.out[i*NS+j])assert(seen.present(m));
        if(saved)saved->push_back(move(g));
    }
    auto [best,g]=evo.next(plan);
    trial.out.back()=best;trial.fingerprints.back()=hashCodes(g);
    if(saved)saved->push_back(move(g));
    for(const Ten& z:trial.out)for(int i=0;i<10;i++){
        U m=z[i];assert(bits(m)==6&&m<=FULL);
        assert(find(z.begin(),z.begin()+i,m)==z.begin()+i);
        assert(find(r.anchor.begin(),r.anchor.end(),m)==r.anchor.end());
    }
    return trial;
}
