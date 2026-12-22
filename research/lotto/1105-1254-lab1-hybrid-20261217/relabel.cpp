#define main import_first_stage
#include "hybrid.cpp"
#undef main
struct Secondary {
    array<Ten,15> g;
    array<Score,15> s;
    array<int,4> selected;
    array<int,4> fallback;
    array<U,2> fp;
};
static_assert(sizeof(Secondary)==1368);
constexpr int rix[7]={0,2,3,4,5,6,7};
struct Third {
    array<Ten,10> g;
    array<Score,10> s;
    array<int,4> selected;
    array<U,2> fp;
};
static_assert(sizeof(Third)==912);
struct Graph {
    U adj[45]{};
    int deg[45]{};
    Ten g;
    Graph(Ten x):g(x){
        for(U m:g)for(U q=m;q;q&=q-1){
            int i=low(q);adj[i]|=m^(U(1)<<i);deg[i]++;
        }
        for(int i=0;i<45;i++)assert(bits(adj[i])==5*deg[i]);
    }
    void apply(int a,int b){
        U x=U(1)<<a,y=U(1)<<b,flip=x|y;
        U u=adj[a]&~y,v=adj[b]&~x;
        for(U s=u^v;s;s&=s-1)adj[low(s)]^=flip;
        adj[a]=v|(adj[a]&y);adj[b]=u|(adj[b]&x);
        swap(deg[a],deg[b]);
        for(U& m:g)if(bits(m&flip)==1)m^=flip;
    }
};
struct PairSearch{
    Plan& pl;
    Rng rng;
    Pool pool;
    U adj[45][4]{};
    int price[45]{};
    int penalty=cost[2]-7000;
    void setup(){
        pl.reset();pool.reserve(L);
        for(int i=0;i<45;i++){
            price[i]=3300*pl.freq[i];
            for(int j=0;j<45;j++)for(int k=0;k<min(4,pl.dual[i][j]);k++)adj[i][k]|=U(1)<<j;
        }
    }
    inline int overlap(int i,U z)const{
        return bits(z&adj[i][0])+bits(z&adj[i][1])+bits(z&adj[i][2])+bits(z&adj[i][3]);
    }
    inline int diff(const Graph& st,int a,int b)const{
        U x=st.adj[a]&~(U(1)<<b),y=st.adj[b]&~(U(1)<<a);
        return (st.deg[a]-st.deg[b])*(price[b]-price[a])+penalty*(
            overlap(a,y)+overlap(b,x)-overlap(a,x)-overlap(b,y));
    }
    void include(const Ten& g){
        for(U m:g)if(seen.add(m))pool.push_back(m);
        assert(pool.size()<=L);
    }
    int loss(const Ten& g)const{
        int n=0;for(U m:g){if(!pl.disjoint(m))return INT32_MAX;n+=pl.conflict(m);}return n;
    }
    Ten assign(Ten g){
        int uses[45]{};for(U m:g)for(;m;m&=m-1)++uses[low(m)];
        auto order=pl.sparse,balls=pl.sparse;
        rng.shuffle(order);
        for(int i=0;i<45;){
            int j=i+1;while(j<45&&pl.freq[balls[i]]==pl.freq[balls[j]])++j;
            for(int k=j-1;k>i;k--)swap(balls[k],balls[i+rng.roll(k-i+1)]);
            i=j;
        }
        array<U,45> perm{};int pos=0;
        for(int k=10;k>=1;k--)for(int i:order)if(uses[i]==k)perm[i]=U(1)<<balls[pos++];
        for(U& m:g)m=relabel(m,perm);
        return g;
    }
    Ten improve(Ten src){
        int best=loss(src);
        Ten winning=src;include(src);assert(best<INT32_MAX);
        for(int j=0;j<6;j++){
            Graph st(j?assign(src):src);
            for(int it=0;it<72;it++){
                int a=rng.roll(45);
                if(it%3){
                    for(int k=0;k<45;k++){
                        int w=(a+k)%45;
                        if(adj[w][0]&st.adj[w]){a=w;break;}
                    }
                }
                int val=INT32_MAX,b=-1;
                int origin=rng.roll(45);
                for(int t=0;t<45;t++){
                    int k=(t+origin)%45;
                    if(k==a||(!st.deg[a]&&!st.deg[k]))continue;
                    int d=diff(st,a,k);
                    if(d<val){val=d;b=k;}
                }
                if(b<0||val>7500||(val>0&&rng.roll(5)))continue;
                st.apply(a,b);
                if(val<=0){
                    int actual=loss(st.g);
                    if(actual<INT32_MAX&&(actual<best||it%12==0))include(st.g);
                    if(actual<best){best=actual;winning=st.g;}
                }
            }
        }
        assert(linearArea(winning)==linearArea(src));return winning;
    }
    void run(Third& out,const Result& primary,const Secondary& ancestor,int& floor){
        setup();
        include(primary.g[1]);include(primary.g[2]);
        for(int j=0;j<7;j++)out.g[j]=improve(ancestor.g[rix[j]]);
        while(pool.size()<L){U x=rng.draw();if(pl.disjoint(x)&&seen.add(x))pool.push_back(x);}
        out.fp=hashCodes(pool);
        List bank(pool,pl);
        bank.v.erase(remove_if(bank.v.begin(),bank.v.end(),[&](const auto& v){return !pl.disjoint(v.m);}),bank.v.end());
        Exclusion ref;ref.attach(pl.row.anchor);
        for(int j=0;j<7;j++){
            int pid=rix[j];auto before=ancestor.s[pid];
            Ten& g=out.g[j];
            Ten alt=bank.refine(g,1,before.a,true);
            if(linearArea(alt)==before.a)g=alt;
            assert(linearArea(g)==before.a);
            for(U x:g)assert(seen.present(x)&&pl.disjoint(x));
            Exclusion ev=ref;ev.attach(g);
            int q=ev.exact();
            if(q<=before.j){g=ancestor.g[pid];out.s[j]=before;}
            else out.s[j]={before.a,q};
        }
        for(int j=7;j<10;j++){
            int target=j==8?primary.value[2].a:j==9?floor:0;
            int idx=-1,score=-1;
            for(int i=0;i<(j==9?7:9);i++){
                Score v=i<7?out.s[i]:primary.value[i-6];
                if(v.a>=target&&v.j>score){
                    score=v.j;idx=i;out.g[j]=(i<7?out.g[i]:primary.g[i-6]);out.s[j]=v;
                }
            }
            assert(idx>=0);
            out.selected[j-7]=idx;
            if(j==9)floor=out.s[j].a;
        }
    }
};
int main(int argc,char**argv){
    assert(argc==4);tables();int p=stoi(argv[1]);string tag=to_string(p);
    string base="../1105-1254-lab1-coverage-20261217/";if(p>3000)base+="extra/";
    ifstream in(base+"fixed/"+tag+".tsv"),prior("runs/"+tag+".dat",ios::binary),anc("secondary/"+tag+".dat",ios::binary);
    assert(in&&prior&&anc&&!filesystem::exists(argv[2])&&!filesystem::exists(argv[3]));
    ofstream file(argv[2],ios::binary),raw(argv[3],ios::binary);assert(file&&raw);
    int floor=0;
    for(int r=1105;r<=1254;r++){
        Row row{};string line;assert(getline(in,line));istringstream stream(line);
        stream>>row.r>>row.p>>row.seed;for(U& m:row.anchor)stream>>m;
        assert(stream&&row.r==r&&row.p==p);
        Result parent;assert(prior.read((char*)&parent,sizeof(parent)));
        Secondary member;assert(anc.read((char*)&member,sizeof(member)));
        Plan pl(row);PairSearch eng{pl,Rng{row.seed^0xCAC019BDCDE26B82ULL}};
        Third out{};eng.run(out,parent,member,floor);
        emit(file,out);raw.write((char*)eng.pool.data(),8*L);
    }
    file.close();raw.close();assert(file&&raw);
}
