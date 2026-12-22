#include "../1105-1254-lab1-td-20261218/frontier.hpp"
int main(int argc,char**argv){
    string name=string("../1105-1254-lab1-td-20261218/runs/T/")+argv[1]+".bin";
    char* args[]={argv[0],argv[1],name.data()};
    Parents prior(args,"GZHD");
    ifstream state(filesystem::path(argv[2]).parent_path().parent_path().parent_path()/"state"/(string(argv[1])+".bin"),ios::binary);
    assert(state);
    int votes[8]{};double credit[8]{};
    return makeBank(argc,argv,[&](int id,Builder& b,Choices& opt){
        Produce p(b,opt);Shift q(p,prior.first.src);prior.combine(q);
        array<Game,7> saved;assert(state.read((char*)&saved,sizeof(saved)));
        for(int a:{5,6}){
            for(U x:saved[a].g)p.b.put(x);
            opt.add(saved[a]);
        }
        auto& rng=p.b.rng;auto r=prior.first.ref;
        int count=(id==170?0:id==171?8:11);
        vector<pair<int,Ten>> trials;
        for(int j=0;j<count;j++){
            int arm=j%8;
            if(id==172&&j>=4&&rng.roll(6)!=0){
                double best=-1;
                for(int i=0;i<8;i++){
                    double gain=(credit[i]+1)/(votes[i]+2)+.9/sqrt(1.+votes[i])+rng.roll(150)/1000.;
                    if(gain>best){arm=i;best=gain;}
                }
            }
            int modes[]={0,5,7,1,4,2,0,5};
            auto seed=arm<4?saved[6-arm%2]:q.seed((arm-4)%4);
            State st(seed,q.env);vector<Ten> path;
            int mode=modes[arm];
            if(arm<4||id==172)st.walk(rng,2500,mode,r[3-arm%2].v,arm<4?410:1850,path,true);
            st.walk(rng,id==171?3200:6500,mode,saved[6].v,arm<3?600:arm<6?1700:4100,path,false);
            for(int h=max(0,int(path.size())-3);h<int(path.size());h++){
                for(U m:path[h])p.b.put(m);
                trials.push_back({arm,path[h]});
            }
        }
        fillMix(p.b,id==172?1250:840,2);
        for(auto& a:trials){
            opt.measure(a.second);auto s=p.b.measure(a.second);
            int u=s.a-saved[6].v.a,v=s.j-saved[6].v.j;
            credit[a.first]+=clamp(.5+(u+3*v)/1600.,0.,1.);
            votes[a.first]++;
        }
        if(id!=170){
            opt.scan(saved[6],4);opt.scan(saved[5],4);
            join(p.b,opt,saved[5],saved[6]);join(p.b,opt,saved[6],saved[5]);
            if(id==172)for(int j:{0,1,2})opt.scan(q.seed(j),4);
        }
    });
}
