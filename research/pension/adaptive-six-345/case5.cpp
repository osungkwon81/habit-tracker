#include "priority.hpp"
struct Model {
    static constexpr bool useA=true;
    static constexpr int windows[]={8,16,24,32,52,63,90,126,180,282};
    static constexpr int cols=12;
    double f[2][10][cols][10]{};
    Batch row;
    int taken[2][10]{};
    int pick[2],alternate[2],change[2][10];
    int noise;
    void prepare(const History& past,int r,const Batch& base){
        row=prioritized(r,base);
        for(int k=0;k<2;k++){
            int x=row[k+2],a=x%10,g=digit(x,2);
            for(int b=0;b<10;b++){
                change[k][b]=x+(b-digit(x,1))*10;
                for(int j=1;j<r;j++)taken[k][b]|=change[k][b]==past[j];
            }
            for(int j=0;j<10;j++){
                int n=min(windows[j],r-1);
                auto& col=f[k][j];
                for(int b=0;b<10;b++)col[6][b]=n;
                int last=digit(past[r-1],1);
                for(int i=0;i<n;i++){
                    int y=past[r-i-1],z=y%10,t=digit(y,1),h=digit(y,2);
                    double decay=exp(-i*3./n);
                    col[0][t]++;
                    col[1][t]+=decay;
                    col[2][t]+=z==a;
                    col[3][t]+=h==g;
                    col[4][wrap(t-z+a)]+=decay;
                    col[5][wrap(t+h-g)]+=decay;
                    col[6][t]=min(double(i),col[6][t]);
                    col[7][t]+=(1.+decay)/(1+distance10(a,z)+distance10(g,h));
                    if(i+1<n){
                        int older=past[r-2-i],prev=digit(older,1);
                        col[8][t]+=prev==last;
                        col[9][wrap(t+last-prev)]+=1./(1+distance10(z,a));
                        col[10][t]+=(older%10==past[r-1]%10);
                        col[11][wrap(t+digit(x,3)-digit(y,3))]+=1./(1+distance10(g,h));
                    }
                }
                for(auto& v:col){
                    double m=0,s=0;
                    for(double w:v)m+=w*.1;
                    for(double w:v)s=max(s,abs(w-m));
                    for(double& w:v)w=(w-m)/max(s,1e-8);
                }
            }
        }
    }
    static Spec spec(mt19937_64& rng,int id){
        Spec c{};
        for(int j=0;j<4;j++){c[j]=rng()%10;c[4+j]=rng()%cols;c[8+j]=int(rng()%15)-7;}
        c[12]=rng()%5;c[13]=rng()%28;c[14]=rng()%7;c[15]=int(rng()%7)-3;
        if(id==1)c[13]=200;
        return c;
    }
    void begin(const Spec &c){
        double support[2];
        for(int k=0;k<2;k++){
            double scores[10]{};
            int old=digit(row[k+2],1);
            for(int j=0;j<4;j++)for(int b=0;b<10;b++)scores[b]+=c[8+j]*f[k][c[j]][c[4+j]][b];
            int first=old,next=old;
            for(int b=0;b<10;b++){
                if(taken[k][b]||b==old)continue;
                if(scores[b]>scores[first]){next=first;first=b;}
                else if(scores[b]>scores[next])next=b;
            }
            support[k]=scores[first]-scores[old]-.65*c[13]-(k==1?.3*c[14]:0.);
            pick[k]=support[k]>0?first:old;
            alternate[k]=scores[next]>scores[old]+.65*c[13]?next:pick[k];
        }
        for(int k=0;k<2;k++){
            if((c[12]<2&&k!=c[12])||(c[12]==2&&k!=(support[0]>=support[1]?0:1))||
               (c[12]==3&&k!=(support[0]<support[1]?0:1))){
                pick[k]=alternate[k]=digit(row[k+2],1);
            }
        }
        noise=c[15];
    }
    Batch issue(const Spec&,uint64_t key)const{
        auto out=row;
        for(int k=0;k<2;k++)out[k+2]=change[k][noise>0&&choice(key+17*k,10)<noise?alternate[k]:pick[k]];
        return out;
    }
};
#include "search.hpp"
