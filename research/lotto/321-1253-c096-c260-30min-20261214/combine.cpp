#include <algorithm>
#include <numeric>
#include <cmath>
#include <cstdint>
#include <cstring>
#include <sstream>
#include <set>
#include <tuple>
#include <chrono>
#define main reference_optimizer
#include "../1001-1250-case10-exact-swap-20261207/optimizer.cpp"
#undef main
constexpr int N=260, B=8, K=128, sources=9;
using Bitmap=std::array<Mask,B>;
using Row=std::array<int,N>;
struct Input {
    Mask seed,game[N];
    uint16_t c096[10],c260[10];
    int32_t coverage,pad;
};
static_assert(sizeof(Input)==2136);
struct Random {
    Mask s;
    Mask next(){
        Mask z=(s+=0x9e3779b97f4a7c15ULL);
        z=(z^(z>>30))*0xbf58476d1ce4e5b9ULL;
        z=(z^(z>>27))*0x94d049bb133111ebULL;
        return z^(z>>31);
    }
    int roll(Mask n){Mask x;do{x=next();}while(x<(-n)%n);return x%n;}
};
struct Output{
    uint16_t pick[10];
    int32_t covered;
    uint16_t simulated[4];
};
static_assert(sizeof(Output)==32);
using Sheet=std::array<Output,K+1>;
struct Engine{
    const Input& in;
    int cost[N][N];
    uint8_t overlap[N][N]{};
    int balls[N][6];
    int solo[sources][N]{};
    Bitmap won[sources][N]{};
    Ten field[K+1]{},c096,c260;
    int exact[K+1]{};
    int hits[K+1][4]{};
    Engine(const Input& z):in(z){
        std::copy_n(z.c096,10,c096.begin());
        std::copy_n(z.c260,10,c260.begin());
        for(int i=0;i<N;i++){
            int n=0;
            for(Mask v=z.game[i];v;v&=v-1)balls[i][n++]=__builtin_ctzll(v);
            assert(n==6 && z.game[i]<=full);
            for(int j=0;j<N;j++){
                int k=bits(z.game[i]&z.game[j]);
                overlap[i][j]=k;cost[i][j]=pairs[k]-pairs[0];
            }
        }
        simulate();
    }
    void simulate(){
        // Advance through the three synthetic blocks preceding C096 in the prior run.
        Random orig{in.seed^0x4356524d43514232ULL};
        for(int j=0;j<512;j++){
            Mask u=0;while(bits(u)<6)u|=Mask(1)<<orig.roll(45);
        }
        for(int j=0;j<1024;j++){
            orig.roll(j<512?260:156);
            for(int k=0;k<3;k++){orig.roll(39-k);orig.roll(6-k);}
        }
        for(int model:{0,1,2,3,8}){
            Random r=model==0?orig:Random{in.seed^(0x4d45524745534d00ULL+model)};
            for(int trial=0;trial<512;trial++){
                Mask draw=0;
                while(bits(draw)<6){
                    int v;
                    if(model==3 && r.roll(2)==0)v=r.roll(45);
                    else {
                        int band=model==2?r.roll(3):-1;
                        int ix=band<0?r.roll(N):band==0?r.roll(160):band==1?160+r.roll(60):220+r.roll(40);
                        v=balls[ix][r.roll(6)];
                    }
                    draw|=Mask(1)<<v;
                }
                int count=0,index[N];
                for(int i=0;i<N;i++)if(bits(in.game[i]&draw)>=3)index[count++]=i;
                int level=count<=3?4:count<=8?5:count<=20?6:7;
                for(int p=0;p<count;p++){
                    int i=index[p];Mask flag=Mask(1)<<(trial&63);
                    won[model][i][trial/64]|=flag;
                    ++solo[model][i];
                    if(model==0){won[level][i][trial/64]|=flag;++solo[level][i];}
                }
            }
        }
    }
    static int gain(const Bitmap& m,const Bitmap& before){
        int s=0;for(int i=0;i<B;i++)s+=bits(m[i]&~before[i]);return s;
    }
    static void add(Bitmap& a,const Bitmap& m){for(int i=0;i<B;i++)a[i]|=m[i];}
    Bitmap combined(const Ten& t,int model,int skip=-1)const{
        Bitmap v{};
        for(int k=0;k<10;k++)if(k!=skip)add(v,won[model][t[k]]);
        return v;
    }
    int simulated(const Ten& t,int model)const{
        int n=0;for(Mask x:combined(t,model))n+=bits(x);return n;
    }
    Set masks(const Ten& t)const{
        Set v;for(int k=0;k<10;k++)v[k]=in.game[t[k]];return v;
    }
    int burden(const Ten& t)const{
        int n=0;for(int i=1;i<10;i++)for(int j=0;j<i;j++)n+=cost[t[i]][t[j]];return n;
    }
    Ten greedy(int model,int weight,const Ten& kept,int fixed=0,const bool* allowed=nullptr,int preference=-1)const{
        Ten x{};Row sum{},penalty{};bool used[N]{};
        Bitmap reach{};Mask occupied=0;
        for(int step=0;step<10;step++){
            int win=-1,lo=1000000000;
            if(step<fixed)win=kept[step];
            else for(int i=0;i<N;i++){
                if(used[i] || (allowed && !allowed[i]))continue;
                int c=sum[i]+penalty[i];
                if(weight)c-=weight*gain(won[model][i],reach);
                if(preference==0)c+=bits(occupied&in.game[i])*2300;
                if(preference==1)c+=bits(occupied&in.game[i])*8500;
                if(c<lo){lo=c;win=i;}
            }
            assert(win>=0 && !used[win]);
            x[step]=win;used[win]=true;
            occupied|=in.game[win];add(reach,won[model][win]);
            for(int i=0;i<N;i++){
                sum[i]+=cost[win][i];
                int joint=overlap[win][i];
                if(preference==2)penalty[i]+=joint>1?(joint-1)*26000:0;
                if(preference==3)penalty[i]+=joint*joint*5000;
            }
        }return x;
    }
    Ten replace(Ten x,int m,int w,int fixed,int limit,const bool* allowed=nullptr)const{
        for(int pass=0;pass<limit;pass++){
            Row sum{};bool used[N]{};
            for(int y:x){used[y]=true;for(int i=0;i<N;i++)sum[i]+=cost[y][i];}
            int best=0,slot=-1,ix=-1;
            for(int k=fixed;k<10;k++){
                int current=x[k];Bitmap before{};int held=sum[current]-cost[current][current];
                if(w){before=combined(x,m,k);held-=w*gain(won[m][current],before);}
                for(int i=0;i<N;i++)if(!used[i] && (!allowed||allowed[i])){
                    int delta=sum[i]-cost[current][i]-held;
                    if(w){
                        if(delta-w*solo[m][i]>=best)continue;
                        delta-=w*gain(won[m][i],before);
                    }
                    if(delta<best){best=delta;slot=k;ix=i;}
                }
            }
            if(slot<0)break;
            x[slot]=ix;
        }
        return x;
    }
    Ten explore(Ten start,int v)const{
        int m=v%4,shape=v/4;
        int w=std::array<int,4>{11,40,70,110}[shape];
        Random rnd{in.seed^(0x4558504c4f520100ULL+v)};
        Ten current=start,best=start;
        Row sum{},tabu{};bool used[N]{};
        for(int x:current){
            used[x]=true;
            for(int i=0;i<N;i++)sum[i]+=cost[x][i];
        }
        int rating=burden(current);
        int high=rating,topMC=simulated(current,m);
        const int steps=std::array<int,4>{112,144,168,192}[shape];
        for(int step=1;step<=steps;step++){
            int multi=step%9==0?2+int(shape>=2):1;
            int removed[3];unsigned slots=0;
            for(int j=0;j<multi;j++){
                int k=rnd.roll(10);
                if((step&3)==0 && !j){
                    int k1=rnd.roll(10),k2=rnd.roll(10);
                    if(sum[current[k1]]>sum[current[k]])k=k1;
                    if(sum[current[k2]]>sum[current[k]])k=k2;
                }
                while((slots>>k)&1)k=rnd.roll(10);
                slots|=1u<<k;removed[j]=k;
                int out=current[k];used[out]=false;current[k]=-1;
                rating-=sum[out]-cost[out][out];
                tabu[out]=step+3+rnd.roll(8+shape*3);
                for(int i=0;i<N;i++)sum[i]-=cost[out][i];
            }
            Bitmap before{};
            for(int x:current)if(x>=0)add(before,won[m][x]);
            for(int j=0;j<multi;j++){
                int ix=-1,lowest=1000000000;
                int noise=step%13==0?6000:step%5==0?900:0;
                for(int i=0;i<N;i++){
                    if(tabu[i]>=step || used[i])continue;
                    if(sum[i]-w*solo[m][i]>lowest)continue;
                    int b=sum[i]-w*gain(won[m][i],before);
                    if(noise)b+=rnd.roll(noise);
                    if(b<lowest){lowest=b;ix=i;}
                }
                assert(ix>=0);used[ix]=true;rating+=sum[ix];
                current[removed[j]]=ix;
                for(int i=0;i<N;i++)sum[i]+=cost[ix][i];
                add(before,won[m][ix]);
            }
            if(rating<=high){
                int mc=0;for(Mask mask:before)mc+=bits(mask);
                if(rating<high||mc>topMC){best=current;high=rating;topMC=mc;}
            }
        }
        assert(burden(best)==high);
        return replace(best,m,0,0,5);
    }
    void baseMethods(){
        field[0]=c260;
        Ten empty{};
        assert(greedy(0,3000,empty)==c096);
        int perm[N];std::iota(perm,perm+N,0);
        std::stable_sort(perm,perm+N,[this](int a,int b){return solo[0][a]>solo[0][b];});
        bool member[N]{};for(int x:c096)member[x]=true;
        auto spread=greedy(0,250,empty,0,member);
        for(int v=0;v<16;v++){
            int m=v/4,j=v%4;
            int w=std::array<int,4>{100,300,720,1500}[j];
            Ten a=greedy(m,w,empty);
            field[1+v]=replace(a,m,w,0,4);
            int pin=1+v%8;
            Ten b=greedy(0,v<8?0:200,v<8?c096:spread,pin);
            field[17+v]=replace(b,0,0,pin,6);
            bool cross[N]{};
            for(int y:c096)cross[y]=true;
            for(int y:c260)cross[y]=true;
            int extra=std::array<int,4>{0,20,60,120}[m];
            for(int i=0;i<extra;i++)cross[perm[i]]=true;
            Ten c=greedy(0,w,empty,0,cross);
            field[33+v]=replace(c,0,w,0,5,cross);
            field[49+v]=replace(c260,0,std::array<int,4>{100,250,600,1200}[m],0,std::array<int,4>{1,2,4,8}[j]);
            int rareWeight=std::array<int,4>{400,1000,2000,3500}[j];
            Ten e=greedy(4+m,rareWeight,empty);
            field[65+v]=replace(e,4+m,rareWeight,0,3);
            Ten f=greedy(0,w,c096,1,nullptr,m);
            field[81+v]=replace(f,0,w/4,1,3);
        }
        for(int v=0;v<16;v++){
            const Ten& start=v<4?c260:v<8?field[1+(v%4)*4]:v<12?field[33+v-8]:field[81+v-12];
            field[97+v]=explore(start,v);
        }
    }
    // Third inclusion-exclusion sum is an upper bound. A four-way win needs
    // at least six pairwise shared balls and every constituent triple.
    int bounded(const Ten& x,int floor)const{
        int val=10*one-pairs[0]*45-burden(x);
        int plus=0;bool quad=false;
        for(int i=0;i<8;i++)for(int j=i+1;j<9;j++)for(int k=j+1;k<10;k++){
            int a=overlap[x[i]][x[j]],b=overlap[x[i]][x[k]],c=overlap[x[j]][x[k]];
            if(a+b+c<3)continue;
            int t=bits(in.game[x[i]]&in.game[x[j]]&in.game[x[k]]);
            int r=triples[a][b][c][t];
            if(!r)continue;
            plus+=r;
            if(quad)continue;
            for(int l=k+1;l<10;l++){
                int p=overlap[x[i]][x[l]],q=overlap[x[j]][x[l]],s=overlap[x[k]][x[l]];
                if(a+b+c+p+q+s>=6 && a+p+q>=3 && b+p+s>=3 && c+q+s>=3){quad=true;break;}
            }
        }
        val+=plus;
        if(!quad)return val;
        if(val<floor)return 0;
        return Layout(masks(x)).covered;
    }
    void guard(){
        exact[0]=in.coverage;
        assert(bounded(field[0],0)==exact[0]);
        int highest=exact[0];
        for(int k=1;k<=112;k++){
            exact[k]=bounded(field[k],exact[0]);
            highest=std::max(highest,exact[k]);
        }
        for(int k=0;k<=112;k++)if(exact[k]>=exact[0])
            for(int h=0;h<4;h++)hits[k][h]=simulated(field[k],h);
        for(int v=0;v<16;v++){
            int floor=exact[0]+((highest-exact[0])*std::array<int,4>{0,50,90,100}[v/4]+99)/100;
            int best=0;
            std::array<int,4> key{-1,-1,-1,-1};
            for(int k=0;k<=112;k++)if(exact[k]>=floor){
                int* r=hits[k];
                int score=v%4==0?r[0]:v%4==1?r[0]+r[1]:v%4==2?std::min(r[0],r[1])+std::min(r[2],r[3]):r[0]*2+r[1]+r[2]+r[3];
                std::array<int,4> trial{score,exact[k],r[0],r[1]};
                if(trial>key){key=trial;best=k;}
            }
            field[113+v]=field[best];exact[113+v]=exact[best];
        }
        auto& x=field[128];
        std::vector<Mask> pool(in.game,in.game+N);
        for(int step=0;step<6;step++){
            Layout state(masks(x));assert(state.covered==exact[128]);
            auto move=bestMove(state,pool);
            if(move.bound<=0)break;
            x[move.slot]=move.index;exact[128]+=move.bound;
        }
        assert(Layout(masks(x)).covered==exact[128] && exact[128]>=highest);
    }
    void emit(Sheet& table)const{
        for(int i=0;i<=128;i++){
            Ten v=field[i];
            std::sort(v.begin(),v.end());
            assert(v[0]>=0 && v[9]<N && std::adjacent_find(v.begin(),v.end())==v.end());
            Output& rec=table[i];std::copy_n(field[i].begin(),10,rec.pick);
            rec.covered=exact[i];
            for(int j=0;j<4;j++)rec.simulated[j]=simulated(field[i],j==3?8:j);
            if(i>=113)assert(rec.covered>=exact[0]);
        }
    }
};
int main(int argc,char** argv){
    if(argc!=5)return 2;
    tables();
    std::ifstream input(argv[1],std::ios::binary);
    std::ofstream output(argv[2],std::ios::binary);
    if(!input||!output)return 3;
    int a=std::stoi(argv[3]),b=std::stoi(argv[4]);
    input.seekg(std::streamoff(a)*sizeof(Input));
    for(int r=a;r<b;r++){
        Input x;input.read(reinterpret_cast<char*>(&x),sizeof(x));assert(input);
        Engine engine(x);engine.baseMethods();engine.guard();
        Sheet sheet;engine.emit(sheet);
        output.write(reinterpret_cast<char*>(sheet.data()),sizeof(sheet));
    }
    output.close();return output?0:4;
}
