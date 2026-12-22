#define main primary_program
#include "../1105-1254-lab1-hybrid-20261217/hybrid.cpp"
#undef main
#include "../1105-1254-lab1-hybrid-20261217/scratch/search.inc"
#include "../1105-1254-lab1-hybrid-20261217/scratch/relabel.inc"
struct Input {U seed;array<U,20> anchor;array<Ten,4> gs;array<Score,4> scores;};
static_assert(sizeof(Input)==520);
constexpr int NUM=12;
struct Output {array<Ten,NUM> g;array<Score,NUM> s;array<U,2> fp;};
struct Cross{
    const Input& input;
    Plan& plan;
    Rng rng;
    Pool bank;
    U sf[45]{};
    int freq[45]{};
    void put(U m){
        if(bank.size()<L&&plan.disjoint(m)&&seen.add(m))bank.push_back(m);
    }
    void add(const Ten& t){for(U x:t)put(x);}
    void start(){
        plan.reset();bank.reserve(L);
        for(int j=1;j<=3;j++)add(input.gs[j]);
        for(U g:input.gs[2])for(U m=g;m;m&=m-1){
            int k=low(m);sf[k]|=g;freq[k]++;
        }
    }
    // Replace a ball reused in the F32 portfolio. Keep any two tickets linear.
    Ten lift(int steps,int affinity){
        Ten g=input.gs[3];int current=edges(g);assert(current==32);
        for(int t=0;t<steps;t++){
            int best=INT32_MAX,pos=-1;U repl=0;
            int uses[45]{};
            for(U m:g)for(;m;m&=m-1)uses[low(m)]++;
            for(int j=0;j<10;j++){
                int loss=plan.conflict(g[j]);
                for(U from=g[j];from;from&=from-1){
                    int a=low(from);if(uses[a]<2)continue;
                    U keep=g[j]^(U(1)<<a);
                    for(U to=FULL^g[j];to;to&=to-1){
                        int b=low(to);
                        if(uses[a]-uses[b]!=2)continue;
                        U v=keep|(U(1)<<b);bool ok=true;
                        for(int i=0;i<10;i++)if(i!=j&&bits(v&g[i])>=2){ok=false;break;}
                        if(!ok||!plan.disjoint(v))continue;
                        int price=plan.conflict(v)-loss-affinity*(bits(sf[b]&keep)+freq[b]-freq[a])+rng.roll(51);
                        if(price<best){best=price;pos=j;repl=v;}
                    }
                }
            }
            if(pos<0)break;
            g[pos]=repl;--current;assert(edges(g)==current);
        }
        return g;
    }
    void neighbors(){
        for(int s=2;s<=3;s++)for(U x:input.gs[s])for(U u=x;u;u&=u-1)
            for(U v=FULL^x;v;v&=v-1)put((x^(u&-u))|(v&-v));
        while(bank.size()<9200){
            U a=input.gs[2][rng.roll(10)],b=input.gs[3][rng.roll(10)];
            U pool=a|b,child=0;
            for(int j=0;j<6;j++){
                U y=pool;int r=rng.roll(bits(y));while(r-->0)y&=y-1;
                U ball=y&-y;pool^=ball;child|=ball;
            }
            put(child);
        }
        while(bank.size()<L)put(rng.draw());
    }
    Ten mix(const List& all,int keep,int weight,bool reverse){
        auto& a=input.gs[reverse?2:3];auto& b=input.gs[reverse?3:2];
        Ten best{};int result=INT32_MAX;
        for(int t=0;t<7;t++){
            Ten g=a;rng.shuffle(g);
            int n=keep;
            auto second=b;rng.shuffle(second);
            for(U y:second){
                if(n==10)break;
                bool ok=true;
                for(int j=0;j<n;j++)if(bits(g[j]&y)>=2){ok=false;break;}
                if(ok)g[n++]=y;
            }
            while(n<10){
                int price=INT32_MAX;U picked=0;
                for(auto y:all.v){
                    if(y.price>=price)break;
                    int val=y.price;
                    for(int i=0;i<n;i++){
                        int z=bits(y.m&g[i]);if(z>=2){val=INT32_MAX;break;}
                        val+=3300*weight*z;
                    }
                    if(val<price){price=val;picked=y.m;}
                }
                assert(picked);g[n++]=picked;
            }
            int value=3300*weight*edges(g);
            for(U x:g)value+=plan.conflict(x);
            if(value<result){best=g;result=value;}
        }
        return best;
    }
    void execute(Output& out,ostream& raw){
        start();
        auto& g=out.g;
        g[0]=lift(1,0);g[1]=lift(2,0);g[2]=lift(3,0);g[3]=lift(1,2500);g[4]=lift(2,3400);
        for(int j=0;j<5;j++)add(g[j]);
        // Change labels of F32-derived shapes without changing their own probability.
        PairSearch local{plan,Rng{input.seed^0x93B78A54FC61D7A4ULL}};
        local.setup();
        g[5]=local.improve(g[0]);g[6]=local.improve(g[1]);g[7]=local.improve(g[4]);
        plan.reset();for(U x:bank)assert(seen.add(x));
        add(g[5]);add(g[6]);add(g[7]);
        for(U m:local.pool)put(m);
        neighbors();assert(bank.size()==L);
        List list(bank,plan);
        g[8]=mix(list,8,1,false);
        g[9]=mix(list,6,1,false);
        g[10]=mix(list,4,2,false);
        g[11]=mix(list,5,1,true);
        Exclusion fixed;fixed.attach(input.anchor);
        for(int j=0;j<NUM;j++){
            for(U x:g[j])assert(seen.present(x)&&plan.disjoint(x));
            int area=linearArea(g[j]),whole=0;
            for(int i=1;i<=3;i++)if(g[j]==input.gs[i])whole=input.scores[i].j;
            for(int i=0;i<j;i++)if(g[j]==g[i])whole=out.s[i].j;
            if(!whole){Exclusion unionSet=fixed;unionSet.attach(g[j]);whole=unionSet.exact();}
            out.s[j]={area,whole};
        }
        out.fp=hashCodes(bank);
        raw.write((char*)bank.data(),L*sizeof(U));
    }
};
int main(int argc,char**argv){
    assert(argc==2);tables();string tag=argv[1];int p=stoi(tag);
    string dest="runs/"+tag+".dat",tmp="scratch/"+tag+".tmp";
    assert(!filesystem::exists(dest)&&!filesystem::exists(tmp));
    ifstream in("runs/"+tag+".in",ios::binary);ofstream file(dest,ios::binary),raw(tmp,ios::binary);
    assert(in&&file&&raw);
    for(int r=1105;r<=1254;r++){
        Input input;assert(in.read((char*)&input,sizeof(input)));
        Row row{};row.anchor=input.anchor;row.seed=input.seed;row.r=r;row.p=p;
        assert(row.seed==((0x4449524543543235ULL+U(p)*0x1D2BA63ULL)^(U(r)*1000003ULL)));
        Plan plan(row);Output out{};
        Cross engine{input,plan,Rng{input.seed^0x1E5BAA9301F4DD75ULL}};
        engine.execute(out,raw);emit(file,out);
    }
    file.close();raw.close();assert(raw&&file);
}
