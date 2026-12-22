#include "bank.hpp"
struct Step {
    Bag& b;
    Score base;
    int id;
    vector<int> posted;
    map<Ten,Game> records;
    vector<Game> scanned;
    map<Ten,vector<int>> network;
    int calls=0;
    Step(Bag& x,int k):b(x),base(x.d.ref[3].v),id(k){}
    void expand(U x,int goal){
        for(U a=x;a;a&=a-1){
            U small=x^(a&-a);
            for(U c=FULL^x;c;c&=c-1){
                U t=small|(c&-c);
                if(b.legal(t))b.put(t);
            }
        }
        for(U a=x;a&&b.cards.size()<goal;a&=a-1){
            for(U a2=a&(a-1);a2&&b.cards.size()<goal;a2&=a2-1){
                U small=x^(a&-a)^(a2&-a2);
                U opts=FULL^x;
                for(U q=small;q;q&=q-1)opts&=~b.forbid[low(q)];
                for(U q=opts;q;q&=q-1){
                    U next=small|(q&-q),legal=(q&(q-1))&~b.forbid[low(q)];
                    for(U r=legal;r;r&=r-1)b.put(next|(r&-r));
                }
            }
        }
    }
    void create(){
        auto& g=b.d.ref[3].g;
        for(U x:g)expand(x,id==7?9500:4500);
        for(int i=2;i>=1;i--)for(U x:b.d.ref[i].g)if(find(g.begin(),g.end(),x)==g.end())expand(x,7000);
        // Mix different parent tickets. Hold one to three labels, then complete with unused pairs.
        for(int i=0;i<22000&&b.cards.size()<(id==7?10200:8900);i++){
            U x=g[b.rng.roll(10)],v=FULL,t=0;
            for(int j=0;j<6&&v;j++){
                U choice=v;if(j<(id==7?3:1)&&(v&x))choice=v&x;
                int a=b.rng.roll(bits(choice));while(a-->0)choice&=choice-1;
                int k=low(choice);
                t|=1ULL<<k;v&=~(b.forbid[k]|(1ULL<<k));
            }
            if(bits(t)==6)b.put(t);
        }
        b.fill(id==7?0:1);
    }
    int remember(const Game& a){
        Ten key=sortKey(a.g);auto q=b.memo.emplace(key,a.v);
        assert(q.first->second.a==a.v.a&&q.first->second.j==a.v.j);
        int pos=scanned.size();scanned.push_back(a);return pos;
    }
    long long rate(const Game& y,int z)const{
        auto p=y.v;
        long long da=p.a-base.a,dj=p.j-base.j;
        switch(z){
            case 0:return 100000*dj+da;
            case 1:return 100000*da+dj;
            case 2:return 12*dj+da;
            case 3:return dj+da;
            case 4:return dj*3+da;
            case 5:return 100000*min(da,dj)+da+dj;
            case 6:return 2*dj+da;
            case 7:return 6*dj+da+320LL*retain(y.g,b.d.ref[3].g);
            default:return da*6+dj;
        }
    }
    void neighbors(int origin){
        auto src=scanned[origin];
        auto key=sortKey(src.g);if(network.count(key))return;
        auto& adj=network[key];
        Ten g=src.g;
        int pr[10]{},e[10]{},f[45]{},fa[45]{};
        U adjOwn[10][45]{};
        for(int i=0;i<10;i++){
            for(U q=g[i];q;q&=q-1){++f[low(q)];pr[i]+=b.plan.freq[low(q)];}
            for(int j=0;j<10;j++)if(i!=j&&g[i]&g[j])e[i]++;
        }
        int limit=id==7?6:10;
        using Pick=pair<int,U>;
        Pick top[10][10][10]{};
        int n[10][10]{};
        for(U card:b.cards){
            int over=0,force=-1,pos=0,mask=0;
            for(;pos<10;pos++){
                int s=bits(card&g[pos]);
                if(s>1){if(force>=0||s==6)break;force=pos;}
                else if(s){over++;mask|=1<<pos;}
            }
            if(pos!=10)continue;
            int price=0;for(U q=card;q;q&=q-1)price+=b.plan.freq[low(q)];
            for(int i=(force<0?0:force);i<(force<0?10:force+1);i++){
                int x=over-((mask>>i)&1),gap=price+x-pr[i]-e[i];
                if(gap>1||x>e[i]+(id==7?0:1))continue;
                auto &qty=n[i][x];auto &v=top[i][x];
                int val=gap*10000+b.rng.roll(900)+(id==7?(6-bits(g[i]&card))*400:0);
                if(qty==limit&&val>=v[qty-1].first)continue;
                int l=min(qty,limit-1);
                while(l&&val<v[l-1].first){v[l]=v[l-1];--l;}
                v[l]={val,card};qty=min(qty+1,limit);
            }
        }
        for(int i=0;i<10;i++){
            Avoid set;set.attach(b.d.fixed);
            for(int k=0;k<10;k++)if(k!=i)set.add(g[k]);
            int ref=src.v.j-set.gain(g[i]);
            for(int e0=0;e0<10;e0++)for(int l=0;l<n[i][e0];l++){
                U card=top[i][e0][l].second;
                Ten c=g;c[i]=card;int area=linearArea(c);
                auto it=b.memo.find(sortKey(c));
                if(it==b.memo.end())calls++;
                int j=it==b.memo.end()?ref+set.gain(card):it->second.j;
                if(area<base.a-6700||j<base.j-9500)continue;
                int ix=remember(Game{c,{area,j}});adj.push_back(ix);
            }
        }
    }
    int best(int method,int mode){
        int k=0;long long high=rate(scanned[0],method);
        for(int i=1;i<scanned.size();i++){
            auto p=scanned[i];
            if(mode==0&&!ok(p.v,base))continue;
            if(mode==1&&p.v.j<base.j)continue;
            if(mode==2&&p.v.a<base.a)continue;
            if(mode==3&&p.v.j<base.j-4900)continue;
            long long val=rate(p,method);
            if(val>high){k=i;high=val;}
        }
        return k;
    }
    void go(){
        create();
        remember(b.d.ref[3]);remember(b.d.ref[2]);
        neighbors(0);
        int m=id==7?3:6;
        int modes[]={5,1,0,2,3,5};
        for(int t=0;t<m;t++){
            int now=best(modes[t],0);
            if(t==2&&id==8)now=1;
            neighbors(now);
        }
        for(int mode=0;mode<4;mode++)for(int i=0;i<9;i++)b.offer(scanned[best(i,mode)].g);
    }
};
int main(int argc,char**argv){
    long long visits=0;
    int r=runbank(argc,argv,[&](Bag& b,int id){
        Step x(b,id);x.go();visits+=x.calls;
    });
    if(string(argv[1])=="2101")cerr<<"search "<<visits<<endl;
    return r;
}
