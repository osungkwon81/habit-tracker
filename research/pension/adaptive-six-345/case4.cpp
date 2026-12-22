#include "priority.hpp"
struct Model{
    static constexpr bool useA=true;
    static constexpr int periods[]={6,10,16,24,32,52,78,104,156,282};
    Batch row{};
    History prev{};
    double feature[10][10][8]{};
    double joint[10][10][10]{};
    int n,mask=0,target=-1,a=-1;
    array<double,10> w{};
    double sum=0;
    void prepare(const History& h,int r,const Batch& t){
        row=prioritized(r,t);n=min(r-1,282);
        for(int x:t)mask|=1<<(x%10);
        for(int i=0;i<n;i++)prev[i]=h[r-1-i];
        for(int j=0;j<10;j++){
            int len=min(periods[j],n);
            for(int x=0;x<10;x++)feature[j][x][2]=len;
            for(int i=0;i<len;i++){
                int v=prev[i],u=v%10,b=v/10%10;
                double wt=1.-(double)i/len;
                auto& f=feature[j][u];
                f[0]++;f[1]+=wt;
                f[2]=min(f[2],double(i));
                f[3]+=i+1<len&&prev[i+1]%10==prev[0]%10;
                f[4]+=i+1<len&&prev[i+1]/10%10==prev[0]/10%10;
                if(i+1<len)feature[j][wrap(u+prev[0]%10-prev[i+1]%10)][5]+=wt;
                feature[j][b][6]+=wt;
                feature[j][u][7]+=i%2?1:-1;
                joint[j][u][b]+=wt;
            }
            for(int k=0;k<8;k++){
                double norm=0,mu=0;
                for(int x=0;x<10;x++)mu+=feature[j][x][k]*.1;
                for(int x=0;x<10;x++)norm=max(norm,abs(feature[j][x][k]-mu));
                for(int x=0;x<10;x++)feature[j][x][k]=(feature[j][x][k]-mu)/max(norm,1.e-6);
            }
        }
    }
    static Spec spec(mt19937_64& g,int id){
        Spec c{};
        for(int k=0;k<3;k++){c[k]=g()%10;c[k+3]=g()%8;c[k+6]=int(g()%11)-5;}
        c[9]=g()%3;c[10]=g()%20;c[11]=g()%10;c[12]=int(g()%13)-6;c[13]=g()%4;c[14]=g()%10;c[15]=g()%2;
        if(id==1)c[10]=1000;
        return c;
    }
    void begin(const Spec& c){
        double s[10]={};
        for(int x=0;x<10;x++)for(int j=0;j<3;j++)s[x]+=c[6+j]*feature[c[j]][x][c[j+3]];
        int i=c[9]==0?(s[row[2]%10]<s[row[3]%10]?2:3):c[9]+1;
        target=-1;a=-1;
        for(int x=0;x<10;x++){
            if(mask&(1<<x))continue;
            if(c[15]&&x==prev[0]%10)continue;
            if(a<0||s[x]>s[a])a=x;
        }
        if(s[a]<=s[row[i]%10]+c[10]*.6)return;
        target=i;sum=0;
        for(int b=0;b<10;b++){
            double z=joint[c[11]][a][b];
            if(c[13]==1)z+=.5*joint[c[11]][row[i]%10][b];
            if(c[13]==2)z+=.75*joint[c[11]][prev[0]%10][b];
            sum+=w[b]=pow(1.+z,c[12]*.55);
        }
    }
    Batch issue(const Spec& c,uint64_t key)const{
        if(target<0)return row;
        auto out=row;
        int b=weighted(w,sum,key+301);
        int old=row[target],j=choice(key+559,min(n,periods[c[11]]));
        int head=choice(key+811,10000);
        if(choice(key+109,10)<c[14])head=c[13]%2?old/100:prev[j]/100;
        int v=head*100+b*10+a;
        for(int k=0;k<n;k++)if(prev[k]==v){v=wrap(v+100000,1000000);break;}
        out[target]=v;
        if(out[2]%10>out[3]%10)swap(out[2],out[3]);
        return out;
    }
};
#include "search.hpp"
