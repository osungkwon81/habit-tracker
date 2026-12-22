#include "parent.hpp"
using LL=long long;
Spec parent;
int fourCost[7];
vector<int> subsets[11];
void setup(){
    init();ifstream cfg("base/case.txt");for(auto& x:parent)assert(cfg>>x);
    for(int i=0;i<1024;i++)subsets[bits(i)].push_back(i);
    for(int s=0;s<7;s++)for(int k=0;k<=s;k++)for(int a=max(0,4-k);a<=6-s;a++)for(int b=max(0,4-k);b<=6-s;b++){
        int d=6-a-b-k;
        if(d>=0)fourCost[s]+=C[s][k]*C[6-s][a]*C[6-s][b]*C[33+s][d];
    }
    assert(fourCost[6]==11350);
}
struct Problem{
    Scene z;
    Ten c;
    int conflict[10]{},pairing[20][20]{},links[20]{},loss3[20]{},loss4[20]{},severe[20]{},concentration[20]{},vsC[10]{};
    int baseHigh;
    U at(int i)const{return i<10?z.x.second[i]:c[i-10];}
    Problem(const Frame& f,Ten entry):z(f,false),c(entry){
        baseHigh=upperArea(bundle(f,f.second),5);
        for(int i=0;i<20;i++){
            for(int j=0;j<20;j++){
                int n=bits(at(i)&at(j));pairing[i][j]=n;
                if(i<10&&j>=10){
                    if(n>=2)conflict[i]|=1<<(j-10);
                    vsC[i]+=cost[n]-400;
                }
            }
            for(U m:z.base){
                int n=bits(m&at(i));
                loss3[i]+=cost[n]-400;loss4[i]+=fourCost[n];
                severe[i]+=(n>=4);links[i]+=n>=2;
            }
            for(U m=at(i);m;m&=m-1)concentration[i]+=C[z.freq[low(m)]][2];
        }
    }
    pair<int,int> choose(int k,bool refill,const Spec& s)const{
        Rng r{z.x.seed^0xdc925d2a192d1d9dULL};LL score[20];int mode=s[0];
        int rotation=r.roll(10);
        for(int i=0;i<20;i++){
            int rank=i%10,order=rank;
            if(mode==1)order=(rank%5)*2+rank/5;
            if(mode==2)order=9-rank;
            if(mode==3)order=(rank+rotation)%10;
            if(mode==4)order=min(rank,9-rank);
            if(mode==5)order=(rank*s[11]+rotation)%10;
            score[i]=LL(loss3[i])*s[1]/100+LL(loss4[i])*s[2]+LL(severe[i])*1000000000+
              order*(i<10?s[3]:s[4])+r.roll(1+s[5]);
            if(mode>=1)score[i]+=LL(links[i])*s[6];
            if(mode==2||mode==5)score[i]+=LL(concentration[i])*s[7];
            if(i<10&&(mode==3||mode==5))score[i]+=LL(vsC[i])*s[8]/100;
        }
        int bestMask=0,bestC=0,least=99;
        LL price=LLONG_MAX;
        for(int a:subsets[k]){
            int blocked=0;LL value=0;
            for(int m=a;m;m&=m-1){
                int i=low(m);blocked|=conflict[i];value+=score[i];
                for(int n=m&(m-1);n;n&=n-1)value+=pairing[i][low(n)]*s[9];
            }
            if(refill){
                if(mode==4||mode==5)value+=LL(bits(blocked))*s[10];
                if(value<price)price=value,bestMask=a;
                continue;
            }
            int shortage=max(0,bits(blocked)-k);
            if(shortage>least)continue;
            int used=0;
            for(int t=0;t<10-k;t++){
                int available=(1023^used)&~blocked;
                if(!available)available=1023^used;
                int best=-1;LL minval=LLONG_MAX;
                for(int m=available;m;m&=m-1){
                    int j=low(m)+10;LL cost0=score[j];
                    for(int n=a;n;n&=n-1){
                        int hit=pairing[low(n)][j];
                        cost0+=hit*s[9]+LL(hit>=2)*cost[hit]*12+LL(hit>=4)*1000000000;
                    }
                    for(int n=used;n;n&=n-1)cost0+=pairing[low(n)+10][j]*s[9];
                    if(cost0<minval)minval=cost0,best=j-10;
                }
                assert(best>=0);value+=minval;used|=1<<best;
            }
            if(mode==4||mode==5)value+=LL(bits(blocked))*s[10];
            if(shortage<least||value<price)least=shortage,price=value,bestMask=a,bestC=used;
        }
        assert(bits(bestMask)==k&&bits(bestC)==(refill?0:10-k));
        return {bestMask,bestC};
    }
    Response compose(int key,const Spec& s)const{
        if(key==-1)return {z.x.second,0};
        if(key==0)return {c,0};
        int k=key%10;bool refill=key>=10;
        auto [a,b]=choose(k,refill,s);
        Ten g{};int n=0,blocked=0;
        for(int i=0;i<10;i++)if(a>>i&1)g[n++]=at(i),blocked|=conflict[i];
        if(!refill){
            for(int i=0;i<10;i++)if(b>>i&1)g[n++]=c[i];
            assert(n==10);
            return {g,int((b&blocked)!=0)};
        }
        Complement maker(z,parent);
        for(int j=0;j<k;j++)maker.place(j,g[j]);
        auto allowed=[&](U m){return m&&!hasTicket(z.x.second,m)&&!matchesOther(z.x,m);};
        for(int j=k;j<10;j++){
            U m=0;int best=INT_MAX;
            for(int p=0;p<parent[9];p++){
                U x=maker.greedy(p);if(!allowed(x))continue;
                int v=maker.price(x);if(v<best)m=x,best=v;
            }
            if(!m)throw runtime_error("C-보완 재선발 실패");
            maker.place(j,m);
        }
        for(int step=0;step<parent[11];step++){
            int i=k+maker.rng.roll(10-k);maker.rng.roll(10-k);
            U a=maker.g[i];maker.place(i,0);
            U x=sampleOne(a,maker.rng),y=sampleOne(FULL^a,maker.rng);
            if(step%2)for(int l=0;l<2;l++){
                U b1=sampleOne(a,maker.rng),b2=sampleOne(FULL^a,maker.rng);
                if(maker.loadCost(low(b1))>maker.loadCost(low(x)))x=b1;
                if(maker.loadCost(low(b2))<maker.loadCost(low(y)))y=b2;
            }
            U p=a^x^y;
            maker.place(i,allowed(p)&&maker.price(p)<maker.price(a)?p:a);
        }
        return {maker.g,0};
    }
};
struct Summary{
    LL count=0,relaxed=0,less=0,own=0,both=0,four=0,three=0,old=0,old4=0;
    U signature=0x960ad48de84fb04cULL;
    void measure(const Problem& p,int key,const Spec& s,ostream* dest=nullptr,bool audit=false){
        auto v=p.compose(key,s);auto& g=v.games;auto& f=p.z.x;Pack full=bundle(f,g);
        assert(validPack(full));int kept=0,fromC=0,common=0;
        for(int i=0;i<10;i++){
            kept+=hasTicket(f.second,g[i]);fromC+=hasTicket(p.c,g[i]);
            for(int j=0;j<i;j++)common=max(common,bits(g[i]&g[j]));
            signature=signature*0x983adb681aced38fULL^g[i];
        }
        if(key>0)assert(kept==key%10&&(key>=10||fromC==10-kept));
        assert((common>1)==bool(v.backup));
        int a=single(g),b=area30(full),q=upperArea(full,4),h=upperArea(full,5),e=b-f.firstThird;
        assert(e>0&&e<=a&&a<=1875065&&q<=340500&&h<=7050);
        if(key==-1)assert(a==f.alone&&b==f.combined&&q==f.upper);
        ++count;relaxed+=v.backup;less+=(h<p.baseHigh||common>=4);
        own+=a;both+=b;four+=q;three+=h;old+=f.combined;old4+=f.upper;
        if(dest){
            if(audit){
                assert(census(full)==(Totals{b,q,h}));assert(byEnumeration(g)==a);
                assert(byEnumeration(p.z.base)==f.firstThird);
            }
            emit(*dest,g);emit(*dest,a);emit(*dest,b);emit(*dest,e);emit(*dest,q);emit(*dest,h);emit(*dest,v.backup);
        }
    }
    void show(){cout<<count<<' '<<signature<<' '<<relaxed<<' '<<less<<' '<<own<<' '<<both<<' '<<four<<' '<<three<<' '<<old<<' '<<old4<<endl;}
};
int main(int argc,char**argv){
    setup();
    int idx=string(argv[1])=="screen"?stoi(argv[2]):2;
    auto frames=load(idx);
    vector<Ten> c(frames.size());ifstream in("data/c"+to_string(idx)+".bin",ios::binary);
    assert(in.read((char*)c.data(),sizeof(Ten)*c.size())&&in.peek()==EOF);
    if(idx<2){
        vector<Problem> v;for(int i=0;i<frames.size();i++)v.emplace_back(frames[i],c[i]);
        int key;string spec;
        while(cin>>key>>spec){
            Spec s=parseSpec(spec);Summary u;
            for(auto& p:v)u.measure(p,key,s);
            u.show();
        }
        return 0;
    }
    assert(string(argv[1])=="capture");int key=stoi(argv[2]);Spec s=parseSpec(argv[3]);
    string path=argv[4];assert(!filesystem::exists(path));
    ofstream out(path+".part",ios::binary);assert(out);Summary u;int n=0;
    for(int i=0;i<frames.size();i++){
        bool audit=i==0||i==17400||(i>=2400&&i<17400&&(i-2400)/150==(i%150*37+19)%100);
        Problem p(frames[i],c[i]);u.measure(p,key,s,&out,audit);n+=audit;
    }
    out.close();assert(n==152&&out);filesystem::rename(path+".part",path);
    cout<<n<<" ";u.show();
}
