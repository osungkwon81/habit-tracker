#include "common.hpp"
// Predictions from the transitions following similar historical contexts.
struct Model{
    static string parent(){return trained?"T2":"H2";}
    static constexpr int rates[]={2,4,7,12,20,32};
    static constexpr int F=12*6*6;
    int8_t probs[2][F][10]{};
    Batch alt[10][10];
    int old[2],inP[2];
    void prepare(const History& h,const DataRow& row){
        int r=row.r;auto b=row.prior;
        for(int k=0;k<2;k++){
            int x=b[2+k],z=x%10,c=digit(x,2),d=digit(x,3);
            old[k]=digit(x,1);inP[k]=row.rank(x)<2;
            if(r<4)continue;
            int prev=h[r-1],pre2=h[r-2];
            array<vector<pair<int,int>>,12> tasks;
            for(int j=r-1;j>=3;j--){
                int y=h[j],a=h[j-1],e=h[j-2],age=r-j;
                int lastGap=distance10(z,y%10),prefix=distance10(c,digit(y,2))+distance10(d,digit(y,3));
                int du=distance10(prev%10,a%10),dt=distance10(digit(prev,1),digit(a,1));
                int du2=distance10(pre2%10,e%10),dt2=distance10(digit(pre2,1),digit(e,1));
                int trend=0,trend2=0;
                for(int m=0;m<4;m++){
                    trend+=distance10(wrap(digit(prev,m)-digit(pre2,m)),wrap(digit(a,m)-digit(e,m)));
                    trend2+=distance10(digit(prev,m),digit(a,m));
                }
                int v[]={3*lastGap+du+dt,2*lastGap+prefix+du+dt+du2+dt2,2*trend+trend2+lastGap,
                    4*dif(prev,a)+2*dif(pre2,e)+lastGap,2*lastGap+trend,du+dt+trend2+prefix,
                    4*distance10(wrap(z-prev%10),wrap(y%10-a%10))+dt+dt2,
                    2*distance10(wrap(c-digit(prev,2)),wrap(digit(y,2)-digit(a,2)))+lastGap+prefix,
                    2*(du+dt)+du2+dt2,du+dt+lastGap+prefix+age/12,3*lastGap+age/8,
                    2*dt+dt2+prefix+trend2};
                for(int t=0;t<12;t++)tasks[t].push_back({v[t],age});
            }
            for(int f=0;f<12;f++){
                auto &tasks0=tasks[f];sort(tasks0.begin(),tasks0.end());
                double bins[6][10]{};int n=0;
                for(int t=0;t<6;t++){
                    int size=min(rates[t],int(tasks0.size()));
                    while(n<size){
                        auto [distance,age]=tasks0[n++];
                        int y=h[r-age],a=h[r-age-1],v=digit(y,1);
                        double weight=1./(1.+.12*distance);
                        int values[]={v,wrap(v+digit(prev,1)-digit(a,1)),wrap(v+z-y%10),wrap(v+c-digit(y,2)),wrap(v-z+y%10),wrap(v+prev%10-a%10)};
                        for(int u=0;u<6;u++)bins[u][values[u]]+=weight;
                    }
                    for(int u=0;u<6;u++){
                        int index=(f*6+t)*6+u;
                        double avg=accumulate(bins[u],bins[u]+10,0.)/10.,scale=0.;
                        for(auto y:bins[u])scale=max(scale,abs(y-avg));
                        if(scale>1e-9)for(int v=0;v<10;v++)probs[k][index][v]=int(round((bins[u][v]-avg)*100/scale));
                    }
                }
            }
        }
        for(int x=0;x<10;x++)for(int y=0;y<10;y++){
            Batch trial=b;
            trial[2]+=10*(x-old[0]);trial[3]+=10*(y-old[1]);
            if(!row.legal(h,trial))trial=row.repair(h,trial,3);
            assert(trial[0]==b[0]&&trial[1]==b[1]&&row.legal(h,trial));
            alt[x][y]=trial;
        }
    }
    static Params sample(mt19937_64& g,int n){
        Params p{};
        for(int j=0;j<5;j++){p[j]=g()%F;p[5+j]=int(g()%13)-5;}
        p[10]=g()%25;p[11]=g()%16;p[12]=g()%6;p[13]=g()%4;p[14]=int(g()%15)-7;p[15]=g()%4;
        if(!n)p.fill(0);
        return p;
    }
    Batch pick(const Params& p)const{
        int digit0[2],margin[2];
        for(int k=0;k<2;k++){
            int scores[10]{};
            for(int j=0;j<5;j++)for(int z=0;z<10;z++)scores[z]+=p[5+j]*probs[k][p[j]][z];
            int best=old[k],second=old[k];
            for(int z=0;z<10;z++){
                if(scores[z]>scores[best]){second=best;best=z;}
                else if(z!=best&&scores[z]>scores[second])second=z;
            }
            int marginOld=scores[best]-scores[old[k]];
            int gain=marginOld+((scores[best]-scores[second])*p[13])/2;
            margin[k]=gain-40*max(0,p[10]+p[11]*inP[k]+p[14]*k);
            int agree=0;
            for(int j=0;j<5;j++)agree+=p[5+j]*(probs[k][p[j]][best]-probs[k][p[j]][old[k]])>0;
            digit0[k]=margin[k]>0&&agree>=p[15]?best:old[k];
        }
        if(p[12]<2)digit0[p[12]]=old[p[12]];
        if(p[12]==2){int k=margin[0]>margin[1]?1:0;digit0[k]=old[k];}
        return alt[digit0[0]][digit0[1]];
    }
};
#include "search.hpp"
