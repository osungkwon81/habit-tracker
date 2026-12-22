#include "../1105-1254-lab1-coverage-20261217/common.hpp"
#include <map>
constexpr int lim=260;
U shift45(U x,int k){return ((x<<k)&FULL)|(x>>(45-k));}
struct Orbit {
    U x;
    int id[56]{};
    int n=0;
    static int classes(int i,int j,int k){
        int a=j-i,b=k-j,c=i+45-k;
        return min({a*45+b,b*45+c,c*45+a});
    }
    Orbit(U m):x(m){
        for(U a=m;a;a&=a-1){
            int i=low(a);
            for(U b=a&(a-1);b;b&=b-1){
                int j=low(b);id[n++]=min(j-i,45-j+i);
                for(U c=b&(b-1);c;c&=c-1){
                    int k=low(c);id[n++]=23+classes(i,j,k);
                    for(U d=c&(c-1);d;d&=d-1){
                        int h=low(d),p=j-i,q=k-j,r=h-k,s=i+45-h;
                        int key=min({(p*45+q)*45+r,(q*45+r)*45+s,(r*45+s)*45+p,(s*45+p)*45+q});
                        id[n++]=2100+key;
                    }
                }
            }
        }
        assert(n==50);
    }
};
int cnt[100000]{};
long long inc(const Orbit& g,int sign){
    long long diff=0;
    for(int k=0;k<g.n;k++){
        int j=g.id[k];
        int w=j<23?6900:j<2100?(j==23+15*45+15?1410:470):3606;
        if(sign>0)diff+=w*cnt[j]++;
        else diff-=w*(--cnt[j]);
    }
    return diff;
}
int main(int argc,char**argv){
    assert(argc==4);tables();Rng rng{0xab40c35726ULL+stoi(argv[1])};
    int n=stoi(argv[1]),steps=stoi(argv[2]);vector<Orbit> bag;
    Index tabu;long long value=0;
    auto can=[&](U m){
        for(int j=1;j<45;j++)if(shift45(m,j)==m)return false;
        return !tabu.present(m);
    };
    for(int i=0;i<n;i++){
        U m;do m=rng.draw();while(!can(m));
        for(int j=0;j<45;j++)assert(tabu.add(shift45(m,j)));
        bag.emplace_back(m);value+=inc(bag.back(),1);
    }
    auto best=bag;auto bestval=value;
    for(int i=0;i<steps;i++){
        int z=rng.roll(n);auto a=bag[z];U m=a.x;
        int q=rng.roll(6);U v=m;while(q-->0)v&=v-1;
        U b=1ULL<<rng.roll(45);if(b&m)continue;
        U y=(m^(v&-v))|b;if(tabu.present(y))continue;
        if(shift45(y,15)==y)continue;
        Orbit c(y);long long d=inc(a,-1);d+=inc(c,1);
        double u=1.0-double(i)/steps;
        if(d<=0||rng.roll(1000000)<1000000.0*exp(-d/(1+18000*u*u*u))){
            value+=d;
            for(int j=0;j<45;j++){
                tabu.mark[rank6(shift45(m,j))]=0;
                assert(tabu.add(shift45(y,j)));
            }
            bag[z]=c;
            if(value<bestval){bestval=value;best=bag;}
        }else{inc(c,-1);inc(a,1);}
    }
    assert(!filesystem::exists(argv[3]));ofstream file(argv[3]);
    for(auto& a:best)file<<a.x<<'\n';
    cout<<n<<" "<<bestval<<endl;
}
