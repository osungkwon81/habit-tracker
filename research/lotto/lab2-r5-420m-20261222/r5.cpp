#include "../lab2-6h-20261220/inputs.hpp"
using LL=long long;
int ranksR5[601][4][4][28];
void beginStudy(){
    init();readHistory();ifstream in("data/priority.bin",ios::binary);
    assert(in.read((char*)ranksR5,sizeof(ranksR5))&&in.peek()==EOF);
    for(int t=655;t<=1255;t++)for(int i=0;i<28;i++)assert(bands[t].rank[i]==ranksR5[t-655][1][3][i]);
}
int cell(const Frame& f,U m){
    auto& g=bands[f.t];int h=bits(g.hi&m),l=bits(g.mid&m);
    return h*7-h*(h-1)/2+l;
}
struct Problem{
    Frame f;
    const Past& past;
    vector<U> pool;
    int other[45]{};
    Problem(Frame x,const Past& p,bool fresh=false):f(x),past(p),pool(orbit(x)){
        assert(p.t==x.t);
        auto ref=standard(pool,[&](U v){return matchesOther(f,v);});
        if(fresh)f.second=ref;
        else assert(f.second==ref);
        for(U m:f.first)for(;m;m&=m-1)other[low(m)]++;
        for(U m:f.third)for(;m;m&=m-1)other[low(m)]++;
    }
    Ten select(const Spec& s)const{
        if(s[0]<0)return f.second;
        const int b=s[0],keep=s[1],size=s[2],style=s[3],w=s[4],mode=s[5],weight=s[6];
        auto& rk=ranksR5[f.t-655];const auto& pastw=past.at(w);
        Rng rng{f.seed^(0x274052064F000B4FULL+U(b)*197)};
        int attribute[45]{},shape[28]{};
        if(b==6){
            for(int k=0;k<min(int(pastw.follow.size()),3+mode*3);k++){
                for(U m=draws[pastw.follow[k]].win;m;m&=m-1)attribute[low(m)]+=1+k%2;
            }
        }
        if(b==7||b==13)for(int i=0;i<45;i++)attribute[i]=pastw.trend(i,mode);
        int shift=0;
        if(b==11){
            int n=2+mode*2,total=0;
            for(int j=1;j<=n;j++)total+=bits(draws[f.t-j].win&draws[f.t-j-1].win);
            shift=total*5>=4*n;
        }
        for(int i=0;i<28;i++){
            if(b==1||b==2)shape[i]=rk[w][mode][i];
            if(b==8){
                int t=0,v=0;for(int j=0;j<4;j++){t+=rk[j][mode][i];v=max(v,rk[j][mode][i]);}
                shape[i]=t+v;
            }
            if(b==11)shape[i]=shift?rk[w][mode%4][i]:rk[(w+1)%4][(mode+2)%4][i];
            if(b==13)shape[i]=rk[w][mode%4][i];
        }
        auto price=[&](U x,int idx,int g){
            int feat=shape[g],ext=0;
            if(b==0)feat=abs(g-(mode*4)%28);
            if(b==3||b==13){
                for(U a=x;a;a&=a-1)for(U m=a&(a-1);m;m&=m-1){
                    int i=low(a),j=low(m);
                    int v=pastw.pair[i][j];
                    if(mode%3==1)v=v>0;
                    if(mode%3==2)v=4*v-(past.d.pair[i][j]*4*pastw.w/312);
                    feat+=v;
                }
            }
            if(b==4)feat=pastw.repeat3(x);
            if(b==5||b==10)for(U a=x;a;a&=a-1)feat+=other[low(a)]*(1+(mode%3)*(other[low(a)]>=3));
            if(b==6||b==7||b==13)for(U a=x;a;a&=a-1)feat+=attribute[low(a)];
            if(b==12){
                int odd=0,close=0,last=-100;
                for(U a=x;a;a&=a-1){
                    int i=low(a);odd+=((i+1)&1);close+=i-last<=1+mode%4;last=i;
                }
                feat=abs(odd-(2+mode%3))*3+(mode>=4?-1:1)*close;
            }
            if(s[9]){
                for(U a:f.first)ext+=cost[bits(x&a)]-400;
                for(U a:f.third)ext+=cost[bits(x&a)]-400;
            }
            return feat*weight+rk[1][3][g]*s[7]+s[7]*idx/1000+ext*s[9]/100+rng.roll(1+s[10]);
        };
        Ten ans{};int count[45]{},groups[28]{};
        auto add=[&](int i,U m){
            ans[i]=m;groups[cell(f,m)]++;
            for(;m;m&=m-1)count[low(m)]++;
        };
        if(keep){
            array<pair<int,int>,10> key{};
            for(int j=0;j<10;j++){
                int index=j;
                if(s[11]==1)index=9-j;
                if(s[11]==2)index=(j%5)*2+j/5;
                if(s[11]==3)index=min(j,9-j);
                if(s[11]==4)index=rng.roll(200);
                if(s[11]>=5){
                    index=price(f.second[j],0,cell(f,f.second[j]));
                    if(s[11]==6)for(int l=0;l<10;l++)if(l!=j)index+=s[8]*bits(f.second[j]&f.second[l]);
                }
                key[j]={index,j};
            }
            sort(key.begin(),key.end());for(int i=0;i<keep;i++)add(i,f.second[key[i].second]);
        }
        struct Option{int price,g;U m;};
        vector<Option> candidates;candidates.reserve(size);
        int start=style==2?rng.roll(12000):0;
        for(int j=0;j<size;j++){
            int i=j;
            switch(style){
                case 1:i=(53*j)%12000;break;
                case 2:i=(start+181*j)%12000;break;
                case 3:i=(12000*j+rng.roll(12000))/size;break;
                case 4:i=11999-j;break;
                case 5:i=j%2?11999-j/2:j/2;break;
            }
            U x=pool[i];if(hasTicket(f.second,x)||matchesOther(f,x))continue;
            int g=cell(f,x);candidates.push_back({price(x,i,g),g,x});
        }
        auto compatible=[&](U x,int n){
            for(int j=0;j<n;j++)if(bits(ans[j]&x)>1)return false;
            return true;
        };
        for(int i=keep;i<10;i++){
            int best=INT_MAX;U win=0;
            for(auto [v,g,x]:candidates){
                if(v>=best||!compatible(x,i))continue;
                if(b==9)v+=weight*groups[g]*(1+int(groups[g]>mode%3));
                for(U m=x;m;m&=m-1){
                    int c=count[low(m)];
                    v+=s[8]*(c+(b==5||b==13?c*c:0));
                }
                if(v<best)best=v,win=x;
            }
            if(!win)for(U x:pool)if(!hasTicket(f.second,x)&&!matchesOther(f,x)&&compatible(x,i)){win=x;break;}
            if(!win)throw runtime_error("R5 후보가 부족함");
            add(i,win);
        }
        return ans;
    }
};
struct Board{Ten g;int own,full,four,high,kept,pad;};
struct TotalsR5{
    int n=0,hits[3]{},upper[3]{},prizes[5]{},orig=0;
    LL own=0,both=0;
    U sig=0x81c9059811a27bc7ULL;
    void apply(const Problem& z,const Spec& s,ostream* out=nullptr,bool audit=false){
        auto g=z.select(s);auto& f=z.f;Pack all=bundle(f,g);assert(validPack(all));
        int a=linearArea(g),u=area30(all),kept=0;
        assert(0<a&&a<=1875065&&a<u);Ten canonical=g;sort(canonical.begin(),canonical.end());
        for(U x:canonical){kept+=hasTicket(f.second,x);sig=sig*0x983adb681aced38fULL^x;}
        assert(kept==(s[0]<0?10:s[1]));
        n++;own+=a;both+=u;orig+=kept;
        if(out){
            Board row{g,a,u,upperArea(all,4),upperArea(all,5),kept,0};
            if(audit){
                assert(census(all)==(Totals{u,row.four,row.high}));assert(byEnumeration(g)==a);
                unordered_set<U> original(z.pool.begin(),z.pool.end());assert(original.size()==12000);
                for(U x:g)assert(original.count(x));
            }
            emit(*out,row);return;
        }
        const auto& target=draws.at(f.t);int maxhit=0;
        for(U x:g){
            int h=bits(x&target.win);maxhit=max(maxhit,h);
            if(h>=3)prizes[h==6?4:h==5?2+bool(x&target.bonus):h-3]++;
        }
        int w=(f.t-655)%150/50;
        hits[w]+=maxhit>=3;upper[w]+=maxhit>=4;
    }
    void show(){
        cout<<n<<' '<<sig<<' '<<orig<<' '<<own<<' '<<both;
        for(int v:hits)cout<<' '<<v;
        for(int v:upper)cout<<' '<<v;
        for(int v:prizes)cout<<' '<<v;
        cout<<endl;
    }
};
int main(int argc,char**argv){
    beginStudy();bool screen=string(argv[1])=="screen";int idx=screen?stoi(argv[2]):2;
    auto frames=load(idx);int first=frames.front().t;vector<Past> past;past.reserve(301);
    for(int t=first;t<=frames.back().t;t++)past.emplace_back(t);
    if(screen){
        vector<Problem> data;data.reserve(frames.size());
        for(auto& f:frames)data.emplace_back(f,past.at(f.t-first));
        string txt;while(cin>>txt){
            auto s=parseSpec(txt);TotalsR5 u;for(auto& p:data)u.apply(p,s);u.show();
        }
        return 0;
    }
    assert(string(argv[1])=="freeze"&&sizeof(Board)==104);auto spec=parseSpec(argv[2]);
    string path=argv[3];assert(!filesystem::exists(path));ofstream out(path+".part",ios::binary);assert(out);
    TotalsR5 totals;int checked=0;
    for(int i=0;i<23700;i++){
        bool fresh=i>=18900;
        Frame f=frames[fresh?2400+i-18900:i];
        if(fresh){f.p=61001+(i-18900)/150;f.seed=experimentSeed(f.p,f.t);}
        Problem p(f,past.at(f.t-first),fresh);
        bool audit=i==0||i==17400||i==18900||(i>=2400&&i<17400&&(i-2400)/150==(i%150*37+19)%100);
        totals.apply(p,spec,&out,audit);checked+=audit;
    }
    out.close();assert(checked==153&&out);filesystem::rename(path+".part",path);
    cout<<checked<<" ";totals.show();
}
