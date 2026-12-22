#include "bank.hpp"
struct Margins {
    int w[45]{},pair[45][45]{};
    static int extra(int overlap,int typ){
        U x=63,y=0;for(int i=0;i<overlap;i++)y|=1ULL<<i;
        for(int i=overlap;i<6;i++)y|=1ULL<<(6+i);
        U g=0;
        if(typ==1)g|=1ULL<<overlap;
        if(typ==2)g|=1;
        if(typ==3)g|=(1ULL<<overlap)|(1ULL<<(6+overlap));
        for(int i=20;bits(g)<6;i++)g|=1ULL<<i;
        Avoid p;p.add(x);p.add(y);
        return p.gain(g)-SINGLE+cost[bits(g&x)]+cost[bits(g&y)];
    }
    static inline int triple[6][4]{};
    void attach(U a,U b){
        int n=bits(a&b);if(!n)return;
        assert(n<6);
        int *t=triple[n],cx=t[1]-t[0],cy=t[2]-t[0],z=t[3]-2*t[1]+t[0];
        for(U p=a&b;p;p&=p-1)w[low(p)]+=cy;
        for(U p=a^b;p;p&=p-1)w[low(p)]+=cx;
        for(U p=a&~b;p;p&=p-1)for(U q=b&~a;q;q&=q-1){
            int i=low(p),j=low(q);pair[i][j]+=z;pair[j][i]+=z;
        }
    }
    int bonus(U x)const{
        int val=0;
        for(;x;x&=x-1){
            int i=low(x);val+=w[i];
            for(U q=x&(x-1);q;q&=q-1)val+=pair[i][low(q)];
        }
        return val;
    }
};
struct PathBuilder{
    Bag& b;Margins fixed;
    U conflict[45]{};
    Score base;
    vector<Game> all;
    int id;
    PathBuilder(Bag& x,int mode):b(x),base(x.d.ref[3].v),id(mode){
        for(int i=0;i<20;i++)for(int j=0;j<i;j++)fixed.attach(b.d.fixed[i],b.d.fixed[j]);
        all.push_back(b.d.ref[3]);all.push_back(b.d.ref[2]);
    }
    long long score(Score v,int mode)const{
        long long a=v.a-base.a,j=v.j-base.j;
        long long cross=mode==0?10000*min(a,j)+a+j:mode==1?a*10000+j:mode==2?j*10000+a:mode==3?j*5+a:mode==4?j+a:mode==5?j*12+a:mode==6?j*2+a:mode==7?3*a+j:mode==8?40*j+a:a+3*j;
        return cross;
    }
    int best(int mode,int guard){
        int at=0;
        for(int j=1;j<all.size();j++){
            auto p=all[j].v;
            if((guard==0&&!ok(p,base))||(guard==1&&p.j<base.j)||(guard==2&&p.a<base.a))continue;
            if(score(p,mode)>score(all[at].v,mode))at=j;
        }
        return at;
    }
    Game visit(Game now,int r,int mode,int guard,int step){
        Ten g=now.g;U old=g[r];int used[45]{};
        for(int i=0;i<45;i++)conflict[i]=b.forbid[i]|(1ULL<<i);
        Margins val=fixed;
        Avoid q;q.attach(b.d.fixed);
        for(int i=0;i<10;i++)if(i!=r){
            U x=g[i];q.add(x);
            for(U p=x;p;p&=p-1){used[low(p)]++;conflict[low(p)]|=x;}
            for(U y:b.d.fixed)val.attach(x,y);
            for(int j=0;j<i;j++)if(j!=r)val.attach(g[j],x);
        }
        int link[45];for(int i=0;i<45;i++)link[i]=used[i]+b.plan.freq[i];
        struct Card{int gain=INT32_MIN;U m=0;};
        Card top[10][4];
        int trials=0;
        auto propose=[&](U m){
            int deg=0,price=0;
            for(U p=m;p;p&=p-1){int i=low(p);deg+=used[i];price+=link[i];}
            assert(deg<=9);
            int est=val.bonus(m)-3300*price;
            int a=est+(b.rng.roll(180));
            auto& w=top[deg];
            if(a<=w[3].gain)return;
            for(int i=0;i<4;i++)if(w[i].m==m)return;
            int i=3;while(i&&a>w[i-1].gain){w[i]=w[i-1];i--;}
            w[i]={a,m};
            if(b.cards.size()<9500)b.put(m);
            trials++;
        };
        for(U a=old;a;a&=a-1){
            U keep=old^(a&-a),opts=FULL^old;
            for(U z=keep;z;z&=z-1)opts&=~conflict[low(z)];
            for(U z=opts;z;z&=z-1)propose(keep|(z&-z));
            for(U a2=a&(a-1);a2;a2&=a2-1){
                U c=keep^(a2&-a2),allow=FULL^old;
                for(U z=c;z;z&=z-1)allow&=~conflict[low(z)];
                for(U z=allow;z;z&=z-1){
                    U x=c|(z&-z);
                    for(U y=(z&(z-1))&~conflict[low(z)];y;y&=y-1)propose(x|(y&-y));
                }
            }
        }
        for(int it=0;it<(56);it++){
            U t=0,free=FULL;
            for(int k=0;k<6&&free;k++){
                int best=INT32_MAX,p=-1;
                for(int h=0;h<(it%5+2);h++){
                    U z=free;int j=b.rng.roll(bits(free));while(j-->0)z&=z-1;
                    int y=low(z),c=link[y]*8+used[y]*(it%4)+b.rng.roll(10);
                    if(c<best){best=c;p=y;}
                }
                t|=1ULL<<p;free&=~conflict[p];
            }
            if(bits(t)==6&&t!=old)propose(t);
        }
        int fixedPart=now.v.j-q.gain(old);
        Game ans=now;
        auto rate=[&](Score v){
            if(guard==0)return score(v,mode);
            long long j=v.j-base.j,a=v.a-base.a;
            return 8*j+a-20*max(0LL,-a)-9*max(0LL,-j);
        };
        int current=0;for(U z=old;z;z&=z-1)current+=used[low(z)];
        for(int i=max(0,current-3);i<=min(9,current+1);i++)for(int h=0;h<(2);h++){
            U t=top[i][h].m;if(!t)continue;
            Ten a=g;a[r]=t;Ten key=sortKey(a);
            auto p=b.memo.find(key);
            Score v=p!=b.memo.end()?p->second:Score{linearArea(a),fixedPart+q.gain(t)};
            if(p==b.memo.end())b.memo[key]=v;
            if(v.j<base.j-11000)continue;
            if(!seen.present(t)&&b.cards.size()>=L)continue;
            b.put(t);all.push_back({a,v});
            if(!guard&&!ok(v,base))continue;
            if(rate(v)>rate(ans.v))ans={a,v};
        }
        return ans;
    }
    void work(){
        for(int path=0;path<5;path++){
            int order[]={0,3,1,2,6};
            int mode=order[path];
            int at=best(mode,0);
            if(path==2)at=best(6,0);
            if(path==3)at=best(2,2);
            Game g=all[at];
            array<int,10> idx;iota(idx.begin(),idx.end(),0);b.rng.shuffle(idx);
            for(int x:idx)g=visit(g,x,mode,0,0);
        }
        // New combinations are generated with the same pair restrictions as the promising walks.
        int k=best(0,0);auto target=all[k].g;
        for(int j=0;j<14000&&b.cards.size()<9500;j++){
            U root=target[b.rng.roll(10)],m=0;
            int shared=1+j%4;
            for(int i=0;i<shared;i++){
                U x=root;int a=b.rng.roll(bits(x));while(a-->0)x&=x-1;
                root^=x&-x;m|=x&-x;
            }
            U avail=FULL^m;for(U q=m;q;q&=q-1)avail&=~b.forbid[low(q)];
            while(bits(m)<6&&avail){
                U x=avail;int a=b.rng.roll(bits(x));while(a-->0)x&=x-1;
                m|=x&-x;avail&=~(b.forbid[low(x)]|(x&-x));
            }
            if(bits(m)==6)b.put(m);
        }
        b.fill(0);
        for(int guard=0;guard<4;guard++)for(int m=0;m<10;m++)b.offer(all[best(m,guard)].g);
    }
};
int main(int argc,char**argv){
    array<int,3> widths={34,34,46};
    array<ifstream,3> inputs;
    for(int j=0;j<3;j++){
        string filename=string("runs/")+"CHL"[j]+"/"+argv[1]+".bin";
        inputs[j].open(filename,ios::binary);
        assert(inputs[j]);
    }
    return runbank(argc,argv,[&](Bag& b,int mode){
        if(b.d.round==1105){
            for(int i=1;i<6;i++)for(int j=0;j<4;j++)Margins::triple[i][j]=Margins::extra(i,j);
            assert(Margins::triple[1][3]==64);
        }
        PathBuilder runner(b,mode);
        for(int j=0;j<3;j++){
            Summary meta;
            assert(inputs[j].read((char*)&meta,sizeof(meta))&&meta.count==12000);
            for(int pos=0;pos<widths[j];pos++){
                Game a;assert(inputs[j].read((char*)&a,sizeof(a)));
                if(!ok(a.v,b.d.ref[3].v))continue;
                for(U t:a.g){assert(b.legal(t));b.put(t);}
                if(b.memo.emplace(sortKey(a.g),a.v).second)runner.all.push_back(a);
            }
        }
        runner.work();
    });
}
