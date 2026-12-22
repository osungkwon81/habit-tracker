#include "families.hpp"
int main(int argc,char**argv){
    int kind=stoi(argv[3]);
    Family mix(argv[1],kind==123?"GHI":kind==124?"GHIJ":"YBCDEFGHIJKLM");
    vector<int> policy(5);int total=0;
    return makeBank(argc,argv,[&](int id,Builder& src,Choices& opt){
        Produce p(src,opt);auto front=mix.readGroup();mix.inject(p,front);
        auto y=p.r[3].v;
        if(id==124){
            // Seek new attainments along the frontier by choosing a different shared-ball profile.
            Env env(p.pred);
            for(int path=0;path<10;path++){
                int start=(int(front.size())-1)*path/9;
                Game origin=front[start];
                int num=path%3==0?1:0;
                State z(origin,env);
                int modes[]={1,0,2,6,7,4,0,2,3,0};
                z.walk(p.b.rng,2200,modes[path],y,1100,p.todo,true);
                z.walk(p.b.rng,num?3900:2600,modes[9-path],y,1400,p.todo,false);
            }
            for(auto& g:p.todo)for(U x:g)p.b.put(x);
            p.finish(251,9);return;
        }
        // Repack only the distinct options and spread the rest before selecting anew.
        src.cyclic(264,id==123?15:22);
        if(id==123){
            opt.scan(p.r[3],4);opt.scan(p.r[2],4);
            opt.scan(front[0],2);opt.scan(front.back(),2);
        }else{
            int pos=0;for(int i=1;i<5;i++)if(policy[i]>policy[pos])pos=i;
            auto pick=[&](int m){
                int k=0;for(int i=1;i<front.size();i++)if(Learning::merit(front[i].v,y,m)>Learning::merit(front[k].v,y,m))k=i;
                return k;
            };
            set<int> fixed{0,int(front.size()-1),pick(pos),pick(0),pick(2),pick(3)};
            for(auto k:fixed)opt.scan(front[k],3);
            for(int i=0;i<5;i++){
                auto chosen=front[pick(i)].v;
                int score=min(chosen.a-y.a,chosen.j-y.j);
                policy[i]+=score;
            }
            total++;
        }
    });
}
