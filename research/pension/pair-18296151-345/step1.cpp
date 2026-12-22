#include "common.hpp"
struct Model{
    static string parent(){return "";}
    int count=0;
    int feat[6][96]{};
    Batch menu[6][8][8];
    void prepare(const History& h,const DataRow& d){
        const auto& a=d.a;const auto& p=d.p;int r=d.r;
        for(int i=0;i<3;i++)for(int j=i+1;j<4;j++){
            int x=a[i],y=a[j],k=y%10;
            if(k>7)continue;
            int u=d.rank(x),v=d.rank(y);
            auto& q=feat[count];
            q[0]=int(u<2)+int(v<2);q[1]=j-1;q[2]=int(u==1||v==1);q[3]=int(u==0||v==0);
            q[4]=dif(x,y);q[5]=k-x%10;q[6]=distance10(k,x%10);q[7]=i;
            q[8]=k;q[9]=x%10;q[10]=dif(x,h[r-1])+dif(y,h[r-1]);
            q[11]=(x/100==y/100);q[12]=digit(x,1)==digit(y,1);q[13]=u+v;
            q[14]=(j-i);q[15]=max(u,v);
            const int win[]={8,16,24,32,52,63,126,282};
            for(int w=0;w<8;w++){
                int n=min(r-1,win[w]);int t=16+10*w;
                int sx=0,sy=0,gx=n,gy=n;
                for(int c=0;c<n;c++){
                    int z=h[r-1-c];
                    int l=z%10==x%10,m=z%10==y%10;
                    sx+=l;sy+=m;
                    if(l)gx=min(gx,c);
                    if(m)gy=min(gy,c);
                    q[t+1]+=(z%100==x%100)+(z%100==y%100);
                    q[t+2]+=(l+m)*(n-c);
                    q[t+3]+=(digit(z,1)==digit(x,1))+(digit(z,1)==digit(y,1));
                    q[t+4]+=distance10(x%10,z%10)+distance10(y%10,z%10);
                    q[t+5]+=c+1<n&&h[r-2-c]%10==h[r-1]%10&&(l+m);
                    q[t+9]+=distance10(digit(x,1),digit(z,1))+distance10(digit(y,1),digit(z,1));
                }
                q[t]=sx+sy;q[t+6]=abs(sx-sy);q[t+7]=gx+gy;q[t+8]=abs(gx-gy);
            }
            for(int mode=0;mode<8;mode++){
                Batch b{x,y,0,0};int pos=2;
                for(int u0=j+1;u0<4;u0++)b[pos++]=a[u0];
                vector<pair<int,int>> possible;
                for(int z=k+1;z<=9;z++){
                    if(d.rank(z)<4)continue;
                    int weight=0;
                    for(int m=1;m<=min(r-1,mode<4?16:63);m++)
                        weight+=(h[r-m]%10==z)*(mode%4==3?65-m:1);
                    if(mode%4==0)weight=z;
                    if(mode%4==1)weight=-z;
                    if(mode%4==2)weight=-weight;
                    possible.push_back({-weight,z});
                }
                sort(possible.begin(),possible.end());
                for(int t=0;pos<4;t++,pos++){
                    int digit0=possible.at(t).second;int donor=mode<4?p[pos]:a[pos];
                    b[pos]=donor/10*10+digit0;
                }
                if(b[2]%10>b[3]%10)swap(b[2],b[3]);
                for(int z=0;z<8;z++)menu[count][mode][z]=d.repair(h,b,z);
            }
            count++;
        }
        assert(count>=1);
        for(int k=0;k<96;k++){
            int low=feat[0][k],high=low;
            for(int i=1;i<count;i++){low=min(low,feat[i][k]);high=max(high,feat[i][k]);}
            for(int i=0;i<count;i++)feat[i][k]=(feat[i][k]-low)*100/max(1,high-low);
        }
    }
    static Params sample(mt19937_64& g,int n){
        Params p{};
        for(int j=0;j<7;j++){p[j]=g()%96;p[7+j]=int(g()%25)-12;}
        p[14]=g()%31;p[15]=int(g()%41)-12;p[16]=g()%2?0:int(g()%17)-8;
        p[17]=g()%8;p[18]=g()%8;
        if(n<64){p.fill(0);p[14]=1;p[15]=2;p[17]=n/8;p[18]=n%8;}
        return p;
    }
    Batch pick(const Params& p)const{
        int best=-1000000,w=0;
        for(int i=0;i<count;i++){
            auto q=feat[i];int s=p[14]*q[0]-p[15]*q[1]+p[16]*q[2];
            for(int k=0;k<7;k++)s+=q[p[k]]*p[7+k];
            if(s>best){best=s;w=i;}
        }
        return menu[w][p[17]][p[18]];
    }
};
#include "search.hpp"
