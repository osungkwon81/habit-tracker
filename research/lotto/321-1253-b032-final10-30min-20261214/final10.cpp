#include <cstdint>
#include <cmath>
#include <cstring>
#include <numeric>
#include <limits>
#include <sstream>
#include <vector>
#include <algorithm>
#include <random>
#define main original_main
#include "../1001-1250-case10-exact-swap-20261207/optimizer.cpp"
#undef main

constexpr int N=260, models=262;
using Cards=std::array<Mask,N>;
using MaskRow=std::array<Mask,8>;
using Costs=std::array<int,N>;
using Result=std::array<Ten,models>;
struct Input{
    Mask seed;
    Cards g;
    double score[N][4];
};
static_assert(sizeof(Input)==10408 && sizeof(int)==4);
struct Stream{
    Mask s;
    Mask next(){
        Mask z=(s+=0x9e3779b97f4a7c15ULL);
        z=(z^(z>>30))*0xbf58476d1ce4e5b9ULL;
        z=(z^(z>>27))*0x94d049bb133111ebULL;
        return z^(z>>31);
    }
    int draw(Mask max){
        Mask z;do{z=next();}while(z<(-max)%max);return z%max;
    }
    Mask uniform(){
        Mask r=0;while(bits(r)<6)r|=Mask(1)<<draw(45);
        return r;
    }
    int select(Mask g){
        int k=draw(bits(g));while(k--)g&=g-1;return __builtin_ctzll(g);
    }
    Mask replace(Mask g,int num){
        Mask add=0,remove=0;
        while(bits(add)<num){
            add|=Mask(1)<<select((full^g)&~add);
            remove|=Mask(1)<<select(g&~remove);
        }
        return (g^remove)|add;
    }
};
int cohit4[7],cohit5[7];
int joint(int shared,int threshold){
    int x=0;for(int y=0;y<=shared;y++)for(int a=0;a<=6-shared;a++)for(int b=0;b<=6-shared;b++){
        int c=6-a-b-y;if(c<0 || a+y<threshold || b+y<threshold)continue;
        x+=choose[shared][y]*choose[6-shared][a]*choose[6-shared][b]*choose[33+shared][c];
    }return x;
}
struct Solve{
    Input z;
    const Cards& g=z.g;
    int cost[N][N],num[N][N];
    int value[4][N],flow[4][N],freq[4][N];
    MaskRow cover[12][N]{};
    Result out{};
    int exact[5]{};
    int band(int x)const{return (x>=160)+(x>=220);}
    Solve(const Input& row,const std::vector<Mask>& history):z(row){
        assert(history.size()>=320);
        int frequency[45]{};
        for(int i=0;i<N;i++){
            assert(bits(g[i])==6 && g[i]<=full);
            for(Mask v=g[i];v;v&=v-1)++frequency[__builtin_ctzll(v)];
            for(int j=0;j<N;j++)cost[i][j]=pairs[num[i][j]=bits(g[i]&g[j])];
        }
        int count[4][45]{};
        for(int w=0;w<4;w++){
            int period=std::array<int,4>{16,52,156,312}[w];
            for(int j=0;j<period;j++)for(Mask v=history[history.size()-1-j];v;v&=v-1)++count[w][__builtin_ctzll(v)];
        }
        for(int i=0;i<N;i++){
            int positive=0,negative=0,tail=0,prev=0,low=10000,high=0;
            for(Mask v=g[i];v;v&=v-1){
                int b=__builtin_ctzll(v);
                positive+=frequency[b];negative-=std::abs(frequency[b]-35);
                
                high=std::max(high,frequency[b]);low=std::min(low,frequency[b]);
                int depth=0;while(depth<48 && !(history[history.size()-1-depth]&(Mask(1)<<b)))++depth;
                tail+=std::min(24,depth);prev+=count[0][b];
            }
            freq[0][i]=positive;freq[1][i]=-positive;
            freq[2][i]=negative;freq[3][i]=high-low;
            flow[0][i]=prev;flow[1][i]=-prev;flow[3][i]=tail;
            int accel=0;
            for(Mask v=g[i];v;v&=v-1){
                int b=__builtin_ctzll(v);
                accel+=count[1][b]*3-count[2][b];
            }
            flow[2][i]=accel;
            for(int k=0;k<4;k++)value[k][i]=int(std::llround(z.score[i][k]*10000.));
        }
        auto norm=[](int *a){
            auto e=std::minmax_element(a,a+N);
            int lo=*e.first,range=std::max(1,*e.second-lo);
            for(int j=0;j<N;j++)a[j]=(int)((int64_t)(a[j]-lo)*10000/range);
        };
        for(int w=0;w<4;w++){norm(flow[w]);norm(freq[w]);norm(value[w]);}
        initCover(history);
    }
    void initCover(const std::vector<Mask>& h){
        Stream rng{z.seed^0x4356524d43514232ULL};
        for(int t=0;t<12;t++){
            int size=t==0?260:t==1?160:t==2?100:t==3?120:t==4?16:t==5?52:t==6?156:t==7?312:512;
            for(int j=0;j<size;j++){
                Mask v;
                if(t<=2)v=g[j+(t==2?160:0)];
                else if(t==3)v=g[j<40?4*j:j<80?160+(j-40)*60/40:j+140];
                else if(t<8)v=h[h.size()-1-j];
                else if(t==8)v=rng.uniform();
                else if(t==9)v=rng.replace(g[rng.draw(N)],3);
                else if(t==10)v=rng.replace(h[h.size()-1-rng.draw(156)],3);
                else{
                    v=0;while(bits(v)<6)v|=Mask(1)<<rng.select(g[rng.draw(N)]);
                }
                for(int i=0;i<N;i++)if(bits(g[i]&v)>=3)cover[t][i][j>>6]|=Mask(1)<<(j&63);
            }
        }
    }
    Set masks(const Ten& a)const{Set r;for(int i=0;i<10;i++)r[i]=g[a[i]];return r;}
    int total(const Ten& a)const{
        int s=0;for(int i=0;i<10;i++)for(int j=0;j<i;j++)s+=cost[a[i]][a[j]];return s;
    }
    Ten simple(int anchor)const{
        Costs sum{};
        Ten x{};x[0]=anchor;
        for(int t=1;t<10;t++){
            int prev=x[t-1];sum[prev]=100000000;
            int best=0;
            for(int i=0;i<N;i++){
                sum[i]+=cost[prev][i];
                if(sum[i]<sum[best])best=i;
            }
            x[t]=best;
        }return x;
    }
    Ten greedy(int family,int variant)const{
        Ten x{};
        Costs sum{},seen{},reuse{},higher{},trip{},h5{};
        bool used[N]{};
        int by=variant/4,level=variant%4;
        constexpr int strength[]={1,3,8,20};
        int mult=strength[level];
        MaskRow reached{};
        int tCover=(family-3)*4+by;
        static const int quotas[8][3]={{8,1,1},{7,2,1},{6,2,2},{5,3,2},{4,3,3},{3,3,4},{4,2,4},{2,3,5}};
        int remain[3]={};
        for(int k=0;k<3;k++)remain[k]=quotas[variant%8][k];
        for(int t=0;t<10;t++){
            int winner=-1;int best=std::numeric_limits<int>::max();
            if(family==6 && t<5)winner=out[0][t];
            if(family==10 && t==0){
                int j=26*level+by;
                winner=j;
            }
            if(winner<0){
                int quota=-1;
                if(family==1 && variant>=8){
                    quota=t%3;while(remain[quota]==0)quota=(quota+1)%3;
                }
                for(int i=0;i<N;i++){
                    if(used[i])continue;
                    int p=sum[i];
                    if(family==1){
                        if(remain[band(i)]==0 || (quota!=-1 && band(i)!=quota))continue;
                    }else if(family==2){
                        if(by==0)p+=mult*900*reuse[i];
                        if(by==1)p+=mult*1000*seen[i];
                        if(by==2)p+=mult*4000*trip[i];
                        if(by==3)p+=mult*1000*(reuse[i]+seen[i]*2);
                    }else if(family>=3 && family<=5){
                        const auto& row=cover[tCover][i];
                        int gain=0;
                        for(int k=0;k<8;k++)gain+=bits(row[k]&~reached[k]);
                        p-=mult*(family==4?450:150)*gain;
                    }else if(family==6){
                        if(by==0)p+=mult*500*reuse[i];
                        if(by==1)p-=mult*value[0][i]/8;
                        if(by==2)p+=mult*2500*(band(i)!=2);
                        if(by==3)p+=mult*2200*(band(i)!=(t-5)%3);
                    }else if(family==8)p-=mult*value[by][i]/5;
                    else if(family==9){
                        if(by==0)p+=mult*25*higher[i];
                        if(by==1)p+=mult*1000*h5[i];
                        if(by==2)p+=mult*500*std::max(seen[i]-1,0)*std::max(seen[i]-1,0);
                        if(by==3)p+=mult*(higher[i]*15+1000*trip[i]+200*reuse[i]);
                    }else if(family==10){
                        int zone=(t*(std::array<int,4>{1,3,7,9}[by])+level)%10;
                        if(i/26!=zone)continue;
                    }else if(family==11)p-=mult*freq[by][i]/6;
                    else if(family==13)p-=mult*flow[by][i]/6;
                    else assert(false);
                    if(p<best){winner=i;best=p;}
                }
            }
            assert(winner>=0 && !used[winner]);x[t]=winner;
            used[winner]=true;
            if(family==1)--remain[band(winner)];
            if(t==9)break;
            if(family>=3 && family<=5){
                for(int k=0;k<8;k++)reached[k]|=cover[tCover][winner][k];
            }
            for(int i=0;i<N;i++){
                int u=num[winner][i];sum[i]+=cost[winner][i];
                reuse[i]+=u;seen[i]=std::max(seen[i],u);
                trip[i]+=choose[u][3];
                higher[i]+=cohit4[u];h5[i]+=cohit5[u];
            }
        }
        return x;
    }
    Ten orthogonal(int variant)const{
        int by=variant/4,level=variant%4;
        double base=std::array<double,4>{0.0,.02,.08,.25}[level];
        double l[N][10],diag[N];bool used[N]{};
        Costs sum{};
        for(int i=0;i<N;i++)diag[i]=1.0;
        Ten x;
        for(int t=0;t<10;t++){
            int best=-1;double top=-1e20;
            for(int i=0;i<N;i++)if(!used[i]){
                double response=by==0?value[0][i]:by==1?value[1][i]:by==2?value[2][i]:value[3][i];
                double score=diag[i]+base*response/10000.-sum[i]/(by==0?500000.:by==1?150000.:by==2?40000.:80000.);
                if(score>top){top=score;best=i;}
            }
            assert(best>=0);used[best]=true;x[t]=best;
            double scale=std::sqrt(std::max(1.e-9,diag[best]));
            if(t==9)break;
            for(int i=0;i<N;i++)if(!used[i]){
                double dot=num[best][i]/6.;
                if(by==2)dot=dot*dot;
                if(by==3)dot=(dot-6./45)/(1-6./45);
                for(int k=0;k<t;k++)dot-=l[best][k]*l[i][k];
                double v=dot/scale;
                l[i][t]=v;diag[i]-=v*v;
                sum[i]+=cost[best][i];
            }
        }return x;
    }
    Ten repair(Ten x,int fixed,int limit,int preference)const{
        auto bonus=[&](int i){return preference==0?0:preference==1?value[0][i]/3:preference==2?value[0][i]:value[2][i]/2;};
        for(int it=0;it<limit;it++){
            int delta=0,slot=-1,best=-1;
            Ten burden{};
            for(int i=fixed;i<10;i++){
                for(int j=0;j<10;j++)if(j!=i)burden[i]+=cost[x[i]][x[j]];
                burden[i]-=bonus(x[i]);
            }
            for(int i=0;i<N;i++){
                if(std::find(x.begin(),x.end(),i)!=x.end())continue;
                int candidate=-bonus(i);
                for(int j:x)candidate+=cost[i][j];
                for(int k=fixed;k<10;k++){
                    int diff=candidate-cost[i][x[k]]-burden[k];
                    if(diff<delta){delta=diff;best=i;slot=k;}
                }
            }
            if(slot<0)break;
            x[slot]=best;
        }return x;
    }
    void exactPhase(){
        const std::vector<Mask> pool(g.begin(),g.end());
        Ten local=out[0];
        Layout current(masks(local));
        exact[0]=current.covered;
        int rounds=0;
        for(;rounds<8;rounds++){
            auto move=bestMove(current,pool);
            if(move.bound<=0)break;
            local[move.slot]=move.index;
            Layout trial(masks(local));
            assert(trial.covered==current.covered+move.bound);
            current=std::move(trial);
            if(rounds==0){out[257]=local;exact[1]=current.covered;}
        }
        if(rounds==0){out[257]=local;exact[1]=current.covered;}
        out[258]=local;exact[2]=current.covered;
        auto fixed=repair(out[0],5,12,0);
        int fixedExact=Layout(masks(fixed)).covered;
        out[259]=fixedExact>exact[0]?fixed:out[0];
        exact[3]=std::max(fixedExact,exact[0]);
        Ten best=out[258];int score=exact[2];
        if(exact[3]>score){best=out[259];score=exact[3];}
        std::vector<std::pair<int,int>> ranked;
        for(int j=1;j<=256;j++)ranked.emplace_back(total(out[j]),j);
        std::partial_sort(ranked.begin(),ranked.begin()+8,ranked.end());
        for(int j=0;j<8;j++){
            auto start=out[ranked[j].second];
            auto candidate=repair(start,0,8,0);
            int val=Layout(masks(candidate)).covered;
            if(val>score){best=candidate;score=val;}
        }
        for(int k=0;k<6;k++){
            Layout state(masks(best));auto move=bestMove(state,pool);
            if(move.bound<=0)break;
            best[move.slot]=move.index;
            score+=move.bound;
        }
        assert(Layout(masks(best)).covered==score && score>=exact[2] && score>=exact[0]);
        out[260]=best;exact[4]=score;
    }
    void generate(){
        out[0]=simple(0);
        const int anchors[16]={1,3,7,11,15,23,31,47,79,119,159,160,190,220,240,259};
        for(int family=0;family<16;family++)for(int v=0;v<16;v++){
            auto& y=out[1+16*family+v];
            if(family==0)y=simple(anchors[v]);
            else if(family==7){
                y=out[0];int best=total(y);
                Stream rng{z.seed^(0x8787330011274abeULL+v)};
                for(int k=0;k<4+(v%4)*2;k++){
                    int start=v<4?rng.draw(160):v<8?160+rng.draw(60):v<12?220+rng.draw(40):rng.draw(N);
                    auto q=simple(start);int val=total(q);
                    if(val<best){y=q;best=val;}
                }
            }else if(family==12)y=orthogonal(v);
            else if(family==14)y=repair(out[0],std::array<int,4>{0,3,5,7}[v/4],10,v%4);
            else if(family==15)y=repair(out[1+v],0,8,0);
            else y=greedy(family,v);
        }
        exactPhase();
        Stream rand{z.seed^0x756e69663033327FULL};
        Ten& control=out[261];
        for(int i=0;i<10;i++){
            int j;
            do{j=rand.draw(N);}while(std::find(control.begin(),control.begin()+i,j)!=control.begin()+i);
            control[i]=j;
        }
    }
};
int main(int argc,char** argv){
    if(argc!=7)return 2;
    tables();
    for(int s=0;s<=6;s++){
        assert(pairs[s]==joint(s,3));cohit4[s]=joint(s,4);cohit5[s]=joint(s,5);
    }
    std::ifstream historyFile(argv[1]);
    std::ifstream input(argv[2],std::ios::binary);std::ofstream output(argv[3],std::ios::binary);
    int lower=std::stoi(argv[4]),upper=std::stoi(argv[5]),panel=std::stoi(argv[6]);
    input.seekg(std::streamoff(panel)*(upper-lower+1)*sizeof(Input),std::ios::beg);
    if(!input||!output||!historyFile)return 3;
    std::vector<Mask> history;
    for(int r=lower;r<=upper;r++){
        while(history.size()<size_t(r-1)){
            int index,b;historyFile>>index;assert(index==int(history.size()+1));
            Mask m=0;
            for(int j=0;j<6;j++){historyFile>>b;m|=Mask(1)<<(b-1);}
            historyFile>>b;assert(historyFile && bits(m)==6);
            history.push_back(m);
        }
        Input z;input.read(reinterpret_cast<char*>(&z),sizeof(z));assert(input);
        Solve s(z,history);s.generate();
        std::array<uint16_t,models*10> packed;
        int off=0;
        for(auto& y:s.out){
            Ten copy=y;std::sort(copy.begin(),copy.end());
            assert(copy.front()>=0 && copy.back()<N && std::adjacent_find(copy.begin(),copy.end())==copy.end());
            for(int i:y)packed[off++]=i;
        }
        output.write(reinterpret_cast<const char*>(packed.data()),sizeof(packed));
        output.write(reinterpret_cast<const char*>(s.exact),sizeof(s.exact));
    }
    output.close();return output?0:4;
}
