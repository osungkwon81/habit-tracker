#include "methods.hpp"
#define main unused_runner
#include "run.cpp"
#undef main
struct Complement {
    const Scene& z;
    const Spec& s;
    Rng rng;
    int freq[45]{},weight[7]{},repeat[7]{};
    Ten g{};
    Complement(const Scene& scene,const Spec& spec):z(scene),s(spec),rng{z.x.seed^0xfb3f499f1f505bdcULL}{
        for(int i=0;i<=6;i++){
            int base=s[1]==0?cost[i]-400:s[1]==1?3000*i+7000*C[i][2]+18000*C[i][3]:2500*i+10500*C[i][2];
            weight[i]=base+s[2]*C[i][2]+s[3]*(i>=3);
            repeat[i]=i==1?s[4]:0;
        }
    }
    void place(int i,U m){
        for(U x=g[i];x;x&=x-1)--freq[low(x)];
        for(U x=m;x;x&=x-1)++freq[low(x)];
        g[i]=m;
    }
    int loadCost(int ball)const{
        int n=freq[ball]+z.freq[ball];
        int cost=s[5]*(n-3)+s[6]*freq[ball];
        if(s[0]==2)cost+=n>=4?s[10]:-s[10]*(3-n);
        return cost;
    }
    int price(U m)const{
        int v=0;
        for(U x:z.base)v+=weight[bits(x&m)];
        for(U x:g)if(x){
            int n=bits(x&m);if(n>1)return INT_MAX/4;
            v+=repeat[n];
        }
        for(;m;m&=m-1)v+=loadCost(low(m));
        return v;
    }
    U greedy(int pass){
        U m=0;
        for(int i=0;i<6;i++){
            int score=INT_MAX;U chosen=0;
            for(U y=FULL^m;y;y&=y-1){
                U b=y&-y;int val=loadCost(low(y));bool valid=true;
                for(U x:g)if(x&b){
                    if(m&x){valid=false;break;}
                    val+=repeat[1];
                }
                if(!valid)continue;
                for(U x:z.base)if(x&b){int n=bits(x&m);val+=weight[n+1]-weight[n];}
                val+=rng.roll(1+s[7]+pass*s[8]);
                if(val<score)score=val,chosen=b;
            }
            if(!chosen)return 0;
            m|=chosen;
        }
        return m;
    }
    Response run(){
        for(int j=0;j<10;j++){
            U m=0;int best=INT_MAX;
            for(int p=0;p<s[9];p++){
                U x=greedy(p);if(!x||matchesOther(z.x,x))continue;
                int v=price(x);if(v<best)m=x,best=v;
            }
            if(!m)return {z.x.second,1};
            place(j,m);
        }
        for(int step=0;step<s[11];step++){
            int i=rng.roll(10),j=rng.roll(10);U a=g[i],b=g[j];
            if(s[0]==1&&i!=j&&rng.roll(3)){
                U move=sampleOne(a&~b,rng)|sampleOne(b&~a,rng);
                U p=a^move,q=b^move;
                if(matchesOther(z.x,p)||matchesOther(z.x,q))continue;
                place(i,0);place(j,0);
                bool accept=price(p)+price(q)<price(a)+price(b);
                place(i,accept?p:a);place(j,accept?q:b);
            }else{
                place(i,0);U x=sampleOne(a,rng),y=sampleOne(FULL^a,rng);
                if(step%2)for(int l=0;l<2;l++){
                    U b1=sampleOne(a,rng),b2=sampleOne(FULL^a,rng);
                    if(loadCost(low(b1))>loadCost(low(x)))x=b1;
                    if(loadCost(low(b2))<loadCost(low(y)))y=b2;
                }
                U p=a^x^y;
                place(i,!matchesOther(z.x,p)&&price(p)<price(a)?p:a);
            }
        }
        return {g,0};
    }
};
int main(int argc,char**argv){
    init();bool cap=string(argv[1])=="capture";
    auto data=load(cap?2:stoi(argv[2]));
    if(!cap){
        vector<Scene> scenes;
        for(auto& x:data)scenes.emplace_back(x,false);
        int k;string word;
        while(cin>>k>>word){
            auto s=parseSpec(word);Report stats;
            for(auto& z:scenes)stats.add(z,Complement(z,s).run());
            stats.show();
        }
        return 0;
    }
    auto s=parseSpec(argv[3]);string file=argv[4];
    assert(!filesystem::exists(file));ofstream f(file+".part",ios::binary);assert(f);
    Report stats;int n=0;
    for(int i=0;i<(int)data.size();i++){
        Scene z(data[i],false);
        bool test=i==0||i==17400||(i>=2400&&i<17400&&((i-2400)/150==(i%150*37+19)%100));
        stats.add(z,Complement(z,s).run(),&f,test);n+=test;
    }
    f.close();assert(f&&n==152);filesystem::rename(file+".part",file);
    cout<<n<<' ';stats.show();
}
