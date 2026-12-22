#include <algorithm>
#include <array>
#include <bit>
#include <cassert>
#include <cstdint>
#include <cstdlib>
#include <cstdio>
using namespace std;
using U=uint64_t;
using Hand=array<U,10>;
struct Parents{
    Hand f,s;
    array<U,20> fixed;
    U salt;
};
struct Result{Hand hand[24];};
int main(){
    Parents p;
    while(fread(&p,sizeof(p),1,stdin)){
        auto x=p.f,y=p.s;
        int ratio[]={1,3,4,6,7,9};
        array<int,1024> bad{};
        array<int,10> conflicts{};
        int exposure[20]{},history[20]{};
        for(int k=0;k<10;k++)for(int j=0;j<10;j++){
            if(popcount(y[k]&x[j])>1)conflicts[k]|=1<<j;
        }
        for(int j=0;j<20;j++){
            U g=j<10?x[j]:y[j-10];
            for(auto a:p.fixed)exposure[j]+=popcount(g&a);
            // Fixed tie-break with no draw information.
            U z=(g^p.salt)*0x9e3779b97f4a7c15ULL;
            history[j]=(z^(z>>27))%257;
        }
        int val[4][11];Hand selected[4][11];
        for(auto& line:val)fill_n(line,11,-1000000000);
        for(unsigned bits=0;bits<1024;bits++){
            if(bits)bad[bits]=bad[bits&(bits-1)]|conflicts[countr_zero(bits)];
            int take=popcount(bits),need=10-take;
            unsigned available=1023^bad[bits];
            if(popcount(available)<need)continue;
            unsigned slots=available;
            // Enumerate all legal completions using the next fixed-size subset.
            unsigned k=popcount(available),lim=1u<<k;
            int index[10],idx=0;
            for(;slots;slots&=slots-1)index[idx++]=countr_zero(slots);
            for(unsigned comb=(1u<<need)-1;comb<lim;){
                int used=0,flow=0,random=0;
                U union0=0,twice=0,three=0;
                Hand candidate;
                auto insert=[&](int j,U g){
                    candidate[used++]=g;flow+=exposure[j];random+=history[j];
                    three|=twice&g;twice|=union0&g;union0|=g;
                };
                for(auto f=comb;f;f&=f-1){
                    int bit=index[countr_zero(f)];
                    insert(bit,x[bit]);
                }
                for(auto s=bits;s;s&=s-1){int bit=countr_zero(s);insert(10+bit,y[bit]);}
                assert(used==10);
                int qty=popcount(union0),repeat=popcount(three);
                int score[4]={qty*5500-repeat*1200+random,flow*2600+random,
                    -abs(flow-135)*3600+qty*710+random,random};
                for(int z=0;z<4;z++)if(score[z]>val[z][take]){
                    val[z][take]=score[z];selected[z][take]=candidate;
                }
                if(!comb)break;
                unsigned c=comb&-comb,r=comb+c;
                comb=r|(((r^comb)>>2)/c);
            }
        }
        Result answer;
        for(int i=0;i<6;i++)for(int mode=0;mode<4;mode++){
            int at=-1;
            for(int j=0;j<=10;j++)if(val[mode][j]>-1000000000){
                int gap=abs(j-ratio[i]);
                if(at<0||gap<abs(at-ratio[i])||(gap==abs(at-ratio[i])&&val[mode][j]>val[mode][at]))at=j;
            }
            assert(at>=0);
            answer.hand[4*i+mode]=selected[mode][at];
        }
        assert(fwrite(&answer,sizeof(answer),1,stdout)==1);
    }
    assert(feof(stdin)&&!ferror(stdin));
}
