#include "../1105-1254-lab1-l7273-20261218/increment.hpp"
constexpr int WIDTH=8,OUTPUT=36;
struct Pick{U ball;int force,links,loss;};
struct Entry{U ball;int link,price;};
struct Proposal{
    int cost=INT32_MAX;
    array<U,3> g{};
};
struct Responsive{
    Scope& s;
    const Ten& t;
    vector<Pick> items;
    int original[1024]{};
    map<Ten,Score> all;
    long long gains=0,trials=0;
    Responsive(Scope& a):s(a),t(s.ref.g[1]){
        items.reserve(L);original[0]=s.ref.v[1].j;
        for(U m:s.bank){
            int force=0,links=0;
            for(int i=0;i<10;i++){
                int b=bits(m&t[i]);
                if(b>=2)force|=1<<i;
                if(b==1)links|=1<<i;
            }
            if(bits(force)>3||find(t.begin(),t.end(),m)!=t.end())continue;
            items.push_back({m,force,links,s.pl.conflict(m)});
        }
        stable_sort(items.begin(),items.end(),[](auto a,auto b){return a.loss<b.loss;});
    }
    void one(int mask,int k){
        Avoid prefix;prefix.attach(s.pl.row.anchor);
        int slot[3],kept=0,num=0;
        for(int i=0;i<10;i++){
            if(mask>>i&1){slot[num++]=i;continue;}
            prefix.add(t[i]);
            for(int j=0;j<i;j++)if(!(mask>>j&1))kept+=bits(t[i]&t[j]);
        }
        assert(k==num);
        int less=mask&(mask-1);assert(original[less]>0);
        int fixed=original[mask]=original[less]-prefix.gain(t[slot[0]]);gains++;
        int n[10]{},size=0;Entry a[10*WIDTH];
        for(const Pick& p:items){
            if(p.force&~mask)continue;
            int deg=bits(p.links&~mask);
            if(deg+kept>30||n[deg]==WIDTH)continue;
            n[deg]++;a[size++]={p.ball,deg,p.loss+3300*deg};
        }
        sort(a,a+size,[](auto& u,auto& v){return tie(u.price,u.ball)<tie(v.price,v.ball);});
        // Each set of dropped positions gets its own short list; no global cost cut.
        Proposal hist[31][2];
        auto consider=[&](int e,int cost,U first,U second,U third){
            if(e>30||cost>=hist[e][1].cost)return;
            auto& q=hist[e];
            if(cost<q[0].cost){q[1]=q[0];q[0]={cost,{first,second,third}};}
            else q[1]={cost,{first,second,third}};
        };
        for(int i=0;i<size;i++){
            int e=kept+a[i].link;
            if(k==1){consider(e,a[i].price,a[i].ball,0,0);continue;}
            for(int j=i+1;j<size;j++){
                int d=bits(a[i].ball&a[j].ball);if(d>1)continue;
                int f=e+a[j].link+d;
                if(f>30)continue;
                int v=a[i].price+a[j].price+3300*d;
                if(k==2){consider(f,v,a[i].ball,a[j].ball,0);continue;}
                for(int h=j+1;h<size;h++){
                    int x=bits(a[i].ball&a[h].ball),y=bits(a[j].ball&a[h].ball);
                    if(x>1||y>1)continue;
                    consider(f+a[h].link+x+y,v+a[h].price+3300*(x+y),a[i].ball,a[j].ball,a[h].ball);
                }
            }
        }
        vector<pair<int,Proposal>> choose;
        for(int e=0;e<=30;e++)for(int j=0;j<2;j++){
            auto& q=hist[e][j];if(q.cost==INT32_MAX)continue;
            ++trials;
            choose.emplace_back(q.cost+1800*e+j*1200,q);
        }
        int cap=k==1?8:(k==2?5:4);
        sort(choose.begin(),choose.end(),[](auto& a,auto& b){return tie(a.first,a.second.g)<tie(b.first,b.second.g);});
        int tested=0;
        for(auto& candidate:choose){
            auto q=candidate.second.g;
            Ten p=t;
            for(int i=0;i<k;i++)p[slot[i]]=q[i];
            int single=linearArea(p);if(single<s.ref.v[1].a)continue;
            if(tested++>=cap)break;
            int total=fixed;
            Avoid d=prefix;
            for(int i=0;i<k;i++){total+=d.gain(q[i]);gains++;if(i+1<k)d.add(q[i]);}
            if(total>=s.ref.v[1].j)all[sortKey(p)]={single,total};
        }
    }
    void solve(ostream& out,int seed,int round){
        for(int mask=1;mask<1024;mask++)if(bits(mask)<=3)one(mask,bits(mask));
        vector<Game> options;
        for(auto& [key,value]:all)options.push_back({key,value});
        int n=0;
        set<Ten> used;
        auto ship=[&](Game b){
            if(n==OUTPUT||!used.insert(b.g).second)return;
            int u=retain(b.g,s.ref.g[1]);assert(u>=7&&ok(b.v,s.ref.v[1]));
            for(U m:b.g)assert(seen.present(m)&&s.pl.disjoint(m));
            if((seed==2101&&n%7==0)||(n==0&&round%30==0)){
                Score x=s.exact(b.g);assert(x.a==b.v.a&&x.j==b.v.j);
            }
            emit(out,b);n++;
        };
        vector<int> group(options.size());
        for(int mode=0;mode<7&&n<OUTPUT;mode++){
            map<int,pair<long long,int>> best;
            for(int i=0;i<int(options.size());i++){
                auto& z=options[i];if(used.count(z.g))continue;
                int keep=retain(z.g,s.ref.g[1]),base=retain(z.g,s.ref.g[2]);
                int delta=z.v.a-s.ref.v[1].a,extra=z.v.j-s.ref.v[1].j;
                int group=mode==0?keep:mode==1?base:mode==2?delta/3000:mode==3?delta/500:mode==4?extra/200:mode==5?delta/160:0;
                long long value=10000000LL*z.v.j+z.v.a;
                if(mode==1)value=10000000LL*min(delta,extra)+z.v.j;
                if(mode==4)value=10000000LL*z.v.a+z.v.j;
                if(value>best[group].first)best[group]={value,i};
            }
            vector<pair<long long,int>> order;
            for(auto& item:best)order.push_back(item.second);
            sort(order.rbegin(),order.rend());
            for(auto [v,i]:order)ship(options[i]);
        }
        sort(options.begin(),options.end(),[](auto& a,auto& b){return tie(a.v.j,a.v.a)>tie(b.v.j,b.v.a);});
        for(auto& z:options)ship(z);
        while(n<OUTPUT){emit(out,Game{s.ref.g[1],s.ref.v[1]});n++;}
    }
};
int main(int argc,char** argv){
    long long g=0,m=0,count=0;
    int rc=batch(argc,argv,[&](Scope& s,int round,ostream& out){
        Responsive q(s);q.solve(out,atoi(argv[1]),round);g+=q.gains;m+=q.trials;count+=q.all.size();
    });
    cout<<"subset "<<argv[1]<<" "<<m<<" "<<g<<" "<<count<<endl;return rc;
}
