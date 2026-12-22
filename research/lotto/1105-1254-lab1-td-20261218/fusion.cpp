#include "frontier.hpp"
struct History{
    int seen[4][12]{};
    double credit[4][12]{};
    int select(Bag& b,int zone,int visit,bool adaptive){
        if(!adaptive||b.rng.roll(5)==0)return visit%12;
        int best=-1;double score=-1;
        for(int i=0;i<12;i++){
            double count=seen[zone][i]+1.;
            double reward=credit[zone][i]/count;
            double u=reward+0.18*sqrt(4./count)+b.rng.roll(100)*.0003;
            if(u>score){best=i;score=u;}
        }
        return best;
    }
};
int main(int argc,char**argv){
    int kind=stoi(argv[3]);
    Parents prior(argv,kind==160?"VWZABD":"VWZABCDEG");
    History prev;
    return makeBank(argc,argv,[&](int id,Builder& b,Choices& opt){
        Produce p(b,opt);Shift q(p,prior.first.src);prior.combine(q);
        auto& r=prior.first.ref;
        auto& rng=p.b.rng;
        Score floor{max(r[2].v.a,r[3].v.a),max(r[2].v.j,r[3].v.j)};
        int zone=(r[3].v.j>r[2].v.j)+2*(p.b.d.base>=3240000);
        vector<pair<int,vector<Ten>>> paths;
        for(int j=0;j<(kind==160?11:6);j++){
            int a=prev.select(p.b,zone,j,kind!=160);
            int weight[]={30,31,26,30,28,36,24,39,30,21,48,63};
            int modes[]={0,7,1,0,5,0,0,1,4,2,5,1};
            auto choice=[&](Score v){
                int va=v.a-floor.a,vj=v.j-floor.j;
                return 10*va+weight[a]*vj+(a==4?20*min(va,vj):0);
            };
            Game start=q.initial.front();
            for(auto v:q.initial)if(choice(v.v)>choice(start.v))start=v;
            State walk(start,q.env);
            vector<Ten> path;
            int mode=modes[a];
            int heat[]={215,340,560,1200,620,380,1500,850,460,340,900,380};
            if(kind==160)walk.walk(rng,7600,mode,floor,heat[a],path,true);
            walk.walk(rng,kind==160?7100:4100,mode,floor,heat[a],path,false);
            vector<Ten> try0;
            for(int k=max(0,int(path.size())-3);k<path.size();k++){
                for(U x:path[k])p.b.put(x);
                try0.push_back(path[k]);
            }
            paths.push_back({a,try0});
        }
        fillMix(p.b,kind==160?535:160,kind==160?0:1);
        for(auto& path:paths){
            int a=path.first;double peak=0;
            for(auto& v:path.second){
                opt.measure(v);
                auto z=p.b.measure(v);
                int x=z.a-floor.a,y=z.j-floor.j;
                peak=max(peak,.6*clamp(.5+(x+3*y)/1800.,0.,1.)+.4*clamp(.5+min(x,y)/1200.,0.,1.));
            }
            ++prev.seen[zone][a];prev.credit[zone][a]+=peak;
        }
        compareNow(p,r,true,3);
        for(int j=0;j<2;j++)opt.scan(q.seed(j),3);
    });
}
