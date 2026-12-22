constexpr int L=12000;
struct Source {
    Mask seed,focus;
    std::array<Mask,L> raw,comp;
    std::array<Mask,10> first;
    double score[L][4];
    explicit Source(const std::string& name){
        std::ifstream f(name,std::ios::binary);assert(f);
        std::vector<Mask> buf(672320/8);
        f.read((char*)buf.data(),672320);assert(f);
        auto read=[&](int i){return __builtin_bswap64(buf[i]);};
        seed=read(0);focus=read(39);assert(bits(focus)==15);
        for(int j=0;j<10;j++)first[j]=read(9+j);
        for(int j=0;j<L;j++){
            raw[j]=read(40+6*j);
            comp[j]=read(40+6*L+j);
            for(int i=0;i<4;i++){
                auto v=read(41+6*j+i);
                std::memcpy(&score[j][i],&v,8);
            }
        }
    }
};
inline Mask ball(int i){return 1ull<<i;}
inline int firstBit(Mask g){return __builtin_ctzll(g);}
struct Profile{
    int c16[45]{},c52[45]{},c156[45]{},c312[45]{},gap[45]{},pairs156[45][45]{};
    int heat[45]{},anti[45]{},wait[45]{};
    Mask hot=0,cold=0,delayed=0,trend=0,last=0;
    explicit Profile(const std::vector<Mask>& prev){
        last=prev.back();
        for(int i=0;i<312;i++){
            Mask w=prev[prev.size()-1-i];
            for(Mask x=w;x;x&=x-1){
                int b=firstBit(x);
                if(!gap[b])gap[b]=i+1;
                c16[b]+=(i<16);c52[b]+=(i<52);c156[b]+=(i<156);c312[b]++;
                if(i<156)for(Mask y=w;y;y&=y-1)++pairs156[b][firstBit(y)];
            }
        }
        for(int i=0;i<45;i++){
            heat[i]=c16[i]*6+c52[i]*3+c156[i]*2+c312[i];
            anti[i]=c312[i]*2-c52[i]*6;
            wait[i]=std::min(gap[i],31)*5+c312[i];
        }
        auto top=[&](const int* metric,int sign){
            std::array<int,45> a;std::iota(a.begin(),a.end(),0);
            std::stable_sort(a.begin(),a.end(),[&](int x,int y){return metric[x]*sign>metric[y]*sign;});
            Mask m=0;for(int i=0;i<15;i++)m|=ball(a[i]);return m;
        };
        hot=top(heat,1);cold=top(heat,-1);delayed=top(wait,1);trend=top(anti,1);
    }
};
struct Unique {
    Mask table[32768]{};
    bool add(Mask x){
        assert(x<=full && bits(x)==6);
        int j=(x*0x9e3779b97f4a7c15ull)>>49;
        while(table[j] && table[j]!=x)j=(j+1)&32767;
        if(table[j])return false;
        table[j]=x;return true;
    }
};
using Deck=std::array<Mask,L>;
struct Cluster {
    int in[15],out[30];
    explicit Cluster(Mask m){
        int a=0,b=0;for(int i=0;i<45;i++)if(m&ball(i))in[a++]=i;else out[b++]=i;
        assert(a==15 && b==30);
    }
    Mask get(Random& r,int h)const{
        Mask u=0;
        while(bits(u)<h)u|=ball(in[r.roll(15)]);
        while(bits(u)<6)u|=ball(out[r.roll(30)]);
        return u;
    }
};
inline Mask uniform(Random& gen){
    Mask u=0;while(bits(u)<6)u|=ball(gen.roll(45));return u;
}
void populate(Deck& games,int id,const Source& src,const Profile& past,const std::vector<Mask>& history){
    Unique seen;
    Random rng{src.seed^0xcab6000000000000ull};
    Cluster core(src.focus),hot(past.hot),cold(past.cold),gap(past.delayed),lag(past.trend);
    std::array<int,L> mix{};
    if(id==2){
        std::iota(mix.begin(),mix.end(),0);
        for(int k=0;k<L/2;k++)std::swap(mix[k],mix[k+rng.roll(L-k)]);
    }
    int n=0,attempt=0;
    int ct[45][45]{};
    Mask cycle=0;
    int rotation=45;
    while(n<L){
        ++attempt;assert(attempt<2000000);
        Mask u=0;
        switch(id){
            case 0:u=src.raw[n];break;
            case 1:u=uniform(rng);break;
            case 2:u=n<L/2?src.raw[mix[n]]:uniform(rng);break;
            case 3:u=core.get(rng,n%2?5:2);break;
            case 4:
                if(rotation==45){cycle=uniform(rng);rotation=0;}
                u=cycle;cycle=((cycle<<1)&full)|(cycle>>44);rotation++;break;
            case 5:u=core.get(rng,5);break;
            case 6:u=core.get(rng,4);break;
            case 7:u=hot.get(rng,2+n%3);break;
            case 8:u=cold.get(rng,2+n%3);break;
            case 9:u=gap.get(rng,2+n%3);break;
            case 10:u=lag.get(rng,2+n%3);break;
            case 11:{
                Mask pair=history[history.size()-1-rng.roll(156)];
                while(bits(pair)>2){int x=rng.roll(bits(pair));Mask t=pair;while(x--)t&=t-1;pair^=ball(firstBit(t));}
                u=pair;while(bits(u)<6)u|=ball(rng.roll(45));break;
            }
            case 12:u=n%2?core.get(rng,3):core.get(rng,1);break;
            case 13:u=n%4==0?hot.get(rng,4):n%4==1?gap.get(rng,4):n%4==2?core.get(rng,4):uniform(rng);break;
            case 14:u=src.comp[n];break;
            case 15:{
                int smallest=100000000;
                for(int j=0;j<5;j++){
                    auto test=uniform(rng);int weight=0;
                    for(Mask a=test;a;a&=a-1)for(Mask b=a&(a-1);b;b&=b-1)weight+=ct[firstBit(a)][firstBit(b)];
                    if(weight<smallest){smallest=weight;u=test;}
                }break;
            }
            default:std::abort();
        }
        if(!seen.add(u)){assert(id!=0 && id!=14);continue;}
        if(id==15)for(Mask a=u;a;a&=a-1)for(Mask b=a&(a-1);b;b&=b-1)ct[firstBit(a)][firstBit(b)]++;
        games[n++]=u;
    }
}
struct Features {
    int data,shape,spread,total,delay,opposite,group;
    Mask mask;
};
using Order=std::array<int,L>;
struct Ranked{
    std::array<Features,L> f;
    Order ix;
    Mask seed;
    Ranked(const Deck& deck,const Source& src,const Profile& h):seed(src.seed){
        for(int i=0;i<L;i++){
            Mask g=deck[i];int cnt=0,odd=0,small=0,adj=0,prev=-1,sum=0,area=0;
            int pair=0,recent=0,delay=0,trend=0,digits=0;
            for(Mask x=g;x;x&=x-1){
                int b=firstBit(x);
                ++cnt;odd+=(b+1)%2;small+=(b<22);adj+=(prev>=0 && prev+1==b);sum+=b+1;prev=b;
                area|=1<<(b/9);digits|=1<<((b+1)%10);
                recent+=h.heat[b];delay+=h.wait[b];trend+=h.anti[b];
                for(Mask y=x&(x-1);y;y&=y-1)pair+=h.pairs156[b][firstBit(y)];
            }
            int data=std::clamp(500+(recent-6*117)*2+(pair-35)*5,0,1000);
            int shape=std::max(0,1000-std::abs(sum-138)*4-std::abs(odd-3)*75-std::abs(small-3)*65-std::max(0,adj-1)*100);
            int spread=std::max(0,1000-(5-bits(area))*140-(6-bits(digits))*80-std::abs(bits(h.last&g)-1)*75);
            int total=45*data+35*shape+20*spread;
            f[i]={data,shape,spread,total,delay,trend,bits(src.focus&g),g};
        }
        std::iota(ix.begin(),ix.end(),0);
        std::sort(ix.begin(),ix.end(),[&](int i,int j){
            return f[i].total!=f[j].total?f[i].total>f[j].total:f[i].mask<f[j].mask;
        });
    }
    Row select(int method)const{
        Row out{};int n=0;
        Random random{seed^0x525342414E44ull};
        bool used[L]{};
        auto take=[&](int k){
            if(!used[k] && n<N){out[n++]=k;used[k]=true;}
        };
        switch(method){
            case 0:for(int i=0;i<N;i++)take(ix[i]);break;
            case 1:{
                for(int i=0;i<160;i++)take(ix[i]);
                auto band=[&](int off,int width,int quota){
                    for(int i=0;i<quota;i++){
                        int lo=i*width/quota;take(ix[off+lo+random.roll((i+1)*width/quota-lo)]);
                    }
                };
                band(160,1040,60);band(1200,10800,40);break;
            }
            case 2:{
                int remaining[7]={15,40,80,65,40,20,0};
                for(auto i:ix)if(remaining[f[i].group]>0){--remaining[f[i].group];take(i);}
                for(auto i:ix){if(n==N)break;take(i);}
                break;
            }
            case 3:{
                int count[45][45]{},times[45]{};
                for(int k=0;k<260;k++){
                    int best=-1,val=-100000000;
                    for(int j=L*k/N;j<L*(k+1)/N;j++){
                        int i=ix[j],score=f[i].total/500;
                        for(Mask x=f[i].mask;x;x&=x-1){
                            int b=firstBit(x);score-=times[b];
                            for(Mask y=x&(x-1);y;y&=y-1)score-=count[b][firstBit(y)]*5;
                        }
                        if(score>val){best=i;val=score;}
                    }
                    take(best);
                    for(Mask x=f[best].mask;x;x&=x-1){
                        ++times[firstBit(x)];
                        for(Mask y=x&(x-1);y;y&=y-1)++count[firstBit(x)][firstBit(y)];
                    }
                }
                break;
            }
            case 4:{
                for(int k=0;k<4;k++){
                    Order o=ix;
                    auto value=[&](int i){
                        auto& a=f[i];
                        return k==0?a.data*10+a.shape:k==1?a.shape+a.spread:k==2?a.delay*4+a.shape:a.opposite*4+a.spread;
                    };
                    std::partial_sort(o.begin(),o.begin()+260,o.end(),[&](int i,int j){
                        int l=value(i),r=value(j);return l!=r?l>r:f[i].mask<f[j].mask;
                    });
                    for(int i:o){if(n==65*(k+1))break;take(i);}
                }
                break;
            }
            case 5:while(n<260)take(random.roll(L));break;
            case 6:for(int i=0;i<130;i++){take(ix[i]);take(ix[L-1-i]);}break;
            case 7:{
                for(int j=0;j<26;j++){
                    Mask occupied=0,twice=0;
                    for(int k=0;k<10;k++){
                        int win=-1,penalty=1000000000;
                        for(int rank=0;rank<1200;rank++){
                            int i=ix[rank];if(used[i])continue;
                            Mask g=f[i].mask;
                            int c=rank+bits(g&occupied)*1500+bits(g&twice)*10000;
                            for(int v=0;v<k;v++)c+=std::max(0,bits(g&f[out[j*10+v]].mask)-1)*3800;
                            if(c<penalty){win=i;penalty=c;if(c==rank)break;}
                        }
                        take(win);twice|=occupied&f[win].mask;occupied|=f[win].mask;
                    }
                }
                break;
            }
            default:std::abort();
        }
        assert(n==260);
        return out;
    }
};
struct Choice {
    uint16_t idx[260],pre[10],m[10];
};
struct ToDeep {
    Mask seed,g[260];double score[260][4];
};
static_assert(sizeof(ToDeep)==10408 && sizeof(Choice)==560);
void decide(const Ranked& pool,int method,std::ofstream& os,std::ofstream* next){
    Row pos=pool.select(method);
    Input in{};in.seed=pool.seed;
    Choice rec;
    for(int i=0;i<260;i++){in.game[i]=pool.f[pos[i]].mask;rec.idx[i]=pos[i];}
    auto e=std::make_unique<Engine>(in);
    Ten empty{};
    auto pre=e->greedy(0,0,empty);
    auto pin=e->greedy(0,3000,empty);
    auto m=e->replace(e->greedy(0,0,pin,5),0,0,5,6);
    std::copy_n(pre.begin(),10,rec.pre);std::copy_n(m.begin(),10,rec.m);
    os.write((char*)&rec,sizeof(rec));
    if(next){
        ToDeep out;out.seed=in.seed;
        for(int i=0;i<260;i++){
            auto& v=pool.f[pos[i]];out.g[i]=in.game[i];
            out.score[i][0]=v.total/1000.;out.score[i][1]=v.data/10.;
            out.score[i][2]=v.shape/10.;out.score[i][3]=v.spread/10.;
        }
        next->write((char*)&out,sizeof(out));
    }
}
int main(int argc,char** argv){
    if(argc!=8)return 2;
    tables();
    std::string dir=std::string(argv[1])+"/",p=argv[2],prefix=dir+argv[5];
    int a=std::stoi(argv[3]),b=std::stoi(argv[4]);
    std::ifstream hist(dir+"draws.tsv");
    std::ofstream out(prefix+"-"+p+".raw",std::ios::binary);
    std::array<std::vector<int>,16> cases;
    std::array<std::ofstream,160> next;
    std::string s;
    std::stringstream all(argv[6]),deep(argv[7]);
    while(std::getline(all,s,',')){
        int v=std::stoi(s);assert(v>=0 && v<160 && v%10<8);
        cases[v/10].push_back(v%10);
    }
    while(std::getline(deep,s,',')){
        int v=std::stoi(s);
        next[v].open(prefix+"C"+s+"-"+p+".in",std::ios::binary);assert(next[v]);
    }
    std::vector<Mask> history;
    for(int r=a;r<=b;r++){
        while((int)history.size()<r-1){
            int j,v;hist>>j;assert(j==(int)history.size()+1);
            Mask m=0;for(int k=0;k<6;k++){hist>>v;m|=ball(v-1);}
            hist>>v;assert(bits(m)==6 && hist);history.push_back(m);
        }
        auto src=std::make_unique<Source>(dir+p+"-"+std::to_string(r)+".bin");
        Profile f(history);
        for(int id=0;id<16;id++)if(!cases[id].empty()){
            Deck pool;
            populate(pool,id,*src,f,history);
            out.write((char*)pool.data(),sizeof(pool));
            auto ranks=std::make_unique<Ranked>(pool,*src,f);
            for(int meth:cases[id]){
                auto& file=next[10*id+meth];
                decide(*ranks,meth,out,file.is_open()?&file:nullptr);
            }
        }
    }
    for(auto& f:next)if(f.is_open()){f.close();assert(f);}
    out.close();return out?0:4;
}
