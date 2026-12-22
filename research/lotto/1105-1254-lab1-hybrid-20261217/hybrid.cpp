#include "../1105-1254-lab1-coverage-20261217/pool.hpp"
#include "../1105-1254-lab1-coverage-20261217/exact.hpp"
constexpr int GROUPS=8, N=29;
struct Score{int a,j;};
struct Result {
    array<Ten,N> g{};
    array<Score,N> value{};
    array<int,5> selection{};
    array<int,3> fallback{};
    array<U,2> thash{},mhash{};
};
static_assert(sizeof(Result)==N*88+64);
int edges(const Ten& g){
    int e=0;
    for(int i=0;i<10;i++) for(int j=0;j<i;j++) {
        int c=bits(g[i]&g[j]);assert(c<=1);e+=c;
    }
    return e;
}
// A repeated ball connects two or three tickets, without repeating any pair of ticket indices.
Ten structure(int e,Rng& rng){
    for(int attempt=0;attempt<1000;attempt++){
        Ten t{};int m=0;
        int min3=max(0,(2*e-60+2)/3),max3=min({e/3,min3+4,e-15});
        int threes=min3+rng.roll(max3-min3+1);
        int shared=e-2*threes;
        for(;m<shared;m++){
            int best=1000,i=-1,j=-1,k=-1;
            for(int r=0;r<36;r++){
                int x=rng.roll(10),y=rng.roll(10),z=(m<threes)?rng.roll(10):-1;
                if(x==y||x==z||y==z||(t[x]&t[y])||bits(t[x])>=6||bits(t[y])>=6)continue;
                if(z>=0&&(((t[x]|t[y])&t[z])||bits(t[z])>=6))continue;
                int u=bits(t[x])+bits(t[y])+(z>=0?bits(t[z]):0);
                if(u<best){i=x;j=y;k=z;best=u;}
                if(r>=(e<25?1:4))break;
            }
            if(i<0)break;
            U b=U(1)<<m;t[i]|=b;t[j]|=b;if(k>=0)t[k]|=b;
        }
        if(m!=shared)continue;
        for(U& x:t)while(bits(x)<6){assert(m<45);x|=U(1)<<m++;}
        assert(edges(t)==e);return t;
    }
    throw runtime_error("no linear template");
}
struct Assigned {
    Ten t{};int a=0,price=INT32_MAX;
};
struct Engine{
    const Plan& plan;
    Rng rng;
    inline int loss(U m)const{
        int v=0;
        for(U a:plan.row.anchor){int c=bits(a&m);v+=cost[c]-400+(c>=3?500000:0);}
        return v;
    }
    // Swap the labels of two balls globally. This leaves the ten-game area unchanged.
    Assigned place(const Ten& shape,int salt){
        int used[45]{},cnt[45]{};
        for(int i=0;i<10;i++)for(U m=shape[i];m;m&=m-1){++cnt[low(m)];used[low(m)]|=1<<i;}
        int area=linearArea(shape);
        for(int tries=0;tries<900;tries++){
            array<int,45> labels=plan.sparse,idx{};
            iota(idx.begin(),idx.end(),0);rng.shuffle(idx);
            int positions[45],z=0;
            for(int d=10;d>=0;d--)for(int i:idx)if(cnt[i]==d)positions[z++]=i;
            assert(z==45);
            int noise=(tries>6?50:(salt%4==0?3:12));
            for(int j=0;j<noise;j++){int a=rng.roll(45),b=rng.roll(45);swap(labels[a],labels[b]);}
            array<U,45> p{};int who[45]{};
            for(int j=0;j<45;j++){
                int k=positions[j];p[k]=U(1)<<labels[j];who[labels[j]]=used[k];
            }
            Assigned out;out.a=area;out.price=0;int price[10];
            for(int i=0;i<10;i++){
                out.t[i]=relabel(shape[i],p);
                out.price+=price[i]=loss(out.t[i]);
            }
            for(int s=0;s<32;s++){
                int a=rng.roll(45),b=rng.roll(45),mask=who[a]^who[b];
                if(!mask)continue;
                U flip=(U(1)<<a)|(U(1)<<b);int delta=0,changed[10];
                for(int q=mask;q;q&=q-1){
                    int i=low(q);changed[i]=loss(out.t[i]^flip);delta+=changed[i]-price[i];
                }
                if(delta>=0)continue;
                for(int q=mask;q;q&=q-1){
                    int i=low(q);out.t[i]^=flip;price[i]=changed[i];
                }
                swap(who[a],who[b]);out.price+=delta;
            }
            bool ok=true;
            for(int i=0;i<10;i++)if(price[i]>=500000||seen.present(out.t[i])){ok=false;break;}
            if(!ok)continue;
            for(U m:out.t)assert(seen.add(m));
            return out;
        }
        throw runtime_error("placement attempt limit");
    }
};
struct List{
    vector<Candidate> v;
    const Plan& plan;
    List(const Pool& pool,const Plan& p):plan(p){
        v.reserve(L);
        for(U x:pool)v.push_back({x,plan.conflict(x),0});
        Rng rng{plan.row.seed^0x48627091AA817CEBULL};
        rng.shuffle(v);
        stable_sort(v.begin(),v.end(),[](const auto& a,const auto& b){return a.price<b.price;});
    }
    Ten greedy(int weight)const{
        Ten g{};
        for(int j=0;j<10;j++){
            int best=INT32_MAX;U chosen=0;
            for(auto a:v){
                if(a.price>=best)break;
                int c=a.price;
                for(int k=0;k<j;k++){
                    int z=bits(a.m&g[k]);
                    if(z>=2){c=INT32_MAX;break;}
                    c+=weight*z*3300;
                }
                if(c<best){best=c;chosen=a.m;}
            }
            assert(chosen);g[j]=chosen;
        }
        return g;
    }
    Ten refine(Ten g,int weight,int minArea,bool lockEdges)const{
        for(int it=0;it<6;it++){
            int price[10]{},degree[10]{},cap=0,delta=0,which=-1;U repl=0;
            for(int i=0;i<10;i++){
                for(int j=0;j<10;j++)if(i!=j)degree[i]+=bits(g[i]&g[j]);
                price[i]=plan.conflict(g[i])+weight*3300*degree[i];
                cap=max(cap,price[i]);
            }
            for(auto a:v){
                if(a.price>=cap+delta)break;
                int links=0,required=-1,ov[10],j=0;
                for(;j<10;j++){
                    int c=bits(a.m&g[j]);ov[j]=c;links+=c;
                    if(c>=2){if(required>=0)break;required=j;}
                }
                if(j<10)continue;
                for(int k=0;k<10;k++){
                    if((required>=0&&required!=k)||(lockEdges&&links-ov[k]!=degree[k]))continue;
                    int d=a.price+(links-ov[k])*3300*weight-price[k];
                    if(d>=delta)continue;
                    if(minArea){Ten temp=g;temp[k]=a.m;if(linearArea(temp)<minArea)continue;}
                    which=k;repl=a.m;delta=d;
                }
            }
            if(which<0)break;
            g[which]=repl;
        }
        return g;
    }
};
struct Memory {
    array<Ten,16> saved{};
    array<int,16> floor{};
    int lower[3]{};
};
void rowrun(const Row& row,const Ten& fit,const Ten& dv,const array<U,2>& reference,Memory& mem,
            ostream& file,ostream& banks){
    Plan plan(row);
    Result out{};auto& g=out.g;auto& s=out.value;
    g[0]=row.old;g[1]=fit;g[2]=dv;
    Engine e{plan,Rng{row.seed^0x7BC4E1D3C9AF215DULL}};
    Pool t;t.reserve(L);plan.reset();
    int garea=linearArea(fit);assert(edges(fit)==15);
    for(int b=0;b<GROUPS;b++){
        int edge=15+3*b;
        Assigned winners[2];
        int first=2*b;
        for(int i=0;i<150;i++){
            Ten model;
            int ix=first+(i%2);
            if(i<84&&mem.floor[ix])model=mem.saved[ix];
            else if(b==0&&i<114)model=fit;
            else model=structure(edge,e.rng);
            auto pack=e.place(model,i);
            t.insert(t.end(),pack.t.begin(),pack.t.end());
            for(int j=0;j<2;j++){
                if(pack.a<mem.floor[first+j]||(!b&&pack.a<garea))continue;
                auto& w=winners[j];
                if(pack.price<w.price||(pack.price==w.price&&pack.a>w.a))w=pack;
            }
        }
        for(int j=0;j<2;j++){
            auto& w=winners[j];assert(w.a&&edges(w.t)==edge);
            g[3+first+j]=w.t;
        }
    }
    assert(t.size()==L);out.thash=hashCodes(t);
    List ts(t,plan);
    for(int b=0;b<16;b++){
        Ten& z=g[3+b];
        if(b&1)z=ts.refine(z,1,linearArea(z),true);
        int a=linearArea(z);assert(a>=mem.floor[b]&&edges(z)==15+3*(b/2));
        for(U m:z)assert(seen.present(m)&&plan.disjoint(m));
        mem.saved[b]=z;mem.floor[b]=a;
    }
    Pool d=plan.make(4);assert(hashCodes(d)==reference);
    for(U m:dv)assert(seen.present(m));
    Pool mix;mix.reserve(L);plan.reset();
    auto put=[&](U m){if(seen.add(m))mix.push_back(m);};
    for(int j=1;j<=18;j++)for(U m:g[j])put(m);
    for(auto v:ts.v){if(mix.size()==6000)break;put(v.m);}
    for(U m:d){if(mix.size()==L)break;put(m);}
    assert(mix.size()==L);out.mhash=hashCodes(mix);
    List ms(mix,plan);
    for(int j=0;j<3;j++){int w=1<<j;g[19+j]=ms.refine(ms.greedy(w),w,0,false);}
    g[22]=ms.refine(dv,1,linearArea(dv),false);
    g[23]=ms.refine(fit,1,10*SINGLE-45*400-3300*24,false);
    Exclusion anchor;anchor.attach(row.anchor);
    for(int i=0;i<=23;i++){
        if(i)for(U x:g[i])assert(find(mix.begin(),mix.end(),x)!=mix.end());
        s[i].a=i?linearArea(g[i]):single(g[i]);
        Exclusion all=anchor;all.attach(g[i]);s[i].j=all.exact();
    }
    for(int i=24;i<29;i++){
        int ix=i-24,best=-1,score=-1;
        int lower=i<26?0:mem.lower[i-26];
        if(i==27)lower=max(lower,s[2].a);
        if(i==28)lower=max(lower,s[1].a);
        for(int j=(i<26?1:3);j<=(i<26?23:18);j++){
            if(s[j].a<lower)continue;
            int val=s[j].j+(i==25?s[j].a:0);
            if(val>score||(val==score&&s[j].a>s[best].a)){score=val;best=j;}
        }
        if(best<0){
            assert(i==27||i==28);out.fallback[i-26]=1;best=3;
            for(int j=4;j<=18;j++)if(s[j].a>s[best].a)best=j;
        }
        if(i>=26){assert(s[best].a>=mem.lower[i-26]);mem.lower[i-26]=s[best].a;}
        g[i]=g[best];s[i]=s[best];out.selection[ix]=best;
    }
    emit(file,out);
    for(auto& pool:{&t,&mix})banks.write((const char*)pool->data(),sizeof(U)*L);
}
int main(int argc,char**argv){
    assert(argc==4);tables();
    int p=stoi(argv[1]);string tag=to_string(p);
    string base="../1105-1254-lab1-coverage-20261217/";
    if(p>3000)base+="extra/";
    ifstream chosen(base+"chosen/"+tag+".bin",ios::binary),hashes(base+"chosen/"+tag+".pool",ios::binary);
    ifstream fit(base+"fit/"+tag+".bin",ios::binary),in(base+"fixed/"+tag+".tsv");
    assert(chosen&&hashes&&fit&&in);
    assert(!filesystem::exists(argv[2])&&!filesystem::exists(argv[3]));
    ofstream out(argv[2],ios::binary),raw(argv[3],ios::binary);
    assert(out&&raw);Memory mem;
    auto start=chrono::steady_clock::now();
    for(int r=1105;r<=1254;r++){
        string line;assert(getline(in,line));istringstream stream(line);
        Row row{};stream>>row.r>>row.p>>row.seed;
        for(U& m:row.anchor)stream>>m;
        for(U& m:row.old)stream>>m;
        assert(stream&&row.r==r&&row.p==p&&row.seed==((0x4449524543543235ULL+U(p)*0x1D2BA63ULL)^(U(r)*1000003ULL)));
        array<Ten,67> cand{};array<array<U,2>,9> h{};
        Ten ft;assert(chosen.read((char*)&cand,sizeof(cand)));
        assert(hashes.read((char*)&h,sizeof(h)));
        assert(fit.read((char*)&ft,sizeof(ft)));fit.seekg(96,ios::cur);
        rowrun(row,ft,cand[38],h[4],mem,out,raw);
    }
    out.close();raw.close();assert(out&&raw);
    cout<<p<<" "<<chrono::duration<double>(chrono::steady_clock::now()-start).count()<<endl;
}
