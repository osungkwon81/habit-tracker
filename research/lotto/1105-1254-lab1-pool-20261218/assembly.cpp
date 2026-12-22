#include "bank.hpp"
inline U kth(U x,int k){while(k-->0)x&=x-1;return x&-x;}
struct Chain{
    Bag& b;Rng& rng;
    U forbidden[45],layer[128]{};
    int price[45]{},u[45]{};
    int mult,maxq=0;
    Ten g{};
    Chain(Bag& bank,int wt):b(bank),rng(b.rng),mult(wt){
        for(int i=0;i<45;i++){
            forbidden[i]=b.forbid[i]|(1ULL<<i);
            price[i]=b.plan.freq[i]*2;
            layer[price[i]]|=1ULL<<i;
        }
    }
    void append(int index,U ticket){
        for(U x=ticket;x;x&=x-1){
            int i=low(x);forbidden[i]|=ticket;
            layer[price[i]]^=1ULL<<i;
            price[i]+=mult;
            ++u[i];assert(price[i]<128);
            layer[price[i]]|=1ULL<<i;
        }
        g[index]=ticket;
    }
    U next(int margin){
        U avail=FULL,t=0;
        for(int n=0;n<6;n++){
            if(!avail)return 0;
            int k=0;while(!(layer[k]&avail))k++;
            U best=layer[k]&avail;
            if(margin==6)best=avail;
            else if(margin&&rng.roll(5)<margin){
                for(int l=k+1;l<=min(127,k+2);l++)best|=layer[l]&avail;
            }
            U x=kth(best,rng.roll(bits(best)));t|=x;
            avail&=~forbidden[low(x)];
        }
        return t;
    }
};
struct Top{
    Ten g{};int val=INT32_MIN;
    void update(Ten t,int x){if(x>val){g=t;val=x;}}
};
int main(int argc,char**argv){
    return runbank(argc,argv,[](Bag& b,int id){
        int mul[6]={2,2,3,4,5,8};
        Top by[6][2],elite[12];
        int total=0;
        for(int t=0;b.cards.size()+10<=L;t++){
            if(t>5000)throw runtime_error("chained bank attempt limit");
            int cat=t%6,m=mul[cat],left=id==5?0:2+(t/6)%6;
            Chain c(b,m);
            if(left){
                auto a=b.d.ref[(t%2)?3:2].g;
                b.rng.shuffle(a);for(int i=0;i<left;i++)c.append(i,a[i]);
            }
            bool ok=true;
            for(int i=left;i<10;i++){
                U x=0;
                for(int tr=0;tr<35;tr++){
                    x=c.next(tr<3?(t/36)%4:tr<6?4:6);
                    if(x&&!seen.present(x))break;
                    x=0;
                }
                if(!x){ok=false;break;}
                c.append(i,x);
            }
            if(!ok)continue;
            for(int i=left;i<10;i++){assert(!seen.present(c.g[i])&&b.legal(c.g[i]));b.put(c.g[i]);}
            int a=linearArea(c.g),edges0=0,loss=0;
            for(int i=0;i<45;i++){int k=c.u[i];loss+=b.plan.freq[i]*k;edges0+=k*(k-1)/2;}
            int quality=a-3300*loss;
            by[cat][0].update(c.g,quality);
            by[cat][1].update(c.g,4*quality+a);
            elite[(t/6)%4].update(c.g,quality);
            elite[4+(t/6)%4].update(c.g,10*quality+a);
            elite[8+(t/6)%4].update(c.g,2*quality+a);
            ++total;
        }
        b.fill(0);
        for(auto& grp:by)for(auto& r:grp){assert(r.val!=INT32_MIN);b.offer(r.g);}
        for(auto& r:elite){assert(r.val!=INT32_MIN);b.offer(r.g);}
    });
}
