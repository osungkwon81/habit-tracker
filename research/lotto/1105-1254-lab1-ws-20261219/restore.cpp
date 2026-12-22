#include <algorithm>
#include <array>
#include <bit>
#include <cassert>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
using namespace std;
using U=uint64_t;
using Ten=array<U,10>;
struct Job{
    Ten f,s;
    array<U,20> anchors;
    U salt;
    array<U,2440> options;
};
U mix(U v){
    v=(v^(v>>30))*0xbf58476d1ce4e5b9ULL;
    v=(v^(v>>27))*0x94d049bb133111ebULL;
    return v^(v>>31);
}
struct Pack{
    Ten g{};
    int number=0,total=0;
    U used=0,twice=0;
    bool allowed(U x)const{
        for(int i=0;i<number;i++)if(popcount(x&g[i])>=2)return false;
        return true;
    }
    void append(U x,int coverage){
        assert(allowed(x)&&number<10);
        twice|=used&x;used|=x;
        g[number++]=x;total+=coverage;
    }
};
int main(){
    Job j;
    int target[]={120,136,148,160,172,188,204,160,175,190,165,150};
    while(fread(&j,sizeof(j),1,stdin)){
        int coverage[2440]{},duplicate[2440]{};
        for(int i=0;i<2440;i++){
            for(auto f:j.anchors){
                int v=popcount(f&j.options[i]);coverage[i]+=v;duplicate[i]+=v*(v-1)/2;
            }
        }
        for(int flip=0;flip<2;flip++)for(int keep:{2,4,6,8})for(int mode=0;mode<12;mode++){
            U seed=mix(j.salt+210139*flip+keep*991+mode);
            Pack p;
            auto get=[&](int origin,int pos){return (origin?j.s:j.f)[pos];};
            for(int t=0;t<keep;t++){
                int want=flip^int(t%4==1);
                int start=mix(seed+11*t)%10;
                for(int pass=0;pass<2&&p.number==t;pass++){
                    for(int k=0;k<10;k++){
                        U a=get(want^pass,(start+k)%10);
                        if(!p.allowed(a))continue;
                        int c=0;for(U h:j.anchors)c+=popcount(h&a);
                        p.append(a,c);break;
                    }
                }
                if(p.number==t)break;
            }
            for(int t=p.number;t<10;t++){
                int start=mix(seed+t*998039)%2440;
                int best=-100000000,pos=-1;
                for(int step=0;step<2440&&(step<96||pos<0);step++){
                    int k=(start+step*47)%2440;
                    U x=j.options[k];if(!p.allowed(x))continue;
                    int reuse=popcount(x&p.used),third=popcount(x&p.twice);
                    int score=-abs(target[mode]-p.total-(10-t)*coverage[k])*24;
                    if(mode<7)score-=reuse*47+third*105;
                    else if(mode<10)score-=duplicate[k]*95+reuse*90;
                    else score-=30*abs(2-reuse)+195*third;
                    if(score>best){best=score;pos=k;}
                }
                if(pos<0)break;
                p.append(j.options[pos],coverage[pos]);
            }
            const auto& g=p.number==10?p.g:(flip?j.s:j.f);
            assert(fwrite(&g,sizeof(g),1,stdout)==1);
        }
    }
    assert(feof(stdin)&&!ferror(stdin));
}
