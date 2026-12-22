#include "common.hpp"
// Joint scoring of admissible final two-digit combinations. At most one new suffix.
struct Model{
    static string parent(){return trained?"T3":"H3";}
    static constexpr int win[]={8,16,24,40,63,90,126,180,252,345};
    static constexpr int NF=15,N=NF*10;
    alignas(16) int8_t val[N][100]{};
    int other[2],old[2],idx[2],low,original[2];
    Batch options[2][100]{},base;
    void prepare(const History& h,const DataRow& row){
        int r=row.r;
        base=row.prior;low=base[1]%10+1;
        for(int k=0;k<2;k++){
            other[k]=base[3-k]%10;
            old[k]=base[2+k]%100;
            idx[k]=row.rank(base[2+k]);
            original[k]=idx[k]<4?row.p[idx[k]]%100:-1;
            for(int y=0;y<100;y++){
                if(y%10<low||y%10==other[k])continue;
                auto out=base;int newRank=row.rank(y);
                int donor=newRank<4&&y%10!=old[k]%10?row.p[newRank]:base[2+k];
                out[2+k]=donor/100*100+y;
                if(out[2]%10>out[3]%10)swap(out[2],out[3]);
                if(!row.legal(h,out))out=row.repair(h,out,3);
                assert(row.legal(h,out)&&out[0]==base[0]&&out[1]==base[1]);
                options[k][y]=out;
            }
        }
        int last=h[r-1]%100;
        for(int wi=0;wi<10;wi++){
            int n=min(win[wi],r-1);
            double hist[NF][100]{},units[10]{},tens[10]{},age[10]{},rel[10]{},sum[10]{},cur[10]{};
            fill_n(hist[2],100,n);fill_n(age,10,n);
            for(int j=0;j<n;j++){
                int y=h[r-j-1]%100,u=y%10,t=y/10;
                double decay=exp(-3.*j/n);
                units[u]++;tens[t]++;rel[wrap(t-u)]++;sum[(t+u)%10]++;
                age[u]=min(age[u],double(j));cur[u]+=(j<n/3?2:-1);
                hist[0][y]++;hist[1][y]+=decay;hist[2][y]=min(hist[2][y],double(j));
                if(j+1<n){
                    int p=h[r-2-j]%100;
                    int a=wrap(last%10-p%10),b=wrap(last/10-p/10);
                    hist[3][wrap(t+b)*10+wrap(u+a)]+=decay;
                    hist[4][y]+=1./(1+distance10(last%10,p%10)+distance10(last/10,p/10));
                    hist[5][wrap(y+last-p,100)]++;
                    hist[6][y]+=p/10==last/10||p%10==last%10;
                    hist[7][wrap(t+a)*10+wrap(u+b)]++;
                }
            }
            for(int y=0;y<100;y++){
                int u=y%10,t=y/10;
                hist[8][y]=units[u];hist[9][y]=tens[t];
                hist[10][y]=age[u];hist[11][y]=rel[wrap(t-u)];hist[12][y]=sum[(t+u)%10];
                hist[13][y]=cur[u];hist[14][y]=hist[0][y]-units[u]*tens[t]/n;
            }
            for(int j=0;j<NF;j++){
                double avg=accumulate(hist[j],hist[j]+100,0.)/100,den=0;
                for(double v:hist[j])den=max(den,abs(v-avg));
                if(den>1e-10)for(int y=0;y<100;y++)val[wi*NF+j][y]=int(round((hist[j][y]-avg)*100/den));
            }
        }
    }
    static Params sample(mt19937_64& g,int n){
        Params p{};
        for(int j=0;j<5;j++){p[j]=g()%N;p[5+j]=int(g()%15)-7;}
        p[10]=g()%24;p[11]=int(g()%21)-7;p[12]=g()%6;p[13]=g()%18;
        p[14]=g()%5;p[15]=int(g()%11)-5;p[16]=g()%8;
        if(!n)p.fill(0);
        return p;
    }
    Batch pick(const Params& p)const{
        int score[100]{};
        for(int j=0;j<5;j++){
            const auto &row=val[p[j]];
            for(int y=0;y<100;y++)score[y]+=p[5+j]*row[y];
        }
        int best=0,slot=-1,chosen=-1;
        for(int k=0;k<2;k++){
            if((p[12]<2&&p[12]!=k)||(p[12]==2&&idx[k]<2)||(p[12]==3&&idx[k]<4))continue;
            int q=old[k],cost=40*(p[10]+(idx[k]<2?p[13]:0)+p[16]*(q==original[k]));
            for(int u=low;u<=9;u++){
                if(u==other[k]||(p[14]==1&&u==q%10)||(p[14]==2&&u!=q%10))continue;
                for(int t=0;t<10;t++){
                    int y=t*10+u;
                    if(y==q)continue;
                    int value=score[y]-score[q]-cost-40*(p[11]*int(u!=q%10)+p[15]*int(t!=q/10));
                    if(value>best){best=value;slot=k;chosen=y;}
                }
            }
        }
        return slot<0?base:options[slot][chosen];
    }
};
#include "search.hpp"
