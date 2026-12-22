#include "base.hpp"
struct Model{
    static constexpr bool useA=true;
    static constexpr int modes=6,factors=18;
    static constexpr int windows[]={8,16,24,32,52,63,90,126,180,282};
    Batch row[6];
    double feat[10][modes][factors]{},value[6];
    double temp;
    int first=0;
    void prepare(const History& h,int r,const Batch& t){
        int n=0;
        for(int x=0;x<4;x++)for(int y=x+1;y<4;y++){
            int b=2;auto& v=row[n];
            v[0]=t[x];v[1]=t[y];
            for(int i=0;i<4;i++)if(i!=x&&i!=y)v[b++]=t[i];
            int dist1=0,dist2=0,shared=0,change=0;
            for(int k=0;k<6;k++){
                dist1+=digit(v[0],k)!=digit(v[1],k);dist2+=digit(v[2],k)!=digit(v[3],k);
                shared+=(digit(v[0],k)==digit(h[r-1],k))+(digit(v[1],k)==digit(h[r-1],k));
                change+=distance10(digit(v[0],k),digit(v[1],k));
            }
            for(int w=0;w<10;w++){
                auto& f=feat[w][n];
                int len=min(r-1,windows[w]),s[2]={0,0},g[2]={len,len};
                for(int a=0;a<len;a++){
                    int u=h[r-1-a];
                    for(int k=0;k<2;k++){
                        int z=suffix(u,v[k]);
                        if(z>=1){s[k]++;g[k]=min(g[k],a);}
                        f[0]+=z>=1;f[1]+=z>=2;
                        f[2]+=(z>=1)*(len-a);
                        f[3]+=(digit(u,1)==digit(v[k],1));
                        f[4]+=(digit(u,2)==digit(v[k],2));
                        f[5]+=distance10(u%10,v[k]%10);
                        if(a+1<len&&h[r-2-a]%10==h[r-1]%10)f[6]+=z>=1;
                    }
                }
                f[2]/=len;
                f[7]=abs(s[0]-s[1]);f[8]=g[0]+g[1];f[9]=abs(g[0]-g[1]);
                f[10]=dist1;f[11]=min(dist1,dist2);
                f[12]=shared;f[13]=change;
                f[14]=distance10(v[0]%10,v[1]%10);
                f[15]=x+y;f[16]=y-x;
                f[17]=(v[0]%10==digit(h[r-1],1))+(v[1]%10==digit(h[r-1],1));
            }
            ++n;
        }
        for(int w=0;w<10;w++)for(int k=0;k<factors;k++){
            double avg=0,peak=0;
            for(int p=0;p<6;p++)avg+=feat[w][p][k]/6.;
            for(int p=0;p<6;p++)peak=max(peak,abs(feat[w][p][k]-avg));
            for(int p=0;p<6;p++)feat[w][p][k]=peak<1e-10?0:(feat[w][p][k]-avg)/peak;
        }
    }
    static Spec spec(mt19937_64& g,int id){
        Spec c{};
        for(int i=0;i<5;i++){c[i]=g()%10;c[i+5]=g()%factors;c[i+10]=int(g()%17)-8;}
        c[15]=int(g()%8)-3;
        if(id<=6){c.fill(0);c[15]=-id-10;}
        return c;
    }
    void begin(const Spec& c){
        temp=max(0,c[15])*.65;
        first=0;
        for(int p=0;p<6;p++){
            double score=0;
            for(int k=0;k<5;k++)score+=c[k+10]*feat[c[k]][p][c[k+5]];
            value[p]=score;
            if(value[p]>value[first])first=p;
        }
        if(c[15]<-10)first=-11-c[15];
    }
    Batch issue(const Spec& c,uint64_t key)const{
        if(temp==0)return row[first];
        double peak=-1e12;int pick=0;
        for(int p=0;p<6;p++){
            double score=value[p]+temp*(uniform01(key+109*p)-.5);
            if(score>peak){peak=score;pick=p;}
        }
        return row[pick];
    }
};
#include "search.hpp"
