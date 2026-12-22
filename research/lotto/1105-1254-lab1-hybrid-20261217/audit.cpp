#include <cstdint>
#include <iostream>
#include <array>
#include <vector>
#include <algorithm>
#include <cassert>
using namespace std;
using U=uint64_t;
constexpr int total=8145060,words=(total+63)/64;
using Field=vector<U>;
int choose[46][7]{};
template<class F> void subsets(const int* v,int n,int k,int pos,U m,F& use){
    if(!k){use(m);return;}
    for(int i=pos;i<=n-k;i++)subsets(v,n,k-1,i+1,m|(U(1)<<v[i]),use);
}
void mark(Field& f,U ticket){
    int yes[6],no[39],ny=0,nn=0;
    assert(__builtin_popcountll(ticket)==6&&ticket<(U(1)<<45));
    for(int i=0;i<45;i++){
        if(ticket>>i&1)yes[ny++]=i;else no[nn++]=i;
    }
    int count=0;
    auto record=[&](U m){
        int id=0;
        for(int i=1;i<=6;i++){
            id+=choose[__builtin_ctzll(m)][i];m&=m-1;
        }
        assert(id>=0&&id<total);
        f[id>>6]|=U(1)<<(id&63);count++;
    };
    for(int hit=3;hit<=6;hit++){
        auto inside=[&](U m){subsets(no,39,6-hit,0,m,record);};
        subsets(yes,6,hit,0,0,inside);
    }
    assert(count==194130);
}
int main(){
    ios::sync_with_stdio(false);cin.tie(nullptr);
    for(int n=0;n<=45;n++){choose[n][0]=1;if(n)for(int k=1;k<=6;k++)choose[n][k]=choose[n-1][k-1]+choose[n-1][k];}
    assert(choose[45][6]==total);
    int seed,round,ref,count;
    while(cin>>seed>>round>>ref>>count){
        Field anchors(words),local(words);
        for(int i=0;i<20;i++){U g;cin>>g;mark(anchors,g);}
        int fixed=0;for(auto a:anchors)fixed+=__builtin_popcountll(a);assert(fixed==ref);
        for(int j=0;j<count;j++){
            int own,joint;cin>>own>>joint;
            fill(local.begin(),local.end(),0);
            for(int i=0;i<10;i++){U g;cin>>g;mark(local,g);}
            int v=0,w=0;
            for(int i=0;i<words;i++){
                v+=__builtin_popcountll(local[i]);w+=__builtin_popcountll(local[i]|anchors[i]);
            }
            assert(v==own&&w==joint&&cin);
            cout<<seed<<','<<round<<','<<j<<','<<fixed<<','<<v<<','<<w<<'\n';
        }
    }
}
