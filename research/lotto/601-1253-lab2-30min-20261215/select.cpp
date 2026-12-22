#include <numeric>
#include <string>
#include <cstring>
#include <memory>
#include <cmath>
#include <tuple>
#define main legacy_optimizer_main
#include "../1001-1250-case10-exact-swap-20261207/optimizer.cpp"
#undef main
using ID = uint16_t;
constexpr int L=12000,N=160,M=48,A=32,B=8,C=10,W=8;
template<int N> using Ids=std::array<ID,N>;
using Pool=Ids<L>;
using First=Ids<N>;
using Mid=Ids<M>;
using Picks=Ids<10>;
using Bitmap=std::array<Mask,W>;
struct Input{
    int round,panel;
    Mask seed,game[L];
    First first;
    Mid mid;
    Picks end;
    Ids<6000> origin;
};
constexpr size_t inputBytes=16+8*L+2*(N+M+10+6000);
static_assert(offsetof(Input,origin)+sizeof(Input::origin)==inputBytes);
struct Output{
    First first[A];
    Mid mid[A][B];
    Picks last[A*B*C+1];
};
static_assert(sizeof(Output)==2*(A*N+A*B*M+(A*B*C+1)*10));
Mask mix(Mask z){
    z=(z^(z>>30))*0xbf58476d1ce4e5b9ULL;
    z=(z^(z>>27))*0x94d049bb133111ebULL;
    return z^(z>>31);
}
struct Rng{
    Mask s;
    int roll(Mask n){
        Mask x;do{x=mix(s+=0x9e3779b97f4a7c15ULL);}while(x<(-n)%n);
        return x%n;
    }
};
inline int low(Mask m){return __builtin_ctzll(m);}
struct Game {
    int v[6],sum=0,odd=0,shape=0,lag=0,heat=0,pair=0,load=0,rec=0,source=0;
    Mask history[3]{};
    void init(Mask m){
        int j=0;
        for(;m;m&=m-1){
            int b=low(m);v[j++]=b;
            sum+=b+1;odd+=(b+1)%2;
        }
        assert(j==6);
        shape=abs(sum-138)+13*abs(odd-3)+5*abs(v[5]-v[0]-32);
    }
};
struct Exposure{
    int triples[14190]{},edge[990]{},ball[45]{};
    template<bool add> int gain(const Game &g,int kind){
        int novel=0,p=0,x=0;
        for(int c=0;c<6;c++){
            int z=g.v[c];x+=ball[z];if(add)ball[z]++;
            for(int b=0;b<c;b++){
                int y=g.v[b],ij=y+choose[z][2];
                p+=edge[ij];if(add)edge[ij]++;
                for(int a=0;a<b;a++){
                    int ijk=g.v[a]+choose[y][2]+choose[z][3];
                    novel+=triples[ijk]==0;if(add)triples[ijk]++;
                }
            }
        }
        if(kind==1)return -x*4000-p;
        if(kind==2)return -p*10000+novel*100-x;
        if(kind==3)return novel*10000-x*3-p;
        return novel*2401-p;
    }
};
struct Experiment{
    const Input& in;
    const std::vector<Mask>& prev;
    const Mask *g;
    Game f[L];
    int joint[N][N]{};
    Bitmap wins[N]{};
    Pool natural;
    Experiment(const Input& src,const std::vector<Mask>& past):in(src),prev(past),g(src.game){
        assert(int(prev.size())==src.round-1);
        std::iota(natural.begin(),natural.end(),0);
        int heat[45]{},gap[45]{},edge[45][45]{},seen[45][45]{};
        for(int t=0;t<312;t++){
            for(Mask x=prev[prev.size()-1-t];x;x&=x-1){
                int b=low(x);
                if(!gap[b]) gap[b]=t+1;
                heat[b]+=t<16?12:t<52?6:t<156?3:1;
                if(t<156)for(Mask y=x&(x-1);y;y&=y-1)edge[b][low(y)]++;
            }
        }
        for(ID id:src.origin){assert(id<L);f[id].source=1;}
        for(int i=0;i<L;i++){
            auto &h=f[i];h.init(g[i]);
            for(int k=0;k<6;k++){
                int j=h.v[k];
                h.heat+=heat[j];h.lag+=abs(std::min(30,gap[j])-7);
                for(int a=0;a<k;a++){
                    int v=h.v[a];h.pair+=edge[v][j];seen[v][j]++;
                }
            }
            for(int t=0;t<156;t++)if(bits(g[i]&prev[prev.size()-1-t])>=3){
                h.history[t>>6]|=Mask(1)<<(t&63);h.rec+=t<26?4:t<78?2:1;
            }
        }
        for(auto& h:f)for(int k=1;k<6;k++)for(int a=0;a<k;a++)h.load+=seen[h.v[a]][h.v[k]];
    }
    int signal(int a,int i) const{
        auto& h=f[i];
        switch(a){
            case 11:case 12:case 13:return h.lag;
            case 14:return -h.lag;
            case 15:return -h.heat;
            case 16:return h.heat;
            case 17:return h.shape;
            case 18:return -h.shape;
            case 19:return -h.pair;
            case 20:return h.pair;
            case 21:return h.load;
            case 22:return -h.load;
            case 23:return -h.rec;
            case 24:return h.rec;
            case 25:return abs(h.heat-702)+abs(h.pair-35)*4+h.shape;
            case 26:return h.lag*12+h.shape-4*h.rec;
            case 27:return h.source?0:1;
            case 28:return h.source?1:0;
            case 29:return h.sum;
            case 30:return h.lag*5-h.heat+2*h.load;
            case 31:return -h.lag*3-h.shape+h.heat;
            default:return i;
        }
    }
    First makeFirst(int a){
        Pool order=natural;
        if(a>=11){
            std::array<int,L> key;
            for(int i=0;i<L;i++)key[i]=signal(a,i)*L+i;
            std::sort(order.begin(),order.end(),[&](ID x,ID y){return key[x]<key[y];});
        }
        int cut=3600,upper=96,repeats=16,kind=0;
        switch(a){
            case 1:upper=48;break;
            case 2:upper=24;break;
            case 3:upper=128;break;
            case 4:upper=160;break;
            case 5:upper=0;break;
            case 6:kind=1;break;
            case 7:kind=2;break;
            case 8:kind=3;break;
            case 9:upper=48;repeats=1;break;
            case 10:upper=96;repeats=1;break;
            case 11:cut=1560;upper=160;repeats=1;break;
            case 12:cut=1560;upper=160;repeats=8;break;
            case 13:cut=1560;upper=80;break;
            case 27:case 28:cut=6000;upper=120;break;
            case 29:cut=6000;upper=80;break;
            case 30:case 31:cut=2400;upper=112;kind=2;break;
        }
        Rng rng{in.seed^0x537472617461ULL^1ULL};
        Exposure e;
        First x{};
        for(int k=0;k<N;k++){
            bool up=k<upper;
            int index=up?k:k-upper,offset=up?0:cut,width=up?cut:L-cut,count=up?upper:N-upper;
            int lo=offset+index*width/count,hi=offset+(index+1)*width/count;
            int sampled[16],best=-1000000000;
            for(int j=0;j<std::min(repeats,hi-lo);j++){
                int h;do{h=lo+rng.roll(hi-lo);}while(std::find(sampled,sampled+j,h)!=sampled+j);
                sampled[j]=h;ID id=order[h];
                int value=e.gain<false>(f[id],kind);
                if(value>best){x[k]=id;best=value;}
            }
            e.gain<true>(f[x[k]],kind);
        }
        if(a==0)assert(x==in.first);
        return x;
    }
    void prepare(const First& x){
        for(int i=0;i<N;i++){
            wins[i].fill(0);
            for(int j=0;j<i;j++){
                int s=bits(g[x[i]]&g[x[j]]);assert(s<6);
                joint[i][j]=joint[j][i]=pairs[s]-pairs[0];
            }
        }
        Rng r{in.seed^0x424f4f5453545232ULL};
        for(int t=0;t<512;t++){
            Mask z=0;
            while(bits(z)<6){
                int j=r.roll(N);z|=Mask(1)<<f[x[j]].v[r.roll(6)];
            }
            for(int i=0;i<N;i++)if(bits(z&g[x[i]])>=3)wins[i][t>>6]|=Mask(1)<<(t&63);
        }
    }
    static int gain(const Mask *u,const Mask *v,int n){
        int s=0;for(int j=0;j<n;j++)s+=bits(u[j]&~v[j]);return s;
    }
    using Band=Ids<M>; // offsets in x, not raw indices
    static constexpr Mask middleSalt=(3*0xDBF662AULL)^(10*0x1D2BA63ULL)^(10*0x6216DBF3ULL)^(8*0x41037BAULL);
    Band middle(const First& x,int b){
        Band m{};
        Rng r{in.seed^0x4d494432303236ULL};
        if(b==0||b==4){
            std::vector<int> bins[10];
            for(int i=0;i<N;i++){
                const auto& h=f[x[i]];
                int bin=b==0?std::clamp((h.sum-52)/17,0,9):h.source*5+std::clamp(h.odd-1,0,4);
                bins[bin].push_back(i);
            }
            int off[10]{},step[10]{};
            Mask s=in.seed^middleSalt;
            for(int k=0;k<10;k++)if(!bins[k].empty()){
                off[k]=(mix(s^((k+1)*0xC556BD39ULL))>>13)%bins[k].size();
                step[k]=15+3*k;
                while(std::gcd(step[k],int(bins[k].size()))!=1)++step[k];
            }
            int n=0;
            for(int p=0;n<M;p++)for(int y=0;y<10&&n<M;y++){
                int k=(y+7)%10;
                if(p<int(bins[k].size()))m[n++]=bins[k][(off[k]+step[k]*p)%bins[k].size()];
            }
            return m;
        }
        First order;std::iota(order.begin(),order.end(),0);
        if(b==3)std::sort(order.begin(),order.end(),[&](int u,int v){return x[u]<x[v];});
        if(b==7)std::sort(order.begin(),order.end(),[&](int u,int v){
            return std::make_pair(f[x[u]].lag,u)<std::make_pair(f[x[v]].lag,v);
        });
        int cost[N]{},loads[45]{},tie[N]{};bool used[N]{};
        for(auto& v:tie)v=r.roll(200);
        Bitmap covered{};
        for(int k=0;k<M;k++){
            int next=-1,best=1000000000;
            int from=b==3?k*N/M:b==7?k*2:0;
            int to=b==3?(k+1)*N/M:b==7?(k+1)*2:N;
            for(int j=from;j<to;j++){
                int i=order[j];if(used[i])continue;
                const auto& h=f[x[i]];
                int value=cost[i]+tie[i];
                if(b==2)for(int v:h.v)value+=3500*loads[v]*loads[v];
                if(b==5)value-=8500*gain(h.history,covered.data(),3);
                if(b==6)value-=5000*gain(wins[i].data(),covered.data(),W);
                if(value<best){best=value;next=i;}
            }
            assert(next>=0);m[k]=next;used[next]=true;
            for(int i=0;i<N;i++)cost[i]+=joint[i][next];
            for(int v:f[x[next]].v)++loads[v];
            if(b==5)for(int i=0;i<3;i++)covered[i]|=f[x[next]].history[i];
            if(b==6)for(int i=0;i<W;i++)covered[i]|=wins[next][i];
        }
        return m;
    }
    struct Slate{
        int cost[M][M]{},legacy[M][M]{},jitter[M]{},crowd[M]{};
        Band order;
    };
    void finals(const First& x,const Band& m, Picks *all){
        Slate s;
        Mask seed=in.seed^middleSalt^(38*0x74FB9263ULL);
        std::iota(s.order.begin(),s.order.end(),0);
        std::sort(s.order.begin(),s.order.end(),[&](int u,int v){return x[m[u]]<x[m[v]];});
        for(int i=0;i<M;i++){
            s.jitter[i]=mix(seed^g[x[m[i]]])%83;
            for(int j=0;j<M;j++)if(j!=i){
                s.cost[i][j]=joint[m[i]][m[j]];
                s.legacy[i][j]=(s.cost[i][j]+pairs[0])/32;
                s.crowd[i]+=s.cost[i][j];
            }
        }
        for(int c=0;c<C;c++){
            auto cost=c==0?s.legacy:s.cost;
            bool used[M]{};int sum[M]{},peak[M]{};
            Bitmap covered{};Ten pick;
            int fixed=c==3||c==5||c==7||c==8||c==9?3:0;
            Rng r{in.seed^0x52414e443438ULL};
            for(int k=0;k<10;k++){
                int next=-1,lo=1000000000;
                if(c==0&&k==0)next=M/2;
                else if(c==1){do{next=r.roll(M);}while(used[next]);}
                else if(c==5&&k<fixed)next=k;
                else {
                    int a=c==6?k*M/10:0,b=c==6?(k+1)*M/10:M;
                    for(int j=a;j<b;j++){
                        int i=c==6?s.order[j]:j;
                        if(used[i])continue;
                        int v=sum[i];
                        if(c==0)v=v/2+peak[i]*2+s.jitter[i];
                        if(c==3&&k<fixed)v-=1500*gain(wins[m[i]].data(),covered.data(),W);
                        if(c==4)v-=3000*gain(f[x[m[i]]].history,covered.data(),3);
                        if(c==7&&k<fixed)v-=s.crowd[i]/10;
                        if(c==8&&k<fixed)v-=x[m[i]];
                        if(c==9&&k<fixed)v+=350*f[x[m[i]]].lag;
                        if(v<lo){lo=v;next=i;}
                    }
                }
                assert(next>=0&&!used[next]);pick[k]=next;used[next]=true;
                if(c==3)for(int w=0;w<W;w++)covered[w]|=wins[m[next]][w];
                if(c==4)for(int w=0;w<3;w++)covered[w]|=f[x[m[next]]].history[w];
                for(int i=0;i<M;i++){
                    sum[i]+=cost[next][i];
                    if(c==0)peak[i]=std::max(peak[i],cost[next][i]);
                }
            }
            int passes=c==0?1:(c==1||c==4||c==6?0:6);
            for(int pass=0;pass<passes;pass++){
                int best=0,j=-1,k=-1;
                for(int t=fixed;t<10;t++)for(int i=0;i<M;i++)if(!used[i]){
                    int delta=sum[i]-cost[pick[t]][i]-sum[pick[t]];
                    if(delta<best){best=delta;j=t;k=i;}
                }
                if(j<0)break;
                for(int i=0;i<M;i++)sum[i]+=cost[k][i]-cost[pick[j]][i];
                used[pick[j]]=false;used[k]=true;pick[j]=k;
            }
            for(int i=0;i<10;i++)all[c][i]=x[m[pick[i]]];
        }
    }
    void generate(Output& out){
        for(int a=0;a<A;a++){
            First x=makeFirst(a);out.first[a]=x;prepare(x);
            for(int b=0;b<B;b++){
                Band m=middle(x,b);
                for(int j=0;j<M;j++)out.mid[a][b][j]=x[m[j]];
                if(!a&&!b)assert(in.mid==out.mid[0][0]);
                finals(x,m,&out.last[(a*B+b)*C]);
                if(!a&&!b)assert(in.end==out.last[0]);
            }
        }
        Rng control{in.seed^0x434f4e54524f4cULL};
        for(int k=0;k<10;k++){
            std::swap(natural[k],natural[k+control.roll(L-k)]);
            out.last[A*B*C][k]=natural[k];
        }
    }
};
int main(int argc,char** argv){
    if(argc!=6)return 1;
    tables();
    std::ifstream history("draws.tsv"),raw(argv[1],std::ios::binary);
    std::ofstream out(argv[2],std::ios::binary);
    int panel=std::stoi(argv[3]),left=std::stoi(argv[4]),right=std::stoi(argv[5]);
    std::vector<Mask> prior;
    Input src;
    for(int round=left;round<=right;round++){
        while(int(prior.size())<round-1){
            int r,b;history>>r;assert(r==int(prior.size())+1);
            Mask mask=0;
            for(int k=0;k<6;k++){history>>b;mask|=Mask(1)<<(b-1);}
            history>>b;assert(history&&bits(mask)==6);prior.push_back(mask);
        }
        raw.read(reinterpret_cast<char*>(&src),inputBytes);
        assert(raw&&src.panel==panel&&src.round==round);
        assert(src.seed==((0x4C41423231323135ULL+panel*0x1D2BA63ULL)^(round*1000003ULL)));
        auto run=std::make_unique<Experiment>(src,prior);
        Output result;run->generate(result);
        out.write(reinterpret_cast<const char*>(&result),sizeof(result));
    }
    assert(raw.peek()==EOF);out.close();assert(out);return 0;
}
