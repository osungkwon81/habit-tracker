#include "walking.hpp"
int main(){
    auto y=load();
    ofstream log("controls.csv");
    log<<"exclude,seed,start,end,p7,p6,p5,p4,p3,p1,f7,f6,f5,f4,f3,f1\n";
    array<int,6> lo{2,31,94,157,220,283},hi{30,93,156,219,282,345};
    for(int mode=0;mode<=1;mode++)for(int s=0;s<16384;s++){
        uint64_t seed=mix(root+2939337ULL*(s+1));
        mt19937_64 rng(seed);
        Counts total;
        for(int block=0;block<6;block++){
            Counts partial;
            for(int r=lo[block];r<=hi[block];r++){
                int possible[10],length=0;
                for(int j=0;j<10;j++)if(!mode||j!=y[r-1]%10)possible[length++]=j;
                Batch t;
                for(int j=0;j<4;j++){
                    int pos=uniform_int_distribution<int>(j,length-1)(rng);
                    swap(possible[j],possible[pos]);
                    t[j]=possible[j];
                }
                sort(t.begin(),t.end());
                for(auto& x:t)x+=10*uniform_int_distribution<int>(0,99999)(rng);
                total.record(t,y[r]);partial.record(t,y[r]);
            }
            log<<mode<<','<<s<<','<<lo[block]<<','<<hi[block];partial.write(log);log<<'\n';
        }
        log<<mode<<','<<s<<",2,345";total.write(log);log<<'\n';
    }
    log.close();assert(log);cout<<"16384 seeds x 2 controls x 344 rounds\n";
}
