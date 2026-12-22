#define main earlierIssue
#include "issue.cpp"
#undef main

bool firstGate(const Ticket& t,const Rule& u){
    bool active=gate(t,u.a);
    if(u.f!=20)return active;
    bool alt=gate(t,u.b);
    switch(u.c%4){
        case 0:return active&&alt;
        case 1:return active||alt;
        case 2:return active!=alt;
        default:return active&&!alt;
    }
}
int extra(const Ticket& t,const Rule& u){
    if(!firstGate(t,u))return t.x[0];
    int shift=u.f==23&&t.group(1+u.b%5)!=0?5:0;
    int value=t.x[0]%10;
    for(int p=1;p<=5;p++){
        auto& q=t.q[p];int src=q[0],alt=q[u.bits[p-1+shift]-'A'];
        bool use=true;
        if(u.f==21){
            int v=(src==q[1])+(src==q[2])+(src==q[3]);
            int gain=(alt==q[1])+(alt==q[2])+(alt==q[3]);
            use=u.c==0?v<=u.b:u.c==1?gain>u.b:u.c==2?gain>=v:u.c==3?v==u.b:gain>v;
        }
        if(u.f==22){
            int n=0;
            for(int j=1;j<=3;j++)n+=t.x[j]%TEN[p]==t.x[0]%TEN[p];
            use=u.c==0?n>=u.b:u.c==1?n<=u.b:u.c==2?n==u.b:n!=u.b;
        }
        if(u.f==24){
            int delta=dist10(src,alt),before=digit(t.previous,p);
            int diff=dist10(src,before)-dist10(alt,before);
            use=u.c==0?delta<=u.b:u.c==1?delta>=u.b:u.c==2?diff>=u.b-2:u.c==3?diff<=u.b-2:delta==u.b;
        }
        value+=TEN[p]*(use?alt:src);
    }
    return value;
}
struct Model{
    Rule u{};
    int64_t score=0;
    int first=0,good=0,up=0,lost=0,drops=0,changes=0;
    array<int,12> counts{};
    uint64_t signature=0;
    bool operator<(const Model& b) const{
        if(score!=b.score)return score>b.score;
        if(changes!=b.changes)return changes<b.changes;
        return signature<b.signature;
    }
};
using Group=vector<Model>;
constexpr int BANK=6*3*4*3;
Group elite[BANK];
vector<Draw> subset;
int reference[3][6]{};
mt19937_64 gen(202612182001ULL);
int take(int n){return int(gen()%n);}
int op(int type){
    int x=take(10);
    if(x<3)return 0;
    return take(type==0?4:type==1?20:32);
}
void varyGate(Rule& u){
    u.a=take(10)<3?0:1+take(35);
    u.b=u.c=0;
    if(u.f==20){u.b=1+take(35);u.c=take(4);}
    if(u.f==21){u.b=take(3);u.c=take(5);}
    if(u.f==22){u.b=take(4);u.c=take(4);}
    if(u.f==23)u.b=take(5);
    if(u.f==24){u.b=1+take(5);u.c=take(5);}
}
Model propose(int group){
    int type=(group/6)%3;
    auto& pool=elite[group];
    Model proposal;auto& u=proposal.u;
    u.f=19+group%6;u.d=group;u.e=0;
    if(pool.size()<16||take(100)<31){
        varyGate(u);
        for(int p=0;p<(u.f==23?10:5);p++)u.bits+=char('A'+op(type));
    }else{
        u=pool[take(pool.size())].u;
        int mutation=take(5);
        if(mutation==0||mutation==1){
            auto& donor=pool[take(pool.size())].u;
            for(int j=0;j<int(u.bits.size());j++)if(take(2))u.bits[j]=donor.bits[j];
        }
        if(mutation==1||mutation==2)varyGate(u);
        if(mutation>2||take(4)==0){
            int count=1+take(3);
            for(int j=0;j<count;j++)u.bits[take(u.bits.size())]=char('A'+op(type));
        }
    }
    return proposal;
}
bool assess(Model& m){
    int bank=m.u.d,guard=bank/72,objective=bank/18%4;
    int periods[3][6]={};uint64_t sig=1469598103934665603ULL;
    for(auto& d:subset){
        auto& t=d.t[d.slot];
        int x=extra(t,m.u);int z=level(x,d.y);
        if(guard>0&&d.base==6&&z<6)return false;
        if(guard==2&&z<d.base)return false;
        m.changes+=x!=t.x[0];
        sig=(sig^uint64_t(x))*1099511628211ULL;
        if(z<d.base){m.drops++;m.lost+=d.base==6;}
        for(int p=0;p<z;p++){
            m.counts[6+p]++;if(d.slot<2)m.counts[p]++;
            periods[(d.r-94)/63][p]++;
        }
    }
    if(!m.changes)return false;
    m.signature=sig;
    const int values[][6]={{0,5,5,5,5,5},{0,1,2,5,9,28},{0,4,6,10,12,25},{0,8,6,4,3,18}};
    int sum=0,worst=1000000,first2=0,across[6]={};
    for(int b=0;b<3;b++){
        int total=0,good=1;
        for(int p=1;p<=5;p++){
            int gain=periods[b][p]-reference[b][p];
            if(gain<0)good=0;
            total+=gain*values[objective][p];across[p]+=gain;
        }
        m.good+=good;sum+=total;worst=min(worst,total);
    }
    for(int p=1;p<=5;p++){
        m.up+=across[p]>0;
        first2+=m.counts[p]*values[objective][p];
    }
    m.first=m.counts[11];
    m.score=100LL*(sum*3+worst*4+first2+m.good*20+m.up*7-m.lost*25-m.drops*3)-m.changes;
    return true;
}
void search(long long end){
    vector<Draw> x=loadFeatures("roll",94,282);
    auto z=loadFeatures("train",2,282);labels(z,"train");
    for(int j=0;j<189;j++){
        auto& d=x[j];auto& old=z[j+92];
        assert(old.r==d.r&&old.prev==d.prev);
        if(old.slot<0)continue;
        d.y=old.y;d.slot=old.slot;d.base=old.base;
        for(int p=0;p<d.base;p++)reference[j/63][p]++;
        subset.push_back(d);
    }
    assert(subset.size()==107);
    if(ifstream("extra.lst")||ifstream("extra-progress.csv")||ifstream("extra-hits.csv"))throw runtime_error("Existing archive");
    ofstream trace("extra-progress.csv");
    trace<<"trials,eligible,retained,elapsed\n";
    auto start=time(nullptr);long long n=0,accepted=0;
    while(time(nullptr)<end){
        for(int j=0;j<BANK;j++){
            n++;Model m=propose(j);
            if(!assess(m))continue;
            accepted++;
            Group& g=elite[j];
            if(g.size()==48&&!(m<g.back()))continue;
            bool seen=false;
            for(auto& v:g)if(m.signature==v.signature){seen=true;break;}
            if(seen)continue;
            g.insert(lower_bound(g.begin(),g.end(),m),m);
            if(g.size()>48)g.pop_back();
        }
        if(n==BANK||n%(10000*BANK)==0){
            int c=0;for(auto& g:elite)c+=g.size();
            trace<<n<<','<<accepted<<','<<c<<','<<time(nullptr)-start<<endl;
            if(n==BANK||n%(100000*BANK)==0)cout<<n<<" proposals at "<<time(nullptr)-start<<" s"<<endl;
        }
    }
    int count[6]={},finalists=0;
    ofstream out("extra.lst"),hits("extra-hits.csv");
    hits<<"id,lost,safe,up,p7,p6,p5,p4,p3,p1,f7,f6,f5,f4,f3,f1,changes,drops\n";
    for(auto& g:elite)for(auto& item:g){
        auto& v=item.u;
        v.id=810000000+1000000*v.f+count[v.f-19]++;
        out<<v.id<<' '<<v.f<<' '<<v.a<<' '<<v.b<<' '<<v.c<<' '<<v.d<<" 0 "<<stamp(v.bits)<<"\n";
        hits<<v.id<<','<<item.lost<<','<<item.good<<','<<item.up;
        for(int a:item.counts)hits<<','<<a;
        hits<<','<<item.changes<<','<<item.drops<<'\n';
        finalists++;
    }
    hits.close();out.close();assert(out&&hits&&finalists>0);
    trace<<n<<','<<accepted<<','<<finalists<<','<<time(nullptr)-start<<endl;
    cout<<n<<" proposals, "<<accepted<<" eligible, "<<finalists<<" retained"<<endl;
}
int main(int argc,char**argv){
    if(argc==3&&string(argv[1])=="search"){search(stoll(argv[2]));return 0;}
    assert(argc==3);
    bool train=string(argv[1])=="train";assert(train||string(argv[1])=="later");
    auto rows=loadFeatures(argv[1],train?2:283,train?282:345);
    vector<uint32_t> buf(1+rows.size()*4);
    ifstream file(argv[2]);Rule u;
    while(file>>u.id>>u.f>>u.a>>u.b>>u.c>>u.d>>u.e>>u.bits){
        u.bits=unstamp(u.bits);
        int idx=0;buf[idx++]=u.id;
        for(auto& d:rows)for(auto& t:d.t){
            int x=extra(t,u);
            assert(x>=0&&x<1000000&&x%10==t.x[0]%10);
            buf[idx++]=x;
        }
        cout.write((char*)buf.data(),sizeof(uint32_t)*idx);
    }
    assert(file.eof()&&cout);
}
