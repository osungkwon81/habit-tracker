#pragma once
#include "families.hpp"
struct Next {
    vector<int> widths;
    vector<ifstream> streams;
    ifstream refs;
    Next(string seed,string tags):refs("state/"+seed+".ext",ios::binary){
        assert(refs);
        for(char t:tags){
            streams.emplace_back("runs/"+string(1,t)+"/"+seed+".bin",ios::binary);
            widths.push_back(t=='N'?56:64);assert(streams.back());
        }
    }
    array<Game,8> current{};
    vector<Game> merge(Produce& p){
        assert(refs.read((char*)&current,sizeof(current)));
        for(int j=0;j<4;j++)assert(current[j].g==p.r[j].g);
        vector<Game> bag;
        for(int j=0;j<streams.size();j++){
            auto& f=streams[j];Basis b;assert(f.read((char*)&b,sizeof(b))&&b.count==L);
            int k=-1;
            for(int h=0;h<widths[j];h++){
                Game t;assert(f.read((char*)&t,sizeof(t)));
                if(k==t.v.a)continue;
                if(h==0)k=t.v.a;
                bag.push_back(t);
            }
        }
        sort(bag.begin(),bag.end(),[](const Game& a,const Game& b){
            return make_tuple(a.v.a,a.v.j,a.g)>make_tuple(b.v.a,b.v.j,b.g);
        });
        vector<Game> stops;
        for(auto& w:bag)if(stops.empty()||w.v.j>stops.back().v.j)stops.push_back(w);
        for(auto& v:stops){
            for(U x:v.g)p.b.put(x);p.opt.add(v);
        }
        for(int i=4;i<8;i++){
            for(U x:current[i].g)p.b.put(x);p.opt.add(current[i]);
        }
        return stops;
    }
};
struct Shift{
    Produce& p;Env env;
    vector<Game> initial;
    const array<Game,8>& refs;
    Shift(Produce& producer,Next& inputs):p(producer),env(p.pred),initial(inputs.merge(p)),refs(inputs.current){}
    static int benefit(Score x,Score y,int arm){
        int a=x.a-y.a,j=x.j-y.j;
        switch(arm%10){
            case 0:return a+3*j;
            case 1:return a+2*j;
            case 2:return a+4*j;
            case 3:return a+j+2*min(a,j);
            case 4:return 2*a+5*j;
            case 5:return a+5*min(0,j)+j/4;
            case 6:return a+7*j;
            case 7:return a+j;
            case 8:return 2*j+min(a,0)*3+a/10;
            default:return a+2*j+min(j,0)+min(a,0);
        }
    }
    Game seed(int rule){
        int best=0;
        for(int j=1;j<initial.size();j++)
            if(benefit(initial[j].v,refs[4].v,rule)>benefit(initial[best].v,refs[4].v,rule))best=j;
        return initial[best];
    }
    void construct(const Game& parent,int arm,int rounds,int heat,int dives){
        State x(parent,env);auto& rng=p.b.rng;
        auto target=refs[4].v;
        int best=benefit(x.s,target,arm),reserve=INT32_MIN;Ten peak=x.g,safe=x.g;
        for(int it=0;it<rounds;it++){
            int i=rng.roll(10);U z=x.g[i];
            int a=State::sample(z,rng);U r=z^(1LL<<a);
            x.attach(z,-1);U opt=x.allowed(r);
            if(opt==(1ULL<<a)){x.attach(z,1);continue;}
            auto old=x.estimate(r,a);
            int chosen=a;Score next=x.s;
            int high=INT32_MIN;double u=1.-double(it)/rounds;
            double temp=15+heat*u*u;
            for(U v=opt;v;v&=v-1){
                int b=low(v);
                auto add=x.estimate(r,b);
                Score y{x.s.a+add.a-old.a,x.s.j+add.j-old.j};
                int projected=benefit(y,target,arm);
                int jitter=int(rng.roll(8192))-4096;
                int rank=projected+int(jitter*temp/4096.);
                if(rank>high){high=rank;chosen=b;next=y;}
            }
            x.g[i]=r|(1ULL<<chosen);x.s=next;x.attach(x.g[i],1);
            if(dives&&it%23==9){
                vector<Ten> unused;
                x.walk(rng,7,arm%3==0?0:1,target,int(temp),unused,true);
            }
            int main=benefit(x.s,target,arm);
            if(main>best){peak=x.g;best=main;}
            if(ok(x.s,refs[3].v)){
                int ax=x.s.a-target.a,jx=x.s.j-target.j;
                int score=8*min(ax,jx)+ax+2*jx;
                if(score>reserve){safe=x.g;reserve=score;}
            }
        }
        if(reserve>INT32_MIN)p.todo.push_back(safe);
        p.todo.push_back(peak);p.todo.push_back(x.g);
    }
    void settle(int limit,int tries){
        for(auto& g:p.todo)for(U x:g)p.b.put(x);
        p.finish(limit,tries);
    }
    void direct(int id){
        auto& rng=p.b.rng;
        for(int j=0;j<10;j++){
            Game s=j<5?seed(j):initial[rng.roll(initial.size())];
            if(id==131)construct(s,j,850, (j%3==0?400:j%3==1?2200:5200),0);
            if(id==132)construct(s,j,1650,(j%3==0?3600:j%3==1?800:6400),1);
        }
        settle(251,9);
    }
};
