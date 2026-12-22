struct Study{
    const Info& data;
    vector<Model> models;
    string code;
    Study(const Info& d,int end):data(d),code(to_string(identity)){
        History prior{};
        models.resize(end+1);prior[1]=data.history[1];
        for(int r=2;r<=end;r++){
            models[r].prepare(prior,r,Model::useA?data.orig[r]:Batch{});
            prior[r]=data.history[r];
        }
    }
    void fit(int64_t stop){
        assert(stop>time(nullptr));
        unordered_set<Mark,Hash> seen;
        mt19937_64 gen(mix64(seed+identity));
        ofstream log("progress"+code+".csv"),top("leaders"+code+".csv");
        log<<"time,tries,unique,top,score\n"<<time(nullptr)<<",0,0,0,0"<<endl;
        top<<"id,score,f1,f6,f7";for(int j=0;j<16;j++)top<<",arg"<<j;top<<'\n';
        int candidate=0;
        Trial best;
        int64_t next=time(nullptr)+30;
        do{
            Trial v;v.id=++candidate;
            v.config=Model::spec(gen,candidate);
            for(int r=31;r<=282;r++){
                auto& model=models[r];model.begin(v.config);
                for(int s=0;s<train;s++){
                    auto batch=model.issue(v.config,keyFor(r,s));
                    v.evaluate(batch,r,data.history[r]);
                }
            }
            if(seen.insert(v.fingerprint).second&&(!best.id||v.quality()>best.quality())){
                best=v;
                top<<v.id<<','<<get<0>(v.quality())<<','<<v.wins<<','<<v.second<<','<<v.seventh;
                for(int arg:v.config)top<<','<<arg;
                top<<endl;
            }
            if(time(nullptr)>=next){
                log<<time(nullptr)<<','<<candidate<<','<<seen.size()<<','<<best.id<<','<<get<0>(best.quality())<<endl;
                next=time(nullptr)+30;
            }
        }while(time(nullptr)<stop);
        log<<time(nullptr)<<','<<candidate<<','<<seen.size()<<','<<best.id<<','<<get<0>(best.quality())<<endl;
        ofstream lock("chosen"+code+".dat");
        lock<<time(nullptr)<<' '<<best.id<<' '<<candidate<<' '<<seen.size()<<' '<<best.fingerprint.left<<' '<<best.fingerprint.right<<'\n';
        for(int arg:best.config)lock<<arg<<' ';
        lock<<'\n';lock.close();assert(lock);
        cout<<"phase "<<code<<" tried "<<candidate<<" distinct "<<seen.size()<<" selected "<<best.id<<endl;
    }
    void replay(){
        ifstream in("chosen"+code+".dat");int64_t tm;Trial selected;int tried,unique;
        in>>tm>>selected.id>>tried>>unique>>selected.fingerprint.left>>selected.fingerprint.right;
        for(int& arg:selected.config)in>>arg;
        assert(in);const auto &c=selected.config;
        Mark check;
        ofstream out("paths"+code+".csv"),rep("repeats"+code+".csv");
        out<<"round,set1,set2,set3,set4\n";
        rep<<"repeat,period,p7,p6,p5,p4,p3,p1,f7,f6,f5,f4,f3,f1\n";
        vector<array<Counts,8>> results(train+validate);
        for(int r=2;r<=345;r++){
            auto& m=models[r];m.begin(c);
            int y=data.history[r];
            for(int s=0;s<train+validate;s++){
                auto batch=m.issue(c,keyFor(r,s));
                if(s<train&&r>=31&&r<=282)check.push(batch);
                int mask=0;
                for(int v:batch){
                    assert(v>=0&&v<1000000);mask|=1<<(v%10);
                }
                assert(__builtin_popcount(mask)==4);
                if(s==0){
                    out<<r;for(int x:batch)out<<','<<setfill('0')<<setw(6)<<x;out<<'\n';
                }
                int early=max(suffix(batch[0],y),suffix(batch[1],y));
                int full=max(early,max(suffix(batch[2],y),suffix(batch[3],y)));
                auto &bucket=results[s];
                bucket[r<31?0:1+(r-31)/63].add(early,full);
                bucket[6].add(early,full);
                if(r>=31&&r<=282)bucket[7].add(early,full);
            }
        }
        assert(check==selected.fingerprint);
        for(int s=0;s<train+validate;s++)for(int b=0;b<8;b++){
            rep<<s<<','<<b;results[s][b].print(rep);rep<<'\n';
        }
        out.close();rep.close();assert(out&&rep);
    }
};
int main(int argc,char**argv){
    assert(argc==3);identity=stoi(argv[1]);
    if(string(argv[2])=="replay"){
        Info d(false);Study study(d,345);study.replay();
    }else{
        Info d(true);Study study(d,282);study.fit(stoll(argv[2]));
    }
}
