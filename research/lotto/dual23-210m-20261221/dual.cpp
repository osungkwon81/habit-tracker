#include "../lab2-6h-20261220/methods.hpp"
using LL=long long;
struct Stage{
    Scene z;
    const Past& past;
    int lab;
    Stage(const Frame& f,const Past& h,int id):z(f,id==2),past(h),lab(id){}
    Ten prior()const{return lab==2?z.x.second:z.x.third;}
    Response second(const Spec& s)const{
        Rng rng{z.x.seed^0xacd133754080b12cULL};
        const auto& p=past.at(s[2]);const auto& pool=z.ordered;
        int attr[45]{};
        for(int i=0;i<45;i++){
            if(s[0]==3){
                for(int j=0;j<min(12,int(p.follow.size()));j++)attr[i]+=int(draws[p.follow[j]].win>>i&1);
                attr[i]*=5;
            }else if(s[0]==2)attr[i]=p.trend(i,2);
            else if(s[0]==4)attr[i]=min(30,p.lag[i]);
            else if(s[0]==5)attr[i]=p.n[i]-past.d.n[i]*p.w/312;
            else attr[i]=p.trend(i,s[11]);
        }
        auto value=[&](U x,int idx){
            int external=0,stat=0,hi=INT_MIN,lo=INT_MAX;
            for(U y:z.base){
                int n=bits(x&y);external+=cost[n]-400+int(n>=3)*15000;
            }
            if(s[0]==1)stat=p.repeat3(x)*6;
            else for(U a=x;a;a&=a-1){
                int i=low(a);
                if(s[0]==0){
                    for(U b=a&(a-1);b;b&=b-1)stat+=p.pair[i][low(b)];
                }else if(s[0]==6)hi=max(hi,attr[i]),lo=min(lo,attr[i]);
                else stat+=attr[i];
            }
            if(s[0]==6)stat=hi-lo;
            return external*s[5]/100+stat*s[3]+s[4]*idx/100+rng.roll(s[10]+1);
        };
        Ten ans{};array<pair<int,int>,10> keep;
        for(int i=0;i<10;i++){
            int order=s[8]==0?i:s[8]==1?9-i:s[8]==2?i%5*2+i/5:s[8]==3?min(i,9-i):rng.roll(10);
            keep[i]={value(z.x.second[i],0)+s[9]*order,i};
        }
        sort(keep.begin(),keep.end());
        for(int i=0;i<s[1];i++)ans[i]=z.x.second[keep[i].second];
        vector<pair<int,U>> options;options.reserve(s[7]);
        int stride=1;
        if(s[8]==1)stride=11999;
        if(s[8]==2)stride=53;
        if(s[8]==3)stride=181;
        if(s[8]==4)stride=421;
        int start=s[8]==4?rng.roll(12000):0;
        for(int j=0;j<s[7];j++){
            int idx=(start+stride*j)%12000;
            U x=pool[idx];
            if(hasTicket(z.x.second,x)||matchesOther(z.x,x))continue;
            options.push_back({value(x,idx),x});
        }
        auto allowed=[&](U x,int count){
            if(matchesOther(z.x,x)||hasTicket(z.x.second,x))return false;
            for(int i=0;i<count;i++)if(bits(ans[i]&x)>1)return false;
            return true;
        };
        for(int i=s[1];i<10;i++){
            int best=INT_MAX;U winner=0;
            for(auto [v,x]:options){
                if(v>=best)continue;
                bool ok=true;
                for(int j=0;j<i;j++){
                    int a=bits(ans[j]&x);
                    if(a>1){ok=false;break;}
                    v+=a*s[6];
                }
                if(ok&&v<best)best=v,winner=x;
            }
            if(!winner)for(U x:pool)if(allowed(x,i)){winner=x;break;}
            if(!winner)throw runtime_error("R5 교체 실패");
            ans[i]=winner;
        }
        return {ans,0};
    }
    Response third(const Spec& s)const{
        Rng rng{z.x.seed^0x188d7d8707a2b619ULL};
        const auto& p=past.at(s[2]);
        Ten shape{};
        int branch=s[0];vector<Edge> edges;
        if(branch==0)shape=direct(1);
        if(branch==1)shape=direct(0);
        if(branch==2)shape=direct(2);
        if(branch==3)shape=direct(3);
        if(branch==4)shape=direct(5);
        if(branch==5){
            for(int i=0;i<5;i++)for(int j=0;j<i;j++)edges.emplace_back(i,j);
            for(int i=0;i<5;i++)edges.emplace_back(i,i+5);
            shape=design(edges);
        }
        if(branch==6){
            vector<Edge> all;
            for(int i=0;i<10;i++)for(int j=0;j<i;j++)all.emplace_back(i,j);
            rng.shuffle(all);int degree[10]{};
            for(auto [i,j]:all)if(degree[i]<s[11]&&degree[j]<s[11]){
                edges.emplace_back(i,j);degree[i]++;degree[j]++;
                if(edges.size()==15)break;
            }
            shape=edges.size()==15?design(edges):direct(1);
        }
        auto v=rng.perm();int loads[45]{};
        for(int i=0;i<45;i++){
            int a=0,b=0;
            for(U x:z.x.first)a+=int((x>>i)&1);
            for(U x:z.x.second)b+=int((x>>i)&1);
            loads[i]=a*s[3]+b*s[4]+p.trend(i,s[1])*s[5]+rng.roll(1+s[6]);
        }
        stable_sort(v.begin(),v.end(),[&](U a,U b){return loads[low(a)]<loads[low(b)];});
        for(int i=14;i>0;i--)swap(v[i],v[rng.roll(i+1)]);
        for(int i=44;i>15;i--)swap(v[i],v[15+rng.roll(i-14)]);
        Ten a=permuteAll(shape,v);
        auto price=[&](U x){
            int value=0;
            for(const Ten* group:{&z.x.first,&z.x.second}){
                for(U y:*group){
                    int n=bits(x&y);
                    if(n==6)return 15000000;
                    value+=cost[n]-400+s[7]*C[n][2]+s[8]*(n>=3);
                }
            }
            return value;
        };
        int val[10]{},total=0;
        for(int i=0;i<10;i++){val[i]=price(a[i]);total+=val[i];}
        int best=total;Ten winner=a;
        for(int step=0;step<s[9];step++){
            int b=rng.roll(45),c=rng.roll(44);if(c>=b)++c;
            if(step%3==0)b=low(v[rng.roll(15)]),c=low(v[15+rng.roll(30)]);
            U move=(1ULL<<b)|(1ULL<<c);
            int delta[10]{},next=total;
            for(int i=0;i<10;i++)if(bits(move&a[i])==1){
                delta[i]=price(a[i]^move)-val[i];next+=delta[i];
            }
            if(next>total&&(next-total>s[10]*(s[9]-step)/s[9]||rng.roll(5)))continue;
            for(int i=0;i<10;i++)if(bits(move&a[i])==1){a[i]^=move;val[i]+=delta[i];}
            total=next;if(total<best)winner=a,best=total;
        }
        for(U x:winner)if(hasTicket(z.x.first,x)||hasTicket(z.x.second,x))return {z.x.third,1};
        return {winner,0};
    }
    Response run(const Spec& s)const{
        if(s[0]<0)return {prior(),0};
        return lab==2?second(s):third(s);
    }
};
Pack combine(const Frame& f,const Ten& a,const Ten& b){
    Pack g;copy_n(f.first.begin(),10,g.begin());copy_n(a.begin(),10,g.begin()+10);copy_n(b.begin(),10,g.begin()+20);
    assert(validPack(g));return g;
}
struct Result{
    int n=0,back=0,hit[3]{},upper[3]{},prizes[5]{};
    LL own=0,both=0,four=0;
    U sig=0xf106ffdfe56380d9ULL;
    void assess(const Stage& z,const Spec& s){
        auto result=z.run(s);const auto& f=z.z.x;const Ten& g=result.games;
        auto pack=z.lab==2?combine(f,g,f.third):combine(f,f.second,g);
        int high=0;auto goal=draws[f.t];
        for(U x:g){
            int k=bits(x&goal.win);high=max(high,k);
            if(k>=3)++prizes[k==6?4:k==5?2+int(bool(x&goal.bonus)):k-3];
            sig=sig*0x983adb681aced38fULL^x;
        }
        int part=(f.t-655)%150/50;
        hit[part]+=high>=3;upper[part]+=high>=4;
        ++n;back+=result.backup;
        own+=linearArea(g);both+=area30(pack);four+=upperArea(pack,4);
    }
    void show(){
        cout<<n<<' '<<back<<' '<<sig<<' '<<own<<' '<<both<<' '<<four;
        for(int i:hit)cout<<' '<<i;
        for(int i:upper)cout<<' '<<i;
        for(int i:prizes)cout<<' '<<i;
        cout<<endl;
    }
};
struct Board{Ten games;int area,full,four,high,flag;};
Board inspect(const Frame& f,Ten a,Ten b,int id,int flag,bool audit){
    Pack g=combine(f,a,b);Ten own=id==2?a:b;
    Board v{own,linearArea(own),area30(g),upperArea(g,4),upperArea(g,5),flag};
    if(audit){
        assert(census(g)==(Totals{v.full,v.four,v.high}));
        assert(byEnumeration(own)==v.area);
    }
    return v;
}
int main(int argc,char**argv){
    init();readHistory();int id=stoi(argv[2]);bool learn=string(argv[1])=="screen";
    int idx=learn?stoi(argv[3]):2;
    vector<Frame> frames=load(idx);int first=frames.front().t;
    vector<Past> past;past.reserve(301);
    for(int t=first;t<=frames.back().t;t++)past.emplace_back(t);
    if(learn){
        vector<Stage> scenes;scenes.reserve(frames.size());
        for(auto& f:frames)scenes.emplace_back(f,past.at(f.t-first),id);
        string rule;while(cin>>rule){
            Spec s=parseSpec(rule);Result stats;for(auto& z:scenes)stats.assess(z,s);
            stats.show();
        }
        return 0;
    }
    assert(string(argv[1])=="freeze");Spec s=parseSpec(argv[3]);string path=argv[4];
    assert(!filesystem::exists(path));ofstream out(path+".part",ios::binary);assert(out);
    int n=0,fail=0;static_assert(sizeof(Board)==104);
    ifstream left,right;
    if(id==23){
        left.open(argv[5],ios::binary);right.open(argv[6],ios::binary);assert(left&&right);
    }
    for(int i=0;i<frames.size();i++){
        auto& f=frames[i];auto& h=past.at(f.t-first);
        bool audit=i==0||i==17400||(i>=2400&&i<17400&&(i-2400)/150==(i%150*37+19)%100);
        Board row{};
        if(id==23){
            Board a,b;assert(left.read((char*)&a,sizeof a)&&right.read((char*)&b,sizeof b));
            bool clash=false;
            for(U x:a.games)clash|=hasTicket(b.games,x);
            if(clash){
                Frame z=f;z.second=a.games;
                b.games=Stage(z,h,3).run(s).games;
            }
            row=inspect(f,a.games,b.games,3,clash,audit);
        }else{
            auto v=Stage(f,h,id).run(s);
            auto a=id==2?v.games:f.second,b=id==3?v.games:f.third;
            if(id==2){
                int kept=0;for(U x:a)kept+=hasTicket(f.second,x);assert(kept==s[1]);
            }
            row=inspect(f,a,b,id,v.backup,audit);
        }
        emit(out,row);n+=audit;fail+=row.flag;
    }
    out.close();assert(out&&n==152);filesystem::rename(path+".part",path);
    cout<<n<<" "<<frames.size()<<" "<<fail<<endl;
}
