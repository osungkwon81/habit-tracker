#include "common.hpp"
struct Model{
    static string parent(){return trained?"T1":"H1";}
    static constexpr int win[]={9,16,26,32,52,63,90,126,180,282};
    static constexpr int fN=20;
    static constexpr int width=200;
    int8_t scores[2][width][10]{};
    int prior[2]{},rank[2]{};
    Batch options[10][10];
    void prepare(const History& h,const DataRow& row){
        int r=row.r;auto b=row.prior;assert(row.legal(h,b));
        for(int k=0;k<2;k++){
            int x=b[k],z=x%10,w=digit(x,2),q=digit(x,3);
            prior[k]=digit(x,1);rank[k]=row.rank(x);
            for(int i=0;i<10;i++){
                int n=min(win[i],r-1);
                double feat[fN][10]{};
                fill_n(feat[6],10,n);
                int prev=h[r-1],t=digit(prev,1);
                for(int j=0;j<n;j++){
                    int v=h[r-j-1],a=digit(v,1),e=v%10,c=digit(v,2),u=digit(v,3);
                    double decay=exp(-3.*j/n);
                    feat[0][a]++;
                    feat[1][a]+=decay;
                    feat[2][a]+=e==z;
                    feat[3][a]+=c==w;
                    feat[4][wrap(a-e+z)]+=decay;
                    feat[5][wrap(a-c+w)]+=decay;
                    feat[6][a]=min(feat[6][a],double(j));
                    feat[7][a]+=(1+decay)/(1+distance10(e,z)+distance10(c,w));
                    feat[8][wrap(a+e-z)]++;
                    feat[9][wrap(a+c-w)]++;
                    feat[10][a]+=(c==w?2:1)*(j<n/3?2:-1);
                    feat[11][wrap(a+q-u)]+=1./(1+distance10(z,e));
                    feat[12][a]+=(c==w||u==q)*decay;
                    if(j+1<n){
                        int lag=h[r-j-2],lt=digit(lag,1);
                        feat[13][a]+=lt==t;
                        feat[14][wrap(a+t-lt)]+=1./(1+distance10(e,z));
                        feat[15][a]+=lag%10==prev%10;
                        feat[16][wrap(a+prev%10-lag%10)]+=decay;
                        feat[17][a]+=1./(1+dif(lag,prev));
                        feat[18][a]+=((e==z)+(c==w))*(lt==t?2:1);
                        feat[19][wrap(a+t-lt)]+=decay*(lag%10==prev%10?3:1);
                    }
                }
                for(int f=0;f<fN;f++){
                    double mean=accumulate(feat[f],feat[f]+10,0.)/10,den=0;
                    for(auto v:feat[f])den=max(den,abs(v-mean));
                    if(den>1e-10)for(int m=0;m<10;m++)scores[k][i*fN+f][m]=int(round((feat[f][m]-mean)*100/den));
                }
            }
        }
        for(int i=0;i<10;i++)for(int j=0;j<10;j++){
            Batch candidate=b;
            candidate[0]+=(i-prior[0])*10;candidate[1]+=(j-prior[1])*10;
            if(!row.legal(h,candidate)){
                candidate[1]=b[1];
                if(!row.legal(h,candidate)){
                    candidate[0]=b[0];candidate[1]+=(j-prior[1])*10;
                    if(!row.legal(h,candidate))candidate=b;
                }
            }
            assert(row.legal(h,candidate));options[i][j]=candidate;
        }
    }
    static Params sample(mt19937_64& g,int n){
        Params p{};
        for(int k=0;k<5;k++){p[k]=g()%width;p[k+5]=int(g()%17)-8;}
        p[10]=g()%33;p[11]=g()%9;p[12]=int(g()%15)-7;p[13]=g()%4;p[14]=g()%3;
        if(n==0)p.fill(0);
        return p;
    }
    Batch pick(const Params& p)const{
        int top[2],margin[2];
        for(int k=0;k<2;k++){
            int s[10]{};
            for(int j=0;j<5;j++){
                const int8_t *q=scores[k][p[j]];
                for(int m=0;m<10;m++)s[m]+=p[5+j]*q[m];
            }
            int old=prior[k],first=old,second=old;
            for(int m=0;m<10;m++){
                if(s[m]>s[first]){second=first;first=m;}
                else if(m!=first&&s[m]>s[second])second=m;
            }
            int bonus=50*(p[10]+p[12]*(p[14]==0?k:p[14]==1?(rank[k]<2):int(rank[k]==1)));
            margin[k]=s[first]-s[old]+(s[first]-s[second])*p[13]/2-max(0,bonus);
            top[k]=margin[k]>0?first:old;
        }
        switch(p[11]){
            case 0:top[1]=prior[1];break;
            case 1:top[0]=prior[0];break;
            case 2:{int k=margin[0]>=margin[1]?1:0;top[k]=prior[k];break;}
            case 3:case 4:case 5:case 6:
                for(int k=0;k<2;k++)if((p[11]==3&&rank[k]<2)||(p[11]==4&&rank[k]>=2)||(p[11]==5&&rank[k]==1)||(p[11]==6&&rank[k]==0))top[k]=prior[k];
        }
        return options[top[0]][top[1]];
    }
};
#include "search.hpp"
