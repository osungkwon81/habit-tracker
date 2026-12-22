#include "base.hpp"
// Look for historical windows similar to the latest readings. Each match votes for a complete successor.
struct Model {
    static constexpr bool useA=false;
    int y[281]{},n=0;
    struct Member{double distance;int result;};
    Member best[10][4];
    array<double,10> weights{};
    double total;
    int slots[10]{};
    void prepare(const History& h,int r,const Batch&){
        n=min(281,r-1);for(int i=0;i<n;i++)y[i]=h[r-1-i];
    }
    static Spec spec(mt19937_64& gen,int id){
        Spec a{};int lim[]={8,258,6,4,8,5,9,6,9,3,4,7,4,5,2,3};
        for(int i=0;i<16;i++)a[i]=gen()%lim[i];
        a[0]++;a[1]+=24;return a;
    }
    void begin(const Spec& c){
        int count=min(n-c[0]-(c[3]==3),c[1]);
        int used[]={1,2,3,4,5,6};
        int d=used[c[2]];
        array<double,10> sums{};double smallest=1e20;
        for(int q=0;q<10;q++)slots[q]=0;
        for(int i=0;i<count;i++){
            double cost=0,scale=0;
            for(int j=0;j<c[0];j++){
                int now=y[j],then=y[i+1+j];
                int before=c[3]==3?y[j+1]:0;
                int older=c[3]==3?y[i+2+j]:0;
                int importance=1+c[5]*(c[0]-j);
                for(int z=0;z<d;z++){
                    int a=digit(now,z),b=digit(then,z);
                    int delta=c[3]==0?(a!=b):c[3]==1?abs(a-b):c[3]==2?distance10(a,b):
                      distance10(wrap(a-digit(before,z)),wrap(b-digit(older,z)));
                    int factor=importance*(z==0?1+c[4]:z==1?1+c[4]/2:1);
                    cost+=factor*delta;scale+=factor;
                }
            }
            double dist=cost/scale+(double)c[6]*i/(count*8.)+i*1.e-10;
            int x=0;
            for(int p=0;p<6;p++){
                int u=digit(y[i],p),v=digit(y[i+1],p),z=digit(y[0],p);
                int mode=p==0?c[7]:p==1?c[8]%6:(c[8]+c[9])%6;
                int next=mode==0?u:mode==1?z+u-v:mode==2?z-u+v:mode==3?u+v-z:
                        mode==4?u+digit(y[min(1,n-1)],p)-digit(y[i+c[0]],p):u+(z+v)%10;
                x+=p10[p]*wrap(next);
            }
            int a=x%10;
            if(c[14]&&a==y[0]%10)continue;
            if(x==y[i])x=wrap(x+(c[13]+1)*100000,1000000);
            smallest=min(smallest,dist);
            sums[a]+=exp(-dist*(1+c[11]));
            int j=slots[a];
            while(j&&best[a][j-1].distance>dist){if(j<4)best[a][j]=best[a][j-1];j--;}
            if(j<4){best[a][j]={dist,x};slots[a]=min(slots[a]+1,4);}
        }
        total=0;
        for(int a=0;a<10;a++){
            double v=.01;
            if(slots[a]){
                double affinity=exp(-(best[a][0].distance-smallest)*(1+c[12]*3));
                v+=c[15]==0?affinity:c[15]==1?sums[a]:sqrt(sums[a]*affinity);
            }
            if(c[14]&&a==y[0]%10)v=0;
            total+=weights[a]=v;
        }
    }
    Batch issue(const Spec& c,uint64_t key)const{
        Batch out{};auto w=weights;double sum=total;
        for(int i=0;i<4;i++){
            int a=weighted(w,sum,key+i*10007);sum-=w[a];w[a]=0;
            int count=min(slots[a],1+c[10]);
            int j=count?choice(key+10007*i+211,count):0;
            out[i]=count?best[a][j].result:choice(key+i*10007+431,100000)*10+a;
        }
        sort(out.begin(),out.end(),[](int x,int y){return x%10<y%10;});
        return out;
    }
};
#include "search.hpp"
