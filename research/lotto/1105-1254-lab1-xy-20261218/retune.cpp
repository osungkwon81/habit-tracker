#include "adapt.hpp"
int main(int argc,char**argv){
    Next src(argv[1],"NOPQRS");
    return makeBank(argc,argv,[&](int id,Builder& build,Choices& opt){
        Produce p(build,opt);Shift search(p,src);
        auto goal=search.refs[4].v;
        // Retain original efficient points; generate only a few local alternatives for the reserved region.
        for(int j=0;j<12;j++){
            auto& rng=p.b.rng;
            auto seed=j<8?search.seed(j):search.initial[rng.roll(search.initial.size())];
            State z(seed,search.env);
            int modes[]={0,1,1,0,7,0,3,5,7,0,6,2};
            int type=modes[j];
            vector<Ten> trail;
            if(j%2==0)z.walk(rng,2300,type,goal,510,trail,true);
            z.walk(rng,3700,type,goal,(j%3==0?1500:j%3==1?3100:540),trail,false);
            z.walk(rng,1200,0,goal,470,trail,false);
            for(int i=int(trail.size())-2;i<int(trail.size());i++)if(i>=0)p.todo.push_back(trail[i]);
        }
        for(auto& g:p.todo)for(U m:g)p.b.put(m);
        build.cyclic(259,14);
        for(auto& g:p.todo)opt.measure(g);
        set<Ten> advanced;
        for(int m:{0,1,2,3,7}){
            auto a=search.seed(m);
            if(advanced.emplace(sortKey(a.g)).second)opt.scan(a,4);
        }
        for(int j:{4,5,6,7})if(advanced.emplace(sortKey(search.refs[j].g)).second)opt.scan(search.refs[j],3);
    });
}
