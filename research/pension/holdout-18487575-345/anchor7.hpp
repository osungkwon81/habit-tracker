#include "common5.hpp"
Batch anchored(const History& h,const DataRow& d,int k,const Features& f){
    int freq[10]{},bonus[10]{},choiceT[10]{};
    for(int x=0;x<10;x++){
        int best=-100000;
        for(int t=0;t<=9;t++){
            int z=t*10+x;
            int rating=(k%2?1:-1)*f.bank[8*(k%12)+(k%8)][z]+f.bank[8*5+3][z];
            if(rating>best){best=rating;choiceT[x]=t;}
        }
        bonus[x]=best;
    }
    int n=min(52,d.r-1);
    for(int t=1;t<=n;t++)freq[h[d.r-t]%10]++;
    int top=-10000000;
    Batch b{};
    for(int a=0;a<7;a++)for(int c=a+1;c<8;c++)for(int e=c+1;e<9;e++)for(int g=e+1;g<10;g++){
        Batch digits={a,c,e,g};
        int score=0;
        for(int j=0;j<4;j++){
            int u=digits[j],rank=d.rank(u);
            score+=(rank<4)*320+(rank<2&&j<2)*(200+(k%4)*150);
            score+=bonus[u]/(k<8?3:1)+((k%3)-1)*10*freq[u];
            if(j<2&&rank==(k%2))score+=80;
        }
        if(score>top){top=score;b=digits;}
    }
    for(int j=0;j<4;j++){
        int q=d.rank(b[j]);
        b[j]=q<4?d.p[q]:(d.p[j]/100*100+choiceT[b[j]]*10+b[j]);
    }
    return d.repair(h,b,k%8);
}
