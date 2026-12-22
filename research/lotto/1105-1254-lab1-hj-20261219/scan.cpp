#include <algorithm>
#include <array>
#include <bit>
#include <cstdint>
#include <cstdio>
#include <cassert>
#include <cstdlib>
using namespace std;
using U=uint64_t;
constexpr int M=32,K=24;
using Ten=array<U,10>;
struct Input{U salt; Ten h,j; array<U,20> fixed; U prev[100];};
struct Ranks{
    int n=0;
    int64_t val[K]{};U card[K]{};
    void add(int64_t v,U x){
        if(n==K && v<=val[K-1])return;
        int at=min(n,K-1);
        while(at && val[at-1]<v){
            val[at]=val[at-1];card[at]=card[at-1];at--;
        }
        val[at]=v;card[at]=x;if(n<K)n++;
    }
};
U mix(U x){x=(x^(x>>30))*0xbf58476d1ce4e5b9ULL;x=(x^(x>>27))*0x94d049bb133111ebULL;return x^(x>>31);}
int main(){
  Input a;array<U,12000> pool;
  while(fread(&a,sizeof(a),1,stdin)){
    assert(fread(&pool,sizeof(pool),1,stdin));
    Ranks bins[M];int freq[45]{},pairs[45][45]{},recent[45]{},total[45]{},observed[45][45]{};
    for(U x:pool){
        for(U v=x;v;v&=v-1){
            int i=countr_zero(v);freq[i]++;
            for(U y=v&(v-1);y;y&=y-1)pairs[i][countr_zero(y)]++;
        }
    }
    for(int t=0;t<100;t++){
        for(U v=a.prev[t];v;v&=v-1){
            int i=countr_zero(v);recent[i]+=(t<16);total[i]++;
            for(U y=v&(v-1);y;y&=y-1)observed[i][countr_zero(y)]++;
        }
    }
    U fh=0,fj=0;int skip=0;
    for(U x:a.h)fh|=x;
    for(U x:a.j)fj|=x;
    for(U x:pool){
        int hi=0,ji=0,hpair=0,jpair=0,hmax=0,jmax=0,multi=0,fp=0,fi=0,fmax=0;
        for(int k=0;k<10;k++){
            int s=popcount(a.h[k]&x),z=popcount(a.j[k]&x);
            hi+=s;ji+=z;hpair+=s*(s-1)/2;jpair+=z*(z-1)/2;
            hmax=max(hmax,s);jmax=max(jmax,z);multi+=(s>=3)+(z>=3);
        }
        if(hmax==6||jmax==6){skip++;continue;}
        for(U y:a.fixed){
            int z=popcount(x&y);
            fi+=z;fp+=z*(z-1)/2;fmax=max(fmax,z);
        }
        assert(fmax<6);
        int nums=0,dual=0,latest=0,history=0,oldpair=0,sum=0;
        for(U v=x;v;v&=v-1){
            int i=countr_zero(v);nums+=freq[i];latest+=recent[i];history+=total[i];sum+=i+1;
            for(U y=v&(v-1);y;y&=y-1){int j=countr_zero(y);dual+=pairs[i][j];oldpair+=observed[i][j];}
        }
        int ph=hi+4*hpair,pj=ji+4*jpair,common=popcount(x&fh&fj),rare=popcount(x&~(fh|fj));
        int cover=ph+pj,dm=popcount(a.prev[0]&x),gap=popcount(x&(x>>1));
        int votes[]={0,-cover,-hi-ji+8*rare, -8*max(hmax,jmax)-max(ph,pj),-cover-fi-4*fp,
          4*rare-2*common-abs(hi-ji),-hpair-jpair-4*multi,-abs(hi-ji)*6-cover,
          10*hmax+ph-pj,10*jmax+pj-ph,6*min(hmax,jmax)+min(ph,pj),common*7+cover,
          -8*abs(hmax-3)-8*abs(jmax-3)-abs(ph-pj),min(hpair,jpair)*7+multi*5,20*max(hmax,jmax)-abs(hi-ji),-cover+fi+3*fp,
          -fi-4*fp-5*fmax,fi+4*fp, -abs(fi-16)-abs(fp-4)*2,-abs(sum-138)-4*abs(gap-1),
          -dual,-nums,dual,nums,
          6*latest-history,history-6*latest,oldpair,-oldpair,
          latest*4+history,-latest*4-history,-abs(dm-1)*20-abs(latest-13)*3-abs(history-80),-20*dm-cover};
        static_assert(size(votes)==M);
        U salt=mix(x^a.salt);
        for(int m=0;m<M;m++){
            int64_t s=int64_t(votes[m])*4294967296LL+uint32_t(mix(salt+U(m)*0x9e3779b97f4a7c15ULL));
            bins[m].add(s,x);
        }
    }
    assert(skip>=10 && skip<=20);
    for(auto& r:bins){
        assert(r.n==K);
        assert(fwrite(r.card,sizeof(U),K,stdout)==K);
    }
  }
  assert(feof(stdin)&&!ferror(stdin));
}
