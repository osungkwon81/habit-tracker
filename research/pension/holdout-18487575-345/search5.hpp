#include "distinct.hpp"
struct Trial5 {
    int id=0;Setting p{}; Mark mark;
    Candidate fit{},dev{};
    long long rank=-1000000000000LL,total=rank;
    void print(ostream& f)const{
        f<<id<<" "<<rank<<" "<<total<<" ";fit.print(f);dev.print(f);
        for(auto x:p)f<<x<<" ";
        f<<mark.left<<" "<<mark.right<<"\n";
    }
};
long long merit(const Candidate& c,bool dev){
    const int a[]={51,8,4,2,2,2,111,17,5,2,2,2};
    const int b[]={18,4,1,1,1,1,40,8,3,3,3,3};
    const int *ref=dev?b:a;
    auto v=c.v;
    int bonus=2*v[0]+7*v[1]+4*v[2]+v[6]+18*v[7]+4*v[8]+4*v[11];
    if(goalTrack==0)return bonus;
    if(goalTrack==2){
        int benchmark=dev?15:41;
        return 180*(v[7]-benchmark)-45*c.lost+3*v[6]+5*v[8]-c.changes-5000*c.miss;
    }
    int loss=0;
    int weights[]={3,11,14,15,22,36};
    for(int j=0;j<6;j++)loss+=weights[j]*max(0,ref[j]-v[j]);
    loss+=9*max(0,ref[7]+1-v[7]);
    return bonus-12*loss-3000*c.miss-6*c.lost-3*max(0,ref[6]-v[6]);
}
long long combine(const Trial5& trial){
    return trial.rank+5*merit(trial.dev,true);
}
Setting sample(mt19937_64& g,int n){
    Setting p{};
    for(int j=0;j<4;j++){p[j]=g()%fn;p[4+j]=int(g()%17)-8;}
    p[8]=g()%10;p[9]=goalTrack==2?0:g()%lanes;
    if(goalTrack==2&&p[8]<5)p[8]=5;
    p[10]=g()%29;p[11]=int(g()%17)-6;p[12]=int(g()%23)-7;
    p[13]=int(g()%11)-5;p[14]=int(g()%15)-5;p[15]=g()%4;
    if(n<lanes){p.fill(0);p[9]=goalTrack==2?0:n;p[10]=200;}
    return p;
}
struct Study5{
    History5 data;
    vector<Row> rows;
    string name;
    Study5(bool test):name(tag(goalTrack)+to_string(stage)){
        data.load(test);
        int end=test?345:282;
        rows.resize(end+1);
        History prior{};prior[1]=data.h[1];
        for(int r=2;r<=end;r++){
            rows[r].build(prior,data.frame[r]);
            prior[r]=data.h[r];
        }
    }
    Candidate evaluate(Trial5& trial,int lo,int hi,ostream* out=nullptr){
        Candidate results;int lane=trial.p[9];
        for(int r=lo;r<=hi;r++){
            const auto& menu=rows[r].menu[lane];
            auto b=menu.issue(rows[r].feat,trial.p);
            if(hi==219)trial.mark.push(b);
            const auto& d=data.frame[r];const auto& orig=goalTrack==0?menu.b:(goalTrack==1?d.a:d.prior);
            results.note(data.h[r],b,orig,menu.b);
            if(out){
                assert(d.legal(data.h,b));
                if(goalTrack==2)assert(b[0]==d.prior[0]&&b[1]==d.prior[1]);
                *out<<r;for(int v:b)*out<<' '<<setw(6)<<setfill('0')<<v;*out<<'\n';
            }
        }
        return results;
    }
    void fit(int64_t until){
        auto start=time(nullptr);
        mt19937_64 g(mix64(trialSeed+goalTrack*10007+stage*113));
        int n=0,size=goalTrack==2?1:lanes,capacity=goalTrack==2?96:12;
        vector<vector<Trial5>> best(size);
        Unique sigs;
        ofstream log("progress-"+name+".csv");
        log<<"time,cases,topFit,largestPool"<<endl;
        auto next=start;
        do{
            Trial5 t;t.p=sample(g,n);auto& pool=best[t.p[9]];
            if(n>=512&&!pool.empty()&&g()%100<38){
                const auto& old=pool[g()%pool.size()].p;
                int share=3+g()%10;
                for(int j=0;j<16;j++)if(j!=9&&g()%16<share)t.p[j]=old[j];
            }
            t.id=++n;t.fit=evaluate(t,2,219);
            t.rank=merit(t.fit,false);
            sigs.addMark(t.mark);
            if(pool.size()<(size_t)capacity||pool.back().rank<t.rank){
                bool seen=false;
                for(auto& item:pool)if(item.mark==t.mark){seen=true;break;}
                if(!seen){
                    pool.insert(upper_bound(pool.begin(),pool.end(),t,[](const Trial5& a,const Trial5& b){return a.rank>b.rank;}),t);
                    if(pool.size()>(size_t)capacity)pool.pop_back();
                }
            }
            if((n%512==1)&&time(nullptr)>=next){
                long long peak=-10000000000LL;int used=0;
                for(auto& p:best)if(!p.empty()){peak=max(peak,p.front().rank);used=max(used,int(p.size()));}
                log<<time(nullptr)<<","<<n<<","<<peak<<","<<used<<endl;next=time(nullptr)+90;
            }
        }while(n<4096||(n%128)||time(nullptr)<until);
        int distinct=sigs.finish();
        vector<Trial5> shortlist;
        for(auto& pool:best)for(auto& t:pool){
            t.dev=evaluate(t,220,282);
            t.total=combine(t);shortlist.push_back(t);
        }
        sort(shortlist.begin(),shortlist.end(),[](const Trial5& x,const Trial5& y){
            return make_pair(x.total,-x.id)>make_pair(y.total,-y.id);
        });
        assert(!shortlist.empty());
        ofstream result("selected-"+name+".dat");result<<start<<" "<<time(nullptr)<<" "<<n<<" "<<distinct<<" "<<shortlist.size()<<"\n";
        for(const auto& t:shortlist)t.print(result);
        result.close();assert(result);
        auto& win=shortlist.front();
        ofstream path("dev-"+name+".dat");evaluate(win,2,282,&path);path.close();assert(path);
        cout<<name<<" n="<<n<<" distinct="<<distinct<<" id="<<win.id<<" fit6="<<win.fit.v[7]<<" dev6="<<win.dev.v[7]<<" dev1="<<win.dev.v[11]<<endl;
    }
    void test(){
        Trial5 t;
        ifstream f("selected-"+name+".dat");string line;getline(f,line);
        f>>t.id>>t.rank>>t.total;int dummy;
        for(int j=0;j<32;j++)f>>dummy;for(int& v:t.p)f>>v;
        Mark expected;f>>expected.left>>expected.right;assert(f);
        t.fit=evaluate(t,2,219);t.dev=evaluate(t,220,282);
        assert(t.mark==expected&&merit(t.fit,false)==t.rank&&combine(t)==t.total);
        ofstream out("issued-"+name+".dat");evaluate(t,2,345,&out);out.close();assert(out);
    }
};
int main(int argc,char** argv){
    assert(argc==4);
    stage=stoi(argv[1]);goalTrack=stoi(argv[2]);assert(stage>0&&stage<=10&&goalTrack>=0&&goalTrack<3);
    bool test=string(argv[3])=="test";
    Study5 study(test);
    if(test)study.test();else study.fit(stoll(argv[3]));
}
