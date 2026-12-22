#include "base.hpp"
// Smoothed frequency and previous-draw transition of two-digit endings.
struct Model{
    static constexpr bool useA=false;
    int past[282]{},n{};
    array<double,10> units{},tens{};
    array<array<double,10>,10> pair{};
    double total{};
    static Spec spec(mt19937_64& g,int id){
        Spec c{};
        int bounds[]={275,12,9,9,9,8,2,10,9,10,7,3};
        for(int i=0;i<12;i++)c[i]=g()%bounds[i];
        c[0]+=8;
        return c;
    }
    void prepare(const History& h,int r,const Batch&){
        n=r-1;for(int i=0;i<min(n,282);i++)past[i]=h[r-1-i];
    }
    void begin(const Spec& c){
        int len=min(n,c[0]);
        double decay=exp(-0.65*c[1]/len),w=1.;
        array<double,10> u{},t{};
        array<array<double,10>,10> obs{};
        for(int i=0;i<len;i++,w*=decay){
            int x=past[i]%100,a=x%10,b=x/10;
            double v=w;
            if(i+1<len){
                int y=past[i+1]%100;
                if(y%10==past[0]%10)v+=w*c[2];
                if(y/10==past[0]/10%10)v+=w*c[3];
            }
            u[a]+=v;t[b]+=v;obs[a][b]+=v;
        }
        double floor=0.5+c[5]*1.25;
        total=0;
        for(int a=0;a<10;a++){
            double sum=0;
            for(int b=0;b<10;b++){
                double v=floor+.12*t[b]+c[4]*obs[a][b];
                sum+=pair[a][b]=pow(v,.5*(c[8]-3));
            }
            tens[a]=sum;
            double v=pow(floor+u[a],.5*(c[7]-4));
            if(c[6]&&a==past[0]%10)v=0;
            total+=units[a]=v;
        }
    }
    Batch issue(const Spec& c,uint64_t key)const{
        auto left=units;double space=total;
        Batch answer{};
        for(int k=0;k<4;k++){
            int a=weighted(left,space,key+10007*k);
            space-=left[a];left[a]=0;
            int b=weighted(pair[a],tens[a],key+37+10007*k);
            int front=choice(key+127+10007*k,10000);
            if(choice(key+410+10007*k,10)<c[9]){
                int j=choice(key+301+10007*k,min(n,c[0]));
                front=past[j]/100;
                if(c[11]!=0){
                    int shift=c[11]==1?a-past[j]%10:b-past[j]/10%10;
                    front=wrap(front+shift*(1+c[10]),10000);
                }
            }
            answer[k]=front*100+b*10+a;
        }
        sort(answer.begin(),answer.end(),[](int x,int y){return x%10<y%10;});
        return answer;
    }
};
#include "search.hpp"
