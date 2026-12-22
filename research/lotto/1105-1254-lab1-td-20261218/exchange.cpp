#include "mix.hpp"
struct CardSearch{
    const Preview& env;
    Bag& bag;
    struct Pick{int val=INT32_MIN;U mask=0;};
    int mode;int width;
    Game sweep(Game start,int rounds,int lambda,Score base,Produce& p){
        int updates=0;
        Game best=start; 
        array<int,10> order{};iota(order.begin(),order.end(),0);bag.rng.shuffle(order);
        for(int z=0;z<rounds;z++){
            int idx=order[z%10];auto& g=best.g;
            Cost cost(env,g,idx,-1);
            U old=g[idx];
            int used=0,value=0;
            for(U q=old;q;q&=q-1){
                int h=low(q);used+=cost.use[h];value+=cost.use[h]+bag.plan.freq[h];
            }
            Pick slots[10][3]{};
            int checked=0;
            auto scan=[&](auto&& scan,U x,U free,int deg,int price,int need)->void{
                if(!need){
                    if(price>value+1||x==old)return;
                    checked++;assert(deg<10);
                    int rank=cost.est.bonus(x);
                    if(mode)rank+=bag.rng.roll(mode);
                    rank-=3300*price;
                    auto& bucket=slots[deg];
                    int j=width-1;
                    if(bucket[j].val>=rank)return;
                    while(j&&rank>bucket[j-1].val){bucket[j]=bucket[j-1];j--;}
                    bucket[j]={rank,x};return;
                }
                while(bits(free)>=need){
                    int k=low(free);free&=free-1;
                    scan(scan,x|(1ULL<<k),free&~cost.ban[k],deg+cost.use[k],price+cost.use[k]+bag.plan.freq[k],need-1);
                }
            };
            scan(scan,0,FULL,0,0,6);
            if(!checked)continue;
            Avoid y;y.attach(bag.d.fixed);
            for(int j=0;j<10;j++)if(j!=idx)y.add(g[j]);
            int joint=best.v.j-y.gain(old);
            auto fn=[&](Score v){
                int a=v.a-base.a,j=v.j-base.j;
                return 10*a+lambda*j+50*min(0,min(a,j));
            };
            int high=fn(best.v);Game next=best;
            for(int d=0;d<10;d++)for(int j=0;j<width;j++){
                U x=slots[d][j].mask;if(!x)continue;
                Ten h=g;h[idx]=x;
                Game prospect{h,{linearArea(h),joint+y.gain(x)}};
                if(fn(prospect.v)>high){next=prospect;high=fn(prospect.v);}
                if(prospect.v.j>=p.r[1].v.j&&prospect.v.a>=p.r[1].v.a){
                    bag.put(x);p.opt.add(prospect);
                }
            }
            if(next.g!=best.g){best=next;bag.put(best.g[idx]);updates++;}
            if(z==9&&!updates)break;
        }
        return best;
    }
};
int main(int argc,char**argv){
    Start file(argv);
    return makeBank(argc,argv,[&](int id,Builder& b,Choices& opt){
        Produce p(b,opt);Shift q(p,file.src);file.get(p);
        auto& r=file.ref;
        CardSearch search{p.pred,p.b,0,2};
        for(int j=0;j<4;j++){
            auto g=j<2?r[2+j]:q.seed(j==2?0:6);
            search.mode=j==3?130:0;
            search.width=j<2?2:1;
            int a[]={30,60,23,85};
            Score low=j==0?r[2].v:j==1?r[3].v:j==2?r[1].v:q.refs[4].v;
            search.sweep(g,14,a[j],low,p);
        }
        fillMix(p.b,910,0);
        compareNow(p,r,true,2);
    });
}
