Batch seedRaw(const History& h,int r,int k,const Features& f){
    Batch out=bareStart(h,r,k);
    array<pair<int,int>,10> ranking;
    int wins[10]{};
    for(int u=0;u<10;u++){
        int best=-100000;
        for(int t=0;t<10;t++){
            int y=t*10+u;
            int score=f.bank[(k%8)+8*((k+stage)%12)][y]*(k%3==0?-2:2)+f.bank[(k*13+stage*17)%96][y];
            int value=score*16+choice(trialSeed+2000*r+17*k+y,16);
            if(value>best){best=value;wins[u]=y;}
        }
        ranking[u]={-best,u};
    }
    sort(ranking.begin(),ranking.end());
    array<int,4> digits{};
    for(int j=0;j<4;j++)digits[j]=ranking[j].second;
    sort(digits.begin(),digits.end());
    for(int j=0;j<4;j++)out[j]=out[j]/100*100+wins[digits[j]];
    return out;
}
