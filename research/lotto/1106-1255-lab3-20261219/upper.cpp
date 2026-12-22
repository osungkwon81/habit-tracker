#include "geometry.hpp"
template<class F>inline void each(U scope,int k,F fn,U left=0){
    if(k==0){fn(left);return;}
    while(bits(scope)>=k){
        U y=scope&-scope;scope^=y;each(scope,k-1,fn,left|y);
    }
}
// For each outcome with m hits subtract m-1. Assign each extra hit to its first matching game.
int unionAt(const Ten& hand,int q){
    int count=10*(q==4?11350:235);
    for(int i=1;i<10;i++)for(int j=0;j<i;j++){
        U common=hand[i]&hand[j],a=hand[i]^common,b=hand[j]^common,outer=FULL^(a|b|common);
        int s=bits(common);
        if(s<2*q-6)continue;
        bool check=false;
        for(int u=0;u<j;u++)if(bits(hand[u]&hand[i])>=2*q-6&&bits(hand[u]&hand[j])>=2*q-6)check=true;
        for(int k=2*q-6;k<=s;k++){
          int l=max(0,q-k);
          for(int f=l;f<=6-s;f++)for(int g=l;g<=6-s;g++){
            int n=6-k-f-g;
            if(n<0)continue;
            if(!check){
               count-=C[s][k]*C[6-s][f]*C[6-s][g]*C[33+s][n];continue;
            }
            each(common,k,[&](U w){each(a,f,[&](U x){each(b,g,[&](U y){each(outer,n,[&](U z){
               U v=w|x|y|z;
               for(int p=0;p<j;p++)if(bits(hand[p]&v)>=q)return;
               --count;
            });});});});
          }
        }
    }
    assert(count>0&&count<=10*(q==4?11350:235));return count;
}
array<int,4> complete(const Ten& g){
    array<int,7> exact{};
    for(U m=63;m<=FULL;){
        int n=0;
        for(auto w:g)n=max(n,bits(m&w));
        ++exact[n];
        U b=m&-m;U p=m+b;m=p|(((m^p)>>2)/b);
    }
    assert(accumulate(exact.begin(),exact.end(),0)==ALL&&exact[6]==10);
    return {ALL-exact[0]-exact[1]-exact[2],exact[4]+exact[5]+10,exact[5]+10,10};
}
int main(int argc,char**argv){
    tables();string tag=argv[1],folder="result/"+tag+"/";
    int lo=stoi(argv[2]),hi=stoi(argv[3]);
    ifstream ids("result/"+tag+".codes");int k,n=0;while(ids>>k)n++;assert(n>0);
    for(int p=lo;p<=hi;p++){
        string file=folder+to_string(p);
        ifstream in(file+".decks",ios::binary);
        assert(in&&!filesystem::exists(file+".high"));
        ofstream out(file+".high",ios::binary);
        for(int j=0;j<150*n;j++){
            Ten g;assert(in.read((char*)&g,sizeof(g))&&valid(g));
            int v4=unionAt(g,4),v5=unionAt(g,5);
            if(j<n&&p==lo){auto r=complete(g);assert(r[0]==single(g)&&r[1]==v4&&r[2]==v5);}
            emit(out,v4);emit(out,v5);
        }
        assert(in.peek()==EOF);out.close();assert(out);
        if(p==lo||p==hi||p%10==0)cout<<tag<<' '<<p<<' '<<time(nullptr)<<endl;
    }
}
