// Fingerprints of the complete ordered issues are merged across blocks without keeping every path.
struct Unique{
    using Key=array<uint64_t,2>;
    vector<Key> block;vector<FILE*> parts;
    static constexpr int cap=2000000;
    Unique(){block.reserve(cap);}
    void flush(){
        sort(block.begin(),block.end());
        auto last=unique(block.begin(),block.end());size_t n=last-block.begin();
        FILE* f=tmpfile();if(!f)throw runtime_error("scratch");
        if(fwrite(block.data(),sizeof(Key),n,f)!=n)throw runtime_error("scratch write");
        rewind(f);parts.push_back(f);block.clear();
    }
    void addMark(const Mark& m){
        block.push_back({m.left,m.right});
        if(block.size()>=cap)flush();
    }
    int finish(){
        if(!block.empty())flush();
        using Entry=pair<Key,int>;
        priority_queue<Entry,vector<Entry>,greater<Entry>> heap;
        auto take=[&](int i){
            Key v;if(fread(&v,sizeof(Key),1,parts[i])==1)heap.emplace(v,i);
            else if(ferror(parts[i]))throw runtime_error("scratch read");
        };
        for(int i=0;i<(int)parts.size();i++)take(i);
        int n=0;Key last{};
        while(!heap.empty()){
            auto item=heap.top();heap.pop();
            n+=!n||last!=item.first;last=item.first;take(item.second);
        }
        for(auto x:parts)fclose(x);
        return n;
    }
};
struct Engine{
    Data data;
    vector<Model> models;
    void setup(int end){
        data.load(end,Model::parent());
        models.resize(end+1);
        History past{};
        past[1]=data.y[1];
        for(int r=2;r<=end;r++){
            models[r].prepare(past,data.rows[r]);past[r]=data.y[r];
        }
    }
    Score run(int id,Params p,int end,ostream *out=nullptr){
        Score t;t.par=p;t.id=id;
        for(int r=2;r<=end;r++){
            Batch b=models[r].pick(p);
            if(out){
                assert(data.rows[r].legal(data.y,b));
                *out<<r;for(auto x:b)*out<<' '<<setw(6)<<setfill('0')<<x;
                *out<<'\n';
            }
            t.m.push(b);
            add(t.s,data.y[r],b);if(r>282)add(t.late,data.y[r],b);
        }
        t.gradeIt();return t;
    }
    void fit(int64_t stop){
        mt19937_64 gen(mix64(rootSeed+phaseId*101+(trained?0:1)));
        vector<Score> elite;
        Unique uniq;
        ofstream progress("progress-"+track+".csv"),top("leaders-"+track+".dat");
        progress<<"time,total,leader,primaryLoss,otherLoss,f6,late6"<<endl;
        int64_t start=time(nullptr),next=start;
        int n=0,passed=0,both=0;
        do{
            Params p=Model::sample(gen,n);
            if(n>500&&gen()%100<62){
                const auto& base=elite[gen()%elite.size()].par;
                const auto& donor=elite[gen()%elite.size()].par;
                int rate=1+gen()%9;
                for(int i=0;i<(int)p.size();i++)if(gen()%16>=rate)p[i]=gen()%6?base[i]:donor[i];
            }
            Score s=run(++n,p,stopRound);
            uniq.addMark(s.m);
            if(!s.value[0]){passed++;both+=!s.value[1];}
            if(elite.size()<96||s<elite.back()){
                bool same=false;
                for(auto& v:elite)if(v.m==s.m){same=true;break;}
                if(!same){
                    if(elite.empty()||s<elite[0]){s.print(top);top.flush();}
                    elite.insert(lower_bound(elite.begin(),elite.end(),s),s);
                    if(elite.size()>96)elite.pop_back();
                }
            }
            if((n%256==1)&&time(nullptr)>=next){
                const auto& b=elite.front();
                progress<<time(nullptr)<<','<<n<<','<<b.id<<','<<-b.value[0]<<','<<-b.value[1]<<','<<b.s[7]<<','<<b.late[7]<<endl;
                next=time(nullptr)+30;
            }
        }while((n%128)||time(nullptr)<stop);
        auto leader=elite[0];int count=uniq.finish();
        ofstream file("locked-"+track+".dat");
        file<<start<<' '<<time(nullptr)<<' '<<n<<' '<<count<<' '<<passed<<' '<<both<<'\n';
        for(const auto& s:elite)s.print(file);
        file.close();assert(file);cout<<track<<" total "<<n<<" unique "<<count<<" best ";leader.print(cout);
    }
    void replay(){
        ifstream f("locked-"+track+".dat");string line;getline(f,line);
        Score best;
        f>>best.id;for(auto& x:best.value)f>>x;
        for(auto& x:best.s)f>>x;for(auto& x:best.late)f>>x;
        for(auto& x:best.par)f>>x;f>>best.m.left>>best.m.right;
        assert(f);
        auto check=run(best.id,best.par,stopRound);
        assert(check.m==best.m&&check.s==best.s&&check.late==best.late);
        ofstream o("issued-"+track+".dat");run(best.id,best.par,345,&o);o.close();assert(o);
    }
};
int main(int argc,char** argv){
    assert(argc>=4);
    phaseId=stoi(argv[1]);trained=string(argv[2])=="T";
    track=string(argv[2])+argv[1];stopRound=trained?282:345;
    Engine study;
    if(string(argv[3])=="replay"){
        study.setup(345);study.replay();
    }else{
        auto limitTime=stoll(argv[3]);assert(time(nullptr)<limitTime);
        study.setup(stopRound);study.fit(limitTime);
    }
}
