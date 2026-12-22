#include <cmath>
#include <numeric>
#include <iostream>
#include <cstdint>
#define main archived_runner
#include "../1001-1250-case10-exact-swap-20261207/optimizer.cpp"
#undef main
struct Rand{
    Mask s;
    Mask next(){Mask z=(s+=0x9e3779b97f4a7c15ULL);z=(z^(z>>30))*0xbf58476d1ce4e5b9ULL;z=(z^(z>>27))*0x94d049bb133111ebULL;return z^(z>>31);}
    int below(Mask n){return int(next()%n);}
    double fraction(){return (next()>>11)*0x1.0p-53;}
};
static constexpr int n=260,loops=6000;
double temperature[loops];
struct Batch{
    Mask seed,g[n];double unused[n][4];
};
struct Search{
    const Batch& w;
    int a[n][n];
    explicit Search(const Batch& v):w(v){
        for(int i=0;i<n;++i)for(int j=0;j<n;++j)a[i][j]=pairs[bits(w.g[i]&w.g[j])]-pairs[0];
    }
    int cost(const Ten& t)const{
        int c=0;for(int i=0;i<10;++i)for(int j=0;j<i;++j)c+=a[t[i]][t[j]];return c;
    }
    Set masks(const Ten& t)const{
        Set z;for(int i=0;i<10;i++)z[i]=w.g[t[i]];return z;
    }
    void descend(Ten& y,int fixed)const{
        for(int rep=0;rep<12;rep++){
            Ten burden{};
            for(int k=fixed;k<10;k++)for(int t=0;t<10;t++)if(k!=t)burden[k]+=a[y[k]][y[t]];
            int best=0,s=-1,v=-1;
            for(int i=0;i<n;++i){
                const int* row=a[i];int b=0;
                for(int u:y)b+=row[u];
                if(b>=a[i][i])continue;
                for(int k=fixed;k<10;k++){
                    int delta=b-row[y[k]]-burden[k];
                    if(delta<best){best=delta;s=k;v=i;}
                }
            }
            if(s==-1)break;
            y[s]=v;
        }
    }
    std::pair<Ten,int> solve(const Ten& start,int startFair,int fixed)const{
        Rand rng{w.seed^(0x53414d4f56450023ULL+fixed)};
        Ten best=start;
        int covered=startFair;
        assert(Layout(masks(best)).covered==startFair);
        for(int restart=0;restart<6;restart++){
            Ten current=restart%2==0?best:start;
            int currentCost=cost(current),low=currentCost;
            Ten saved=current;
            for(int rep=0;rep<loops;rep++){
                Ten trial=current;
                int roll=rng.below(10);
                int steps=roll<6?1:roll<9?2:3;
                int diff=0,changed=0;
                for(int j=0;j<steps;j++){
                    int slot;
                    do{slot=fixed+rng.below(10-fixed);}while(changed&(1<<slot));
                    changed|=1<<slot;
                    int enter;
                    do{enter=rng.below(n);}while(std::find(trial.begin(),trial.end(),enter)!=trial.end());
                    int leave=trial[slot];
                    for(int k=0;k<10;k++)if(k!=slot)diff+=a[enter][trial[k]]-a[leave][trial[k]];
                    trial[slot]=enter;
                }
                if(diff<=0 || (diff<25*temperature[rep] && rng.fraction()<std::exp(-diff/temperature[rep]))){
                    current=trial;currentCost+=diff;
                    if(currentCost<low){saved=current;low=currentCost;}
                }
            }
            assert(cost(saved)==low);
            descend(saved,fixed);
            if(saved==best)continue;
            int fair=Layout(masks(saved)).covered;
            if(fair>covered){best=saved;covered=fair;}
        }
        assert(std::equal(best.begin(),best.begin()+fixed,start.begin()));
        return {best,covered};
    }
};
int main(int argc,char** argv){
    if(argc!=4)return 1;
    tables();
    for(int i=0;i<loops;i++)temperature[i]=(pairs[1]-pairs[0])*1.75*std::pow(.028,double(i)/loops);
    static_assert(sizeof(Batch)==10408);
    std::ifstream input(argv[1],std::ios::binary),base(argv[2],std::ios::binary);
    std::ofstream output(argv[3],std::ios::binary);
    if(!input || !base || !output)return 2;
    Batch w;
    while(input.read(reinterpret_cast<char*>(&w),sizeof(w))){
        Search optim(w);
        uint16_t picks[262][10];
        int cov[5];
        base.read(reinterpret_cast<char*>(picks),sizeof(picks));
        base.read(reinterpret_cast<char*>(cov),sizeof(cov));assert(base);
        for(int i=0;i<2;i++){
            Ten before;std::copy_n(picks[260-i],10,before.begin());
            auto result=optim.solve(before,cov[4-i],i*5);
            output.write(reinterpret_cast<const char*>(result.first.data()),40);
            output.write(reinterpret_cast<const char*>(&result.second),4);
        }
    }
    output.close();
    return output?0:3;
}
