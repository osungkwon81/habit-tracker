#include "domain.hpp"
constexpr int COUNT=12,TOP=4,WIDTH=5;
struct Item {U m;int collision,link,price;};
struct Choice{U m;int deg,cost;};
struct Solution{int loss;Ten g;};
struct TicketExchange{
    Scope& src;
    const Ten& base;
    vector<Item> info;
    struct Bucket{
        Solution row[TOP];
        int n=0;
        int upper()const{return n<TOP?INT32_MAX:row[TOP-1].loss;}
        void insert(Ten t,int val){
            if(val>=upper())return;
            int at=min(TOP-1,n);
            while(at>0&&val<row[at-1].loss){row[at]=row[at-1];at--;}
            row[at]={val,t};n=min(n+1,TOP);
        }
    } save[31];
    TicketExchange(Scope& s):src(s),base(s.ref.g[0]){
        info.reserve(L);
        for(U m:src.bank){
            int coll=0,link=0;
            for(int i=0;i<10;i++){
                int c=bits(m&base[i]);
                if(c>=2)coll|=1<<i;
                if(c==1)link|=1<<i;
            }
            if(bits(coll)<=3&&find(base.begin(),base.end(),m)==base.end())
                info.push_back({m,coll,link,src.pl.conflict(m)});
        }
    }
    void explore(int mask,int k){
        int slot[3],n=0,baseCost=0,e=0;
        for(int i=0;i<10;i++){
            if((mask>>i)&1){slot[n++]=i;continue;}
            baseCost+=src.pl.conflict(base[i]);
            for(int j=0;j<i;j++)if(!((mask>>j)&1))e+=bits(base[i]&base[j]);
        }
        assert(n==k);baseCost+=3300*e;
        Ten t=base;
        if(k==1){
            for(auto& a:info)if(!(a.collision&~mask)){
                int d=bits(a.link&~mask);
                if(e+d>30)continue;
                int cost=baseCost+a.price+3300*d;
                if(cost>=save[e+d].upper())continue;
                t[slot[0]]=a.m;
                if(linearArea(t)>=src.ref.v[0].a)save[e+d].insert(t,cost);
            }
            return;
        }
        Choice groups[9][WIDTH];int len[9]{},cap[9];fill(cap,cap+9,INT32_MAX);
        for(auto& a:info)if(!(a.collision&~mask)){
            int d=bits(a.link&~mask);
            if(a.price>=cap[d]||d+e>30)continue;
            int at=min(len[d],WIDTH-1);
            while(at&&a.price<groups[d][at-1].cost){groups[d][at]=groups[d][at-1];at--;}
            groups[d][at]={a.m,d,a.price};
            len[d]=min(WIDTH,len[d]+1);
            if(len[d]==WIDTH)cap[d]=groups[d][WIDTH-1].cost;
        }
        Choice a[9*WIDTH];int size=0;
        for(int d=0;d<=10-k;d++)for(int j=0;j<len[d];j++)a[size++]=groups[d][j];
        for(int i=0;i<size;i++){
            t[slot[0]]=a[i].m;
            int vi=baseCost+a[i].cost+3300*a[i].deg;
            for(int j=i+1;j<size;j++){
                int z=bits(a[i].m&a[j].m);if(z>=2)continue;
                int y=e+a[i].deg+a[j].deg+z;if(y>30)continue;
                int v=vi+a[j].cost+3300*(a[j].deg+z);
                t[slot[1]]=a[j].m;
                if(k==2){
                    if(v<save[y].upper()&&linearArea(t)>=src.ref.v[0].a)save[y].insert(t,v);
                }else for(int h=j+1;h<size;h++){
                    if(y+a[h].deg>30)break;
                    int u=bits(a[i].m&a[h].m),w=bits(a[j].m&a[h].m);
                    int f=y+a[h].deg+u+w;
                    if(u>1||w>1||f>30)continue;
                    int price=v+a[h].cost+3300*(a[h].deg+u+w);
                    if(price>=save[f].upper())continue;
                    t[slot[2]]=a[h].m;
                    if(linearArea(t)>=src.ref.v[0].a)save[f].insert(t,price);
                }
            }
        }
    }
    void output(ostream& dst){
        for(int k=1;k<=3;k++){
            for(auto& r:save)r.n=0;
            for(int mask=1;mask<1024;mask++)if(bits(mask)==k)explore(mask,k);
            vector<pair<int,Ten>> shortList;
            for(int e=0;e<=30;e++){
                for(int j=0;j<save[e].n;j++){
                    auto& x=save[e].row[j];
                    shortList.emplace_back(x.loss+(j==0?0:4800),x.g);
                }
            }
            sort(shortList.begin(),shortList.end());
            for(int j=0;j<COUNT;j++){
                auto t=j<int(shortList.size())?shortList[j].second:base;
                assert(t==base||retain(t,base)==10-k);
                emit(dst,Game{t,src.exact(t)});
            }
        }
    }
};
int main(int argc,char** argv){
    return batch(argc,argv,[](Scope& s,int,ostream& dst){TicketExchange(s).output(dst);});
}
