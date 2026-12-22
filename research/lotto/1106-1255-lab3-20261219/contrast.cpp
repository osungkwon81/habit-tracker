#define main layout_search_only
#include "geometry.cpp"
#undef main
#define main upper_count_only
#include "upper.cpp"
#undef main
// Secondary comparisons on the entire draw space. No draw numbers, hot/cold signals or observed ranks.
bool permitted(const Ten &g,int k){
    if(!valid(g))return false;
    if(k==4)return true;
    U all=0,twice=0,thrice=0;
    int mx=0;
    for(int a=0;a<10;a++){
        thrice|=twice&g[a];twice|=all&g[a];all|=g[a];
        for(int b=0;b<a;b++)mx=max(mx,bits(g[a]&g[b]));
    }
    if(k==0)return mx>=2;
    if(k==1)return thrice!=0;
    if(k==2)return bits(all)<45;
    return mx>=3;
}
Ten startPoint(int k,Rng& r){
    Ten a=direct(1);
    if(k==0||k==3){
        int n=k==0?2:3;
        while(bits(a[0]&a[1])<n)a[0]^=sampleOne(a[0]&~a[1],r)|sampleOne(a[1]&~a[0],r);
    }else if(k==1){
        a[6]^=sampleOne(a[6],r)|(a[0]&a[1]);
    }else if(k==2){
        a[6]^=sampleOne(a[6],r)|sampleOne(a[7],r);
    }else a=independent(r);
    assert(permitted(a,k));return a;
}
int main(int argc,char**argv){
    tables();
    const long end=stol(argv[1]);
    const long begin=time(nullptr);assert(begin<end);
    Rng r{0x5225166D1F202612ULL};
    ofstream out("result/contrast.tsv");assert(out);
    cout<<"start "<<begin<<' '<<end<<endl;
    for(int k=0;k<5;k++){
        long stop=begin+(end-begin)*(k+1)/5;
        Ten win=startPoint(k,r);
        int top=single(win);
        long long tested=1,n=0;
        array<Ten,12> pool;
        for(auto& g:pool)g=startPoint(k,r);
        do{
            auto &target=pool[r.roll(pool.size())];
            Ten a=n%5==0?win:n%5==1?target:startPoint(k,r);
            int cur=single(a);tested++;
            for(int t=0;t<120;t++){
                Ten b=a;
                if(k==4 && r.roll(6)==0){
                    const auto &other=pool[r.roll(pool.size())];
                    for(int j=0;j<10;j++)if(!r.roll(4))b[j]=other[j];
                    if(!valid(b))continue;
                }else{
                    int span=r.roll(5)?1:r.roll(5)+2;
                    while(span--) b=mutate(b,r,r.roll(5));
                }
                if(a==b||!permitted(b,k))continue;
                ++tested;
                int v=single(b);
                if(v>top)win=b,top=v;
                double temp=(n%4==0?11000:n%4==1?1600:4400)*pow(0.001,t/120.);
                if(v>=cur||r.roll(1000000)<1e6*exp((v-cur)/temp))a=b,cur=v;
            }
            target=a;
            n++;
        }while(time(nullptr)<stop);
        auto check=complete(win);
        assert(check[0]==top&&check[1]==unionAt(win,4)&&check[2]==unionAt(win,5)&&check[3]==10&&permitted(win,k));
        Detail d(win);
        out<<k<<'\t'<<time(nullptr)<<'\t'<<n<<'\t'<<tested;
        for(int count:check)out<<'\t'<<count;
        out<<'\t'<<d.seen<<'\t'<<d.maxOverlap;tenout(out,win);out<<endl;
        cout<<k<<' '<<n<<' '<<tested<<' '<<top<<' '<<time(nullptr)<<endl;
    }
}
