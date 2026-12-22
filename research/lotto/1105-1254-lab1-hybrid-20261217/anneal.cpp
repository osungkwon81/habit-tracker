#define main main_from_first_stage
#include "hybrid.cpp"
#undef main
using namespace std;
constexpr int EW=15;
constexpr int targets[11]={15,21,24,27,29,30,31,32,33,34,36};
struct Secondary{
    array<Ten,EW> g;
    array<Score,EW> s;
    array<int,4> selected;
    array<int,4> fallback;
    array<U,2> fp;
};
static_assert(sizeof(Secondary)==EW*88+48);
struct Archive{array<Ten,11> record{};int floor[EW]{};};
struct Search {
    Plan& pl;
    Rng rng;
    Pool store;
    Assigned best;
    int bound,edge;
    int multiplier[45]{};
    int loss(U m)const{
        int s=0;
        for(U x:pl.row.anchor){int z=bits(x&m);s+=cost[z]-400+(z>=3?500000:0);}
        return s;
    }
    void include(const Ten& g){
        for(U m:g)if(seen.add(m))store.push_back(m);
        assert(store.size()<=L);
    }
    void consider(const Ten& g,int price){
        if(price>best.price)return;
        int a=linearArea(g);
        if(a<bound||(a==best.a&&price==best.price))return;
        if(price<best.price||a>best.a){best={g,a,price};}
    }
    // Among degree profiles with the requested number of shared pairs, minimize
    // the frequency dot product before imposing the per-ticket restrictions.
    pair<int,int> profile(){
        int val=INT32_MAX,tt=0,qq=0;
        for(int q=0;q<=1;q++)for(int t=0;t<=9;t++){
            int two=edge-3*t-6*q,one=60-2*two-3*t-4*q;
            if(one<0||two<0||one+two+t+q>45)continue;
            int cost=0,n=0;
            for(int i=0;i<one+two+t+q;i++){
                n=(i<q)?4:(i<q+t)?3:(i<q+t+two)?2:1;
                cost+=n*pl.freq[pl.sparse[i]];
            }
            if(cost<val||(cost==val&&rng.roll(4)==1)){val=cost;tt=t;qq=q;}
        }
        assert(val<INT32_MAX);
        return {tt,qq};
    }
    Ten propose(pair<int,int> target){
        auto [t,q]=target;
        int two=edge-3*t-6*q;
        for(int a=0;a<8;a++){
            Ten v{};int n=0;
            for(;n<q+t+two;n++){
                int degree=(n<q?4:n<q+t?3:2);
                int list[4]{},step=0;U used=0;
                for(;step<degree;step++){
                    int p=-1,b=7;
                    int start=rng.roll(10);
                    for(int k=0;k<10;k++){
                        int i=(start+k)%10;
                        int c=bits(v[i]);
                        if(c>=6||c>=b||(v[i]&used)||find(list,list+step,i)!=list+step)continue;
                        b=c;p=i;
                    }
                    if(p<0)break;
                    list[step]=p;used|=v[p];
                }
                if(step<degree)break;
                for(int j=0;j<degree;j++)v[list[j]]|=U(1)<<n;
            }
            if(n!=q+t+two)continue;
            for(U& m:v)while(bits(m)<6){assert(n<45);m|=U(1)<<n++;}
            assert(edges(v)==edge);return v;
        }
        return structure(edge,rng);
    }
    Ten rename(const Ten& g){
        int uses[45]{};
        for(U m:g)for(;m;m&=m-1)uses[low(m)]++;
        auto ix=pl.sparse,labels=pl.sparse;rng.shuffle(ix);
        for(int i=0;i<45;){
            int j=i+1;while(j<45&&pl.freq[labels[i]]==pl.freq[labels[j]])j++;
            for(int k=j-1;k>i;k--)swap(labels[k],labels[i+rng.roll(k-i+1)]);
            i=j;
        }
        int pos=0;array<U,45> mapping{};
        for(int d=10;d>=1;d--)for(int i:ix)if(uses[i]==d)mapping[i]=U(1)<<labels[pos++];
        Ten out{};for(int i=0;i<10;i++)out[i]=relabel(g[i],mapping);
        return out;
    }
    void improve(Ten g,int steps,bool keep){
        int val[10],total=0;
        for(int i=0;i<10;i++)total+=val[i]=loss(g[i]);
        bool valid=true;for(int q:val)valid&=q<500000;
        if(valid)consider(g,total);
        for(int it=0;it<steps;it++){
            int i=rng.roll(10),j=rng.roll(10);
            if(it%4!=0){
                int big=0;
                for(int k=0;k<10;k++){
                    int n=(k+i)%10;
                    int score=val[n];
                    for(U s=g[n];s;s&=s-1)score-=multiplier[low(s)];
                    if(score>big){i=n;big=score;break;}
                }
            }
            auto ball=[&](U x){int a=rng.roll(bits(x));while(a-->0)x&=x-1;return low(x);};
            int a=ball(g[i]);
            bool global=(it%3!=0||keep);
            int b=global?rng.roll(45):ball(g[j]);
            if(a==b)continue;
            U sw=(U(1)<<a)|(U(1)<<b);
            int mask=0;
            if(global){
                for(int k=0;k<10;k++)if(bits(g[k]&sw)==1)mask|=1<<k;
            }else{
                if(i==j||bits(g[i]&sw)!=1||bits(g[j]&sw)!=1)continue;
                U p=g[i]^sw,q=g[j]^sw;bool possible=true;
                for(int k=0;k<10;k++)if(i!=k&&j!=k&&(bits(g[k]&p)>1||bits(g[k]&q)>1)){possible=false;break;}
                if(!possible)continue;
                mask=(1<<i)|(1<<j);
            }
            if(!mask)continue;
            int delta=0,change[10];
            for(int x=mask;x;x&=x-1){
                int k=low(x);change[k]=loss(g[k]^sw);delta+=change[k]-val[k];
            }
            if(delta>0&&(it>=steps*2/3||delta>13000||rng.roll(7)!=0))continue;
            for(int x=mask;x;x&=x-1){
                int k=low(x);g[k]^=sw;val[k]=change[k];
            }
            total+=delta;valid=true;
            for(int k=0;k<10;k++)if(val[k]>=500000){valid=false;break;}
            if(valid&&delta<=0)consider(g,total);
        }
        if(valid)include(g);
    }
    void get(Archive& mem,Secondary& out,const Result& prev){
        pl.reset();store.reserve(L);
        include(prev.g[1]);include(prev.g[2]);
        for(int i=0;i<45;i++)multiplier[i]=3300*pl.freq[i];
        for(int ix=0;ix<11;ix++){
            edge=targets[ix];best=Assigned();bound=mem.floor[ix];
            if(ix==0)bound=max(bound,prev.value[1].a);
            if((edge-15)%3==0){
                int start=3+2*((edge-15)/3);
                for(int k=start;k<=start+1;k++){
                    include(prev.g[k]);improve(prev.g[k],140,false);
                }
            }
            for(int n=0;n<14||!best.a;n++){
                if(n>200)throw runtime_error("preserved shape placement");
                Ten m;
                if(n>=14&&mem.floor[ix]>=bound&&mem.floor[ix])m=mem.record[ix];
                else if(ix==0&&n>=14)m=prev.g[1];
                else if(n%3==0&&mem.floor[ix])m=mem.record[ix];
                else if(ix==0&&n%3==1)m=prev.g[1];
                else if(n%3==1)m=structure(edge,rng);
                else m=propose(profile());
                improve(rename(m),180,n%3==0||n>=14);
            }
            include(best.t);
            assert(edges(best.t)==edge&&best.a>=bound);
            out.g[ix]=best.t;
        }
        // Fill the remaining slots with disjoint D proposals, then allow each
        // constrained design to draw replacements from the complete 12,000.
        Rng rr{pl.row.seed^0x3c77c183dadf320aULL};
        while(store.size()<L){U m=rr.draw();if(pl.disjoint(m)&&seen.add(m))store.push_back(m);}
        out.fp=hashCodes(store);
        List all(store,pl);
        all.v.erase(remove_if(all.v.begin(),all.v.end(),[&](auto x){return !pl.disjoint(x.m);}),all.v.end());
        Exclusion anchor;anchor.attach(pl.row.anchor);
        for(int i=0;i<11;i++){
            Ten g=all.refine(out.g[i],1,linearArea(out.g[i]),true);
            int a=linearArea(g);
            assert(edges(g)==targets[i]&&a>=mem.floor[i]&&(!i?a>=prev.value[1].a:true));
            for(U m:g)assert(seen.present(m)&&pl.disjoint(m));
            mem.floor[i]=a;mem.record[i]=g;out.g[i]=g;
            Exclusion both=anchor;both.attach(g);
            out.s[i]={a,both.exact()};
        }
        for(int i=11;i<15;i++){
            int minimum=mem.floor[i];int best=-1;
            if(i==13)minimum=max(minimum,prev.value[2].a);
            if(i==14)minimum=max(minimum,prev.value[1].a);
            int score=-1;
            for(int j=0;j<11;j++){
                if(out.s[j].a>=minimum&&out.s[j].j>score){best=j;score=out.s[j].j;}
            }
            if(best<0){
                assert(i>=13);out.fallback[i-11]=1;best=0;
                for(int j=1;j<11;j++)if(out.s[j].a>out.s[best].a)best=j;
            }
            out.g[i]=out.g[best];out.s[i]=out.s[best];
            if(i==11)for(int j=1;j<=2;j++)if(prev.value[j].j>out.s[i].j){
                best=10+j;out.g[i]=prev.g[j];out.s[i]=prev.value[j];
            }
            if(i>11){assert(out.s[i].a>=mem.floor[i]);mem.floor[i]=out.s[i].a;}
            out.selected[i-11]=best;
        }
    }
};
int main(int argc,char**argv){
    assert(argc==4);tables();
    int p=stoi(argv[1]);string tag=to_string(p);
    string base="../1105-1254-lab1-coverage-20261217/";
    if(p>3000)base+="extra/";
    ifstream in(base+"fixed/"+tag+".tsv"),prior("runs/"+tag+".dat",ios::binary);
    assert(in&&prior&&!filesystem::exists(argv[2])&&!filesystem::exists(argv[3]));
    ofstream file(argv[2],ios::binary),raw(argv[3],ios::binary);assert(file&&raw);
    Archive mem;
    auto start=chrono::steady_clock::now();
    for(int r=1105;r<=1254;r++){
        Row row{};string line;assert(getline(in,line));istringstream stream(line);
        stream>>row.r>>row.p>>row.seed;
        for(U& m:row.anchor)stream>>m;
        assert(stream&&row.r==r&&row.p==p);
        Result parent;assert(prior.read((char*)&parent,sizeof(parent)));
        Plan pl(row);Search engine{pl,Rng{row.seed^0x3FADD0BB91E7D19FULL}};
        Secondary out{};engine.get(mem,out,parent);
        emit(file,out);raw.write((char*)engine.store.data(),8*L);
    }
    file.close();raw.close();assert(file&&raw);
    cout<<p<<" "<<chrono::duration<double>(chrono::steady_clock::now()-start).count()<<endl;
}
