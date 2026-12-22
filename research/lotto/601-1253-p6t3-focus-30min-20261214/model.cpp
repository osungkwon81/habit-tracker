constexpr int types=6,filters=6,methods=7;
using Money=long long;
struct Metric {
    static constexpr int c[6]={0,3300,6900,470,3606,1140};
    std::vector<uint16_t> count[6];
    std::vector<uint8_t> exists;
    Money cost=0;
    Metric():exists(D){
        for(int j=1;j<6;j++)count[j].resize(choose[45][j]);
    }
    static int number(Mask m){
        int r=0,k=1;
        while(m){r+=choose[firstBit(m)][k++];m&=m-1;}
        return r;
    }
    template<int change,int k=1,int depth=5> inline int eval(Mask g,int off=0){
        int sum=0;
        while(g){
            int rank=off+choose[firstBit(g)][k];g&=g-1;
            auto& v=count[k][rank];
            if constexpr(change<0)--v;
            sum+=c[k]*v;
            if constexpr(change>0)++v;
            if constexpr(k<depth)sum+=eval<change,k+1,depth>(g,rank);
        }
        return sum;
    }
    void add(Mask g){
        int n=number(g);
        assert(bits(g)==6 && g<=full && exists[n]==0);exists[n]=1;
        cost+=eval<1>(g);
    }
    void remove(Mask g){
        int n=number(g);assert(exists[n]);exists[n]=0;
        cost-=eval<-1>(g);
    }
    void fill(const Deck& d){assert(cost==0);for(auto m:d)add(m);}
    void clear(const Deck& d){for(auto m:d)remove(m);assert(cost==0);}
    double variance()const{
        constexpr double mean=12000.0*one/D;
        return mean+2.*(cost+400LL*12000*11999/2)/D-mean*mean;
    }
    template<int depth> void improve(Deck& d,Mask seed,int budget,bool preserve){
        Random rng{seed};
        int jobs[E];std::iota(jobs,jobs+E,0);shufflePart(jobs,E,rng);
        Money initial=cost;
        for(auto b:jobs){
            Mask* p=d.data()+10*b;
            Mask seen=0,repeated=0;
            Money current[10];
            for(int j=0;j<10;j++){
                remove(p[j]);repeated|=seen&p[j];seen|=p[j];
            }
            assert(seen==full && bits(repeated)==15);
            for(int j=0;j<10;j++)current[j]=eval<0,1,depth>(p[j]);
            for(int z=0;z<budget;z++){
                Mask a=ball(rng.roll(45)),b=ball(rng.roll(45));
                if(a==b || (preserve && !!(a&repeated)!=!!(b&repeated)))continue;
                Mask flip=a|b;
                Money diff=0,nextCost[4];int n=0,ix[4];bool ok=true;
                for(int i=0;i<10;i++)if(bits(p[i]&flip)==1){
                    Mask m=p[i]^flip;
                    if(exists[number(m)]){ok=false;break;}
                    ix[n]=i;nextCost[n]=eval<0,1,depth>(m);
                    diff+=nextCost[n++]-current[i];
                }
                if(ok && diff<0){
                    for(int j=0;j<n;j++){
                        p[ix[j]]^=flip;current[ix[j]]=nextCost[j];
                    }
                    if(bits(repeated&flip)==1)repeated^=flip;
                }
            }
            for(int j=0;j<10;j++)add(p[j]);
        }
        if constexpr(depth==5)assert(cost<=initial);
        if(preserve)for(auto x:count[1])assert(x==1600);
    }
};
void fixedCounts(Deck& deck,Mask seed){
    Unique used;auto load=std::make_unique<Load>();
    Random rng{seed^0x7061636b65743431ull};
    for(int p=0;p<E;p+=3){
        int t[45];std::iota(t,t+45,0);shufflePart(t,45,rng);
        for(int size=0;size<3;size++){
            Mask twice=0;for(int i=0;i<15;i++)twice|=ball(t[15*size+i]);
            int low=INT_MAX;Set final{};
            for(int j=0;j<5;){
                auto a=packet(rng,twice);
                if(std::any_of(a.begin(),a.end(),[&](Mask v){return present(used,v);}))continue;
                j++;int val=0;for(Mask v:a)val+=load->value<false>(v,true);
                if(val<low){low=val;final=a;}
            }
            for(int j=0;j<10;j++){
                Mask m=final[j];assert(used.add(m));deck[10*(p+size)+j]=m;load->value<true>(m,true);
            }
        }
    }
    for(int j:load->singles)assert(j==1600);
}
struct PacketRanks{
    const Ranked& src;
    int total[E]{},floor[E],shape[E]{},lag[E]{},hot[E]{};
    Mask repeated[E]{};
    explicit PacketRanks(const Ranked& r):src(r){
        for(int b=0;b<E;b++){
            int minimum=INT_MAX;Mask all=0;
            for(int i=10*b;i<10*b+10;i++){
                auto& u=r.f[i];
                total[b]+=u.total;minimum=std::min(minimum,u.total);
                shape[b]+=u.shape*3+u.spread*2;
                lag[b]+=u.delay+2*u.opposite;
                hot[b]+=u.data;
                repeated[b]|=all&u.mask;all|=u.mask;
            }
            floor[b]=5*minimum+total[b]/2;
            assert(all==full && bits(repeated[b])==15);
        }
    }
    void order(int* a,const int* points,int k)const{
        std::iota(a,a+E,0);
        std::partial_sort(a,a+k,a+E,[&](int x,int y){return points[x]!=points[y]?points[x]>points[y]:x<y;});
    }
    void select(int id,int* target)const{
        int a[E];
        if(id==0 || id==1 || id==5){
            order(a,id==0?total:id==1?floor:shape,26);std::copy_n(a,26,target);
        }else if(id==2){
            order(a,total,E);
            Random rng{src.seed^0x545242414e443026ull};
            int j=0;
            auto part=[&](int first,int length,int n){
                for(int i=0;i<n;i++){
                    int l=i*length/n,hi=(i+1)*length/n;
                    target[j++]=a[first+l+rng.roll(hi-l)];
                }
            };
            part(0,32,8);part(32,228,10);part(260,E-260,8);
        }else if(id==3){
            order(a,floor,320);
            int n[45]{};bool used[E]{};
            for(int t=0;t<26;t++){
                int best=INT_MAX,idx=-1;
                for(int i=0;i<320;i++){
                    int b=a[i];if(used[b])continue;
                    int cost=i;
                    for(Mask g=repeated[b];g;g&=g-1)cost+=17*n[firstBit(g)];
                    if(cost<best){best=cost;idx=b;}
                }
                target[t]=idx;used[idx]=true;for(Mask g=repeated[idx];g;g&=g-1)++n[firstBit(g)];
            }
        }else{
            bool used[E]{};int size=0;
            for(int branch=0;branch<3;branch++){
                order(a,branch==0?hot:branch==1?lag:shape,26);
                int upto=branch<2?(branch+1)*9:26;
                for(int i=0;size<upto;i++)if(!used[a[i]]){
                    used[a[i]]=true;target[size++]=a[i];
                }
            }
        }
        int copy[26];std::copy_n(target,26,copy);std::sort(copy,copy+26);
        assert(copy[0]>=0 && copy[25]<E && std::adjacent_find(copy,copy+26)==copy+26);
    }
};
struct OutputRow{
    int32_t covered[methods];uint16_t block[26],picks[methods][10];
};
static_assert(sizeof(OutputRow)==220);
OutputRow solve(const PacketRanks& rank,int m){
    int b[26];rank.select(m,b);
    OutputRow out{};
    std::copy_n(b,26,out.block);
    Input src{};src.seed=rank.src.seed;
    for(int j=0;j<26;j++)for(int k=0;k<10;k++)src.game[10*j+k]=rank.src.f[10*b[j]+k].mask;
    auto engine=std::make_unique<Engine>(src);
    auto& e=*engine;
    Ten empty{};auto base=e.greedy(0,3000,empty);
    Ten v[methods]{};
    for(int k=0;k<3;k++){
        int pins=k==0?5:k==1?3:7;
        v[k]=e.replace(e.greedy(0,0,base,pins),0,0,pins,6);
        out.covered[k]=countUnion(e.masks(v[k]));
    }
    std::array<int,3> key[3]{};
    for(int j=0;j<26;j++){
        Ten a;std::iota(a.begin(),a.end(),10*j);
        int common=0,points=rank.total[b[j]];
        for(int i:v[0])common+=int(i/10==j);
        int trials=e.simulated(a,0);
        std::array<int,3> keys[3]={ {points,0,0},{trials,points,0},{common,trials,points}};
        for(int t=0;t<3;t++)if(j==0 || keys[t]>key[t]){
            key[t]=keys[t];v[3+t]=a;
        }
    }
    for(int t=3;t<=5;t++)out.covered[t]=areaK6;
    int best=0;
    for(int j=1;j<3;j++){
        auto val=[&](int k){return std::make_pair(out.covered[k],e.simulated(v[k],0));};
        if(val(j)>val(best))best=j;
    }
    v[6]=v[best];out.covered[6]=out.covered[best];
    for(int j=0;j<methods;j++){
        auto copy=v[j];std::sort(copy.begin(),copy.end());
        assert(copy[0]>=0 && copy[9]<260 && std::adjacent_find(copy.begin(),copy.end())==copy.end());
        std::copy_n(v[j].begin(),10,out.picks[j]);
    }
    return out;
}
void emitPanel(const Deck& deck,const Source& z,const Profile& h,const Metric& metric,int index,int r,int panel){
    auto ranks=std::make_unique<Ranked>(deck,z,h);
    PacketRanks packs(*ranks);
    double variance=metric.variance();assert(variance>0);
    if(panel==2 && r%19==0){
        auto dist=independent::solve(deck);
        Money count=0;
        for(int k=0;k<6;k++)count+=dist[k]*(pairs[k]-pairs[0]);
        assert(count==metric.cost);
    }
    std::cout.write((const char*)deck.data(),sizeof(deck));
    std::cout.write((char*)&variance,sizeof(double));
    for(int m=0;m<filters;m++){
        OutputRow out=solve(packs,m);
        std::cout.write((char*)&out,sizeof(out));
    }
}
int main(int argc,char** argv){
    if(argc!=5)return 2;
    tables();
    for(int k=1;k<=5;k++)independent::counts[k].resize(choose[45][k]);
    for(int i=0;i<6;i++){
        int n=pairs[0];for(int k=1;k<=i;k++)n+=Metric::c[k]*choose[i][k];
        assert(n==pairs[i]);
    }
    std::ios::sync_with_stdio(false);
    std::ifstream stream(argv[1]);int p=std::stoi(argv[2]),a=std::stoi(argv[3]),b=std::stoi(argv[4]);
    std::vector<Mask> history;
    auto metric=std::make_unique<Metric>();
    for(int r=a;r<=b;r++){
        while(int(history.size())<r-1){
            int j,v;stream>>j;assert(int(history.size())+1==j);
            Mask w=0;for(int k=0;k<6;k++){stream>>v;w|=ball(v-1);}
            stream>>v;assert(stream && bits(w)==6);history.push_back(w);
        }
        Profile h(history);
        Mask seed=(0x145B2ull+1000003ull*r)^(0x42414C3230313400ull+p-1);
        Source z{seed,0};
        Deck d,original;
        newRaw(d,6,z,h);
        original=d;
        metric->fill(d);
        emitPanel(d,z,h,*metric,0,r,p);
        metric->improve<2>(d,seed^0x5357415053544550ull,16,false);
        emitPanel(d,z,h,*metric,1,r,p);metric->clear(d);
        d=original;metric->fill(d);
        metric->improve<5>(d,seed^0x5357415053544550ull,16,false);
        emitPanel(d,z,h,*metric,2,r,p);
        metric->improve<5>(d,seed^0x5345434f4e445354ull,32,false);
        emitPanel(d,z,h,*metric,3,r,p);metric->clear(d);
        fixedCounts(d,seed);metric->fill(d);
        emitPanel(d,z,h,*metric,4,r,p);
        metric->improve<5>(d,seed^0x494e5445524e414cull,32,true);
        emitPanel(d,z,h,*metric,5,r,p);metric->clear(d);
    }
    std::cout.flush();return std::cout?0:3;
}
