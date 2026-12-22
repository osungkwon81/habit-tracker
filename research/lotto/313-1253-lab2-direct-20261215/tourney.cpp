#include <array>
#include <memory>
#include <numeric>
#include <cmath>
#include <algorithm>
#include <vector>
#include <iomanip>
#include <cstddef>
#include <cassert>
#define main stored_optimizer_entry
#include "../1001-1250-case10-exact-swap-20261207/optimizer.cpp"
#undef main
using ID=uint16_t;
using Picks=std::array<ID,10>;
constexpr int L=12000,M=32,R=8,G=8,K=M*R*G;
struct Input{
    int round,panel;
    Mask seed,game[L];
    std::array<ID,160> first;
    std::array<ID,48> middle;
    Picks end;
    std::array<ID,6000> origin;
};
constexpr int inputSize=108452;
static_assert(offsetof(Input,origin)+sizeof(Input::origin)==inputSize);
struct Output{Picks line[K+3];};
static_assert(sizeof(Output)==41020);
int low(Mask x){return __builtin_ctzll(x);}
struct RNG{
    Mask s;
    Mask next(){
        Mask z=(s+=0x9e3779b97f4a7c15ULL);
        z=(z^(z>>30))*0xbf58476d1ce4e5b9ULL;
        z=(z^(z>>27))*0x94d049bb133111ebULL;
        return z^(z>>31);
    }
    int roll(Mask n){Mask u;do{u=next();}while(u<(-n)%n);return u%n;}
};
struct Shape{
    int sum=0,odd=0,lowCount=0,range=0,near=0;
    explicit Shape(Mask mask){
        range=63-__builtin_clzll(mask)-low(mask);
        near=bits(mask&(mask>>1));
        for(;mask;mask&=mask-1){
            int x=low(mask)+1;sum+=x;odd+=x%2;lowCount+=x<=22;
        }
    }
    int distance(const Shape& z)const{
        return abs(sum-z.sum)+abs(odd-z.odd)*12+abs(lowCount-z.lowCount)*9+abs(range-z.range)*2+abs(near-z.near)*7;
    }
};
struct Forecast{
    const Input& raw;
    const Mask* g;
    Mask past[312];
    int count[45]{},pair[45][45]{},triple[14190]{},poolPair[45][45]{};
    int recent[45]{},shortterm[45]{},prev[45]{},gap[45]{},sumBin[20]{},sumTrend[20]{};
    double hazard[45]{},next[45]{},jointNext[45]{},twoStep[45]{},context[45]{},precursor[45]{};
    int score[M][L]{};
    ID bank[2][6000]{};
    Mask upper[L][5]{};
    Forecast(const Input& in,const std::vector<Mask>& earlier):raw(in),g(in.game){
        assert(int(earlier.size())==in.round-1&&earlier.size()>=312);
        for(int t=0;t<312;t++)past[t]=earlier[earlier.size()-1-t];
        makeFeatures();
        fit();
    }
    void makeFeatures(){
        bool keep[L]{};
        for(int i:raw.origin){assert(i<L&&!keep[i]);keep[i]=true;}
        int used[2]{};
        for(int i=0;i<L;i++){
            int b=keep[i]?0:1;bank[b][used[b]++]=i;
            for(Mask x=g[i];x;x&=x-1)for(Mask y=x&(x-1);y;y&=y-1)poolPair[low(x)][low(y)]++;
        }
        assert(used[0]==6000&&used[1]==6000);
        Shape now(past[0]);
        int ages[45]{},expose[45][31]{},event[45][31]{};
        int global[31]{},won[31]{};
        for(int t=311;t>=0;t--){
            Mask v=past[t];Shape form(v);
            int bin=form.sum/15;
            ++sumBin[bin];sumTrend[bin]+=t<52?5:-1;
            for(int a=0;a<45;a++){
                if(ages[a]>0){
                    int b=std::min(30,ages[a]);++expose[a][b];++global[b];
                    if((v>>a)&1){++event[a][b];++won[b];}
                }
                if((v>>a)&1)ages[a]=1;else if(ages[a])ages[a]++;
            }
            for(Mask x=v;x;x&=x-1){
                int a=low(x);count[a]++;recent[a]+=t<52;shortterm[a]+=t<12;prev[a]+=t>=12&&t<48;
                for(Mask y=x&(x-1);y;y&=y-1){
                    int b=low(y);pair[a][b]++;
                    for(Mask z=y&(y-1);z;z&=z-1)triple[a+choose[b][2]+choose[low(z)][3]]++;
                }
            }
            if(t==0)continue;
            int overlap=bits(v&past[0]),before=t<311?bits(past[t+1]&past[1]):0;
            double sim=std::exp(-now.distance(form)/30.0);
            int p=bits(past[t-1]&v);
            for(Mask x=past[t-1];x;x&=x-1){
                int a=low(x);
                next[a]+=overlap-0.8;
                jointNext[a]+=overlap>=2?(overlap-1)*(overlap-1):0;
                twoStep[a]+=(overlap+1)*(before+1)*(overlap+before>=3);
                context[a]+=sim-0.12;
                precursor[a]+=(p-0.8)*(overlap-0.8);
            }
        }
        for(int a=0;a<45;a++){
            gap[a]=std::min(30,ages[a]);
            int b=gap[a];
            double rate=(won[b]+8.0)/(global[b]+60.0);
            hazard[a]=(event[a][b]+8*rate)/(expose[a][b]+8);
        }
    }
    void fit(){
        std::array<double,M> total{},square{};
        for(int i=0;i<L;i++){
            Mask v=g[i];Shape shape(v);
            double z[M]{};int pressure=0,tri=0,duo=0;
            for(Mask x=v;x;x&=x-1){
                int a=low(x);double trend=3*shortterm[a]-prev[a];
                z[1]+=hazard[a];z[3]+=next[a];z[5]+=jointNext[a];z[6]+=twoStep[a];z[7]+=context[a];
                z[8]+=trend;z[10]+=recent[a];z[11]+=precursor[a];
                z[21]-=std::abs(gap[a]-7);
                z[25]+=std::min(gap[a],15)*shortterm[a];
                z[26]-=std::abs(6*recent[a]-count[a]);
                z[27]+=((v&past[0])&(Mask(1)<<a))?0:gap[a];
                for(Mask y=x&(x-1);y;y&=y-1){
                    int b=low(y);
                    pressure+=poolPair[a][b];duo+=pair[a][b];
                    z[12]+=pair[a][b]-count[a]*count[b]*0.00273;
                    for(Mask t=y&(y-1);t;t&=t-1)tri+=triple[a+choose[b][2]+choose[low(t)][3]];
                }
            }
            int newest=312,seg[4]{},neighbors=0;
            for(int t=0;t<312;t++){
                int n=bits(past[t]&v);
                if(n>=3){seg[t/78]++;newest=std::min(newest,t);}
                if(n>=4){upper[i][t/64]|=Mask(1)<<(t%64);z[16]+=(n-3)*(t<78?2:1);}
                if(t<78&&n==2)neighbors++;
            }
            z[0]=-i;z[2]=-z[1];z[4]=-z[3];z[9]=-z[8];z[13]=-z[12];
            z[14]=tri;z[15]=-tri;
            z[17]=newest;z[18]=seg[0]*4-seg[1]-seg[2]-seg[3];z[19]=neighbors;
            z[20]=*std::min_element(seg,seg+4)*10+seg[0]+seg[1]+seg[2]+seg[3];
            z[22]=sumTrend[shape.sum/15]-abs(shape.odd-3)*2-abs(shape.lowCount-3);
            z[23]=pressure;z[24]=-pressure;
            z[28]=-std::abs(duo-80)-std::abs(tri-9)*3-std::abs(shape.sum-138)*.2;
            z[29]=-shape.distance(Shape(past[0]));
            z[30]=-(shape.near*3+abs(shape.range-36)+abs(shape.odd-3)*3);
            z[31]=sumBin[shape.sum/15]+4*bits(v&past[0]);
            for(int k=0;k<M;k++){
                int val=std::lround(z[k]*1000);score[k][i]=val;
                total[k]+=val;square[k]+=double(val)*val;
            }
        }
        for(int k=0;k<M;k++){
            double mean=total[k]/L,sd=std::sqrt(std::max(0.,square[k]/L-mean*mean));
            for(int i=0;i<L;i++)score[k][i]=std::clamp(int(std::round((score[k][i]-mean)*1000/std::max(sd,1.))),-4250,4250);
        }
    }
    struct State{
        Mask seen=0,twice=0,hand=0,pastWins[5]{},sel[10]{};
        int utility(Mask x,int base,int t,int style,const Mask *u)const{
            int repeat=bits(x&seen),many=bits(x&twice);
            int cost=0,peak=0,local=0;
            for(int k=0;k<t;k++){
                int b=bits(sel[k]&x);
                if(b==6)return -2000000000;
                if(b>peak)peak=b;
                if(k/5==t/5)local+=b;
                cost+=pairs[b]-400;
            }
            switch(style){
                case 0:return base-1200*std::max(0,peak-2);
                case 1:return base-16000*std::max(0,peak-1)-repeat*280;
                case 2:return base-cost/8;
                case 3:{
                    constexpr int target[10]={0,1,2,3,4,5,0,0,0,0};
                    return base-12500*std::max(0,peak-1)-8000*many-3000*abs(repeat-target[t]);
                }
                case 4:return base-4500*local-800*many-400*repeat-4200*std::max(0,peak-1);
                case 5:return t<3?base:base/3-1900*repeat-6400*many-12500*std::max(0,peak-1);
                case 6:return base-15000*std::max(0,peak-2)-1800*many-600*abs(peak-1);
                default:{
                    int gain=0;for(int j=0;j<5;j++)gain+=bits(u[j]&~pastWins[j]);
                    return base+1300*gain-cost/11-5000*std::max(0,peak-1);
                }
            }
        }
        void add(Mask x,int k,int style,const Mask* u){
            sel[k]=x;twice|=seen&x;seen|=x;
            if(style==7)for(int j=0;j<5;j++)pastWins[j]|=u[j];
        }
    };
    void build(int model,int rule,Picks* line)const{
        constexpr int size[R]={12,32,96,320,80,96,64,96};
        RNG r{raw.seed^0x544f55524e323631ULL^((model*8+rule+1)*0x94d049bb133111ebULL)};
        State state[G]{};
        for(int t=0;t<10;t++){
            int n=rule==4?6000:L,offset=r.roll(n),step;
            do{step=r.roll(n-1)+1;}while(std::gcd(n,step)!=1);
            int choices=size[rule];
            if(rule==5)choices=t<3?480:24;
            int best[G];std::fill_n(best,G,-2000000000);
            for(int j=0;j<choices;j++){
                int i=rule==4?bank[t%2][offset]:offset;
                offset+=step;if(offset>=n)offset-=n;
                int value=score[model][i];
                if(rule==6&&t%2==1)value=-value;
                if(rule==7)value=(2*value+score[(model+3*t+1)%M][i]+score[(model+5*t+13)%M][i])/3;
                for(int k=0;k<G;k++){
                    int w=state[k].utility(g[i],value,t,k,upper[i]);
                    if(w>best[k]){best[k]=w;line[k][t]=i;}
                }
            }
            for(int k=0;k<G;k++){
                int i=line[k][t];assert(best[k]>-2000000000&&i<L);
                state[k].add(g[i],t,k,upper[i]);
            }
        }
    }
};
#include "prior7.hpp"
void controls(const Input& in,Picks *row){
    row[0]=in.end;
    row[1]=direct(in,in.end,7);
    RNG r{in.seed^0x756e69666f726d32ULL};
    for(int i=0;i<10;i++){
        ID x;do{x=r.roll(L);}while(std::find(row[2].begin(),row[2].begin()+i,x)!=row[2].begin()+i);
        row[2][i]=x;
    }
}
template<typename Task>void replay(char** argv,Task task){
    tables();std::ifstream history("draws.tsv"),source(argv[1],std::ios::binary);
    std::ofstream output(argv[2],std::ios::binary);
    int panel=std::stoi(argv[3]),start=std::stoi(argv[4]),end=std::stoi(argv[5]);
    std::vector<Mask> prior;
    Input in;
    for(int round=start;round<=end;round++){
        while(int(prior.size())<round-1){
            int t,b;assert(history>>t);assert(t==int(prior.size())+1);
            Mask w=0;
            for(int k=0;k<6;k++){history>>b;w|=Mask(1)<<(b-1);}
            history>>b;assert(history&&bits(w)==6);prior.push_back(w);
        }
        assert(source.read((char*)&in,inputSize));
        assert(in.panel==panel&&in.round==round);
        assert(in.seed==((0x4449524543543235ULL+panel*0x1D2BA63ULL)^(round*1000003ULL)));
        auto model=std::make_unique<Forecast>(in,prior);
        task(*model,output);
    }
    assert(source.peek()==EOF);output.close();assert(output);
}
#ifndef INSPECT
int main(int argc,char**argv){
    assert(argc==6);
    replay(argv,[](const Forecast& x,std::ofstream& out){
        Output v;
        for(int i=0;i<M;i++)for(int j=0;j<R;j++)x.build(i,j,&v.line[(i*R+j)*G]);
        controls(x.raw,v.line+K);
        out.write((char*)&v,sizeof(v));
    });
}
#endif
