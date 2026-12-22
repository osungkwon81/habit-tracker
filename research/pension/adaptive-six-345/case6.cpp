#include "priority.hpp"
inline array<Batch,346> previouslyIssued;
struct Model {
    static constexpr bool useA=true;
    struct Error {
        unsigned char offset,slot,unit,tens,third,other;
        int lag;
    };
    Batch row;
    vector<Error> events;
    bool banned[2][10]{};
    int chosen[2],proposed[2],noise;
    void prepare(const History& h,int r,const Batch& t){
        row=prioritized(r,t);
        for(int j=r-1;j>=2;j--){
            for(int k=0;k<4;k++){
                int v=previouslyIssued[j][k];
                if(v%10!=h[j]%10)continue;
                Error e{};
                e.offset=wrap(digit(h[j],1)-digit(v,1));e.slot=k;e.unit=v%10;e.tens=digit(v,1);
                e.third=digit(v,2);e.other=digit(v,3);e.lag=r-j;events.push_back(e);
            }
        }
        for(int k=0;k<2;k++)for(int j=1;j<r;j++){
            int v=h[j],x=row[2+k];
            if(v%10==x%10&&v/100==x/100)banned[k][digit(v,1)]=true;
        }
        previouslyIssued[r]=row;
    }
    static Spec spec(mt19937_64 &g,int id){
        Spec c{};int bounds[]={295,5,5,7,7,7,7,7,6,13,10,6,5,8,5,5};
        for(int j=0;j<16;j++)c[j]=g()%bounds[j];
        c[0]+=36;
        if(id==1)c[9]=100000;
        return c;
    }
    void begin(const Spec& c){
        noise=c[15];
        double edge[2];
        for(int w=0;w<2;w++){
            int k=w+2,x=row[k],a=x%10,b=digit(x,1),d=digit(x,2),z=digit(x,3);
            double tally[10]={};int counts[10]={};
            for(auto& e:events){
                if(e.lag>c[0])break;
                if(c[1]==0&&e.slot!=k)continue;
                if(c[1]==1&&e.slot<2)continue;
                if(c[1]==2&&e.unit%2!=a%2)continue;
                if(c[1]==3&&e.tens/5!=b/5)continue;
                int near=(e.unit==a)*c[3]+(e.tens==b)*c[4]+(e.third==d)*c[5]+(e.other==z)*c[6]+(e.slot==k)*c[7];
                if(near<c[8])continue;
                double s=(1.+near)/(1.+double(e.lag)*c[2]/c[0]);
                if(c[14]==1)s*=s;
                if(c[14]==2)s/=1.+distance10(e.tens,b);
                if(c[14]==3)s/=1.+distance10(e.unit,a);
                if(c[14]==4)s/=1.+distance10(e.third,d);
                counts[e.offset]++;tally[e.offset]+=s;
            }
            int pos=0;
            tally[0]=tally[0]*(1+.2*c[10])+c[9]*.4;
            for(int i=1;i<10;i++){
                if(counts[i]<2+c[11]||banned[w][(b+i)%10])continue;
                if(tally[i]>tally[pos])pos=i;
            }
            chosen[w]=x;
            proposed[w]=x+10*((b+pos)%10-b);
            edge[w]=tally[pos]-tally[0];
        }
        for(int w=0;w<2;w++)if((c[12]<2&&w!=c[12])||
            (c[12]==2&&w!=(edge[0]>=edge[1]?0:1))||
            (c[12]==3&&edge[1-w]>0)||edge[w]<.25*c[13])proposed[w]=chosen[w];
    }
    Batch issue(const Spec&,uint64_t key)const{
        auto out=row;
        for(int j=0;j<2;j++)if(noise<=2||choice(key+17*j,10)>noise-3)out[2+j]=proposed[j];
        return out;
    }
};
#include "search.hpp"
