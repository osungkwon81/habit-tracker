#include "adapt.hpp"
struct Transfer{
    int seen[16]{},u=0;
    double earn[16]{},recent[16]{};
    int arm(Rng& rng,int ban){
        int pos=-1;double best=-1e10;
        for(int k=0;k<16;k++)if(!(ban&(1<<k))){
            double v=(seen[k]?0.5*earn[k]/seen[k]+0.5*recent[k]+0.56*sqrt(log(2+u)/seen[k]):1000.);
            v+=rng.roll(100)/1600.;
            if(v>best){pos=k;best=v;}
        }
        assert(pos>=0);return pos;
    }
    void train(Shift& h){
        auto& p=h.p;auto& rng=p.b.rng;
        int taken=0;auto target=h.refs[4].v;
        vector<array<int,3>> blocks;
        for(int j=0;j<9;j++){
            int k=arm(rng,taken);taken|=1<<k;
            Game start=(k==6||k==14)?h.initial[rng.roll(h.initial.size())]:h.seed(k%8);
            State z(start,h.env);
            int lo=p.todo.size();
            int heat[]={4800,6600,4800,2800,5000,1800,6800,5000};
            int mode[]={0,1,7,4,5,3,2,0};
            if(k<8){
                z.walk(rng,8700,mode[k],target,heat[k],p.todo,false);
                z.walk(rng,2800,0,target,950,p.todo,false);
            }else{
                h.construct(start,k%8,1900,heat[k%8],1);
                z.walk(rng,2200,mode[k%8],target,580,p.todo,true);
            }
            blocks.push_back({k,lo,int(p.todo.size())});
        }
        h.settle(251,9);
        for(auto [k,lo,hi]:blocks){
            double score=0.;
            for(int t=lo;t<hi;t++){
                auto v=p.b.memo.at(sortKey(p.todo[t]));
                if(!ok(v,h.refs[3].v))continue;
                int profit=0;
                for(int a:{0,1,2,3,4,5}){
                    int gain=Shift::benefit(v,target,a)-Shift::benefit(h.seed(a).v,target,a);
                    profit+=clamp(gain,0,1800);
                }
                score=max(score,min(1.0,profit/1200.));
            }
            earn[k]+=score;recent[k]=seen[k]?0.8*recent[k]+0.2*score:score;seen[k]++;
        }
        ++u;
    }
};
int main(int argc,char**argv){
    Next input(argv[1],"NOP");Transfer memory;
    return makeBank(argc,argv,[&](int id,Builder& src,Choices& opt){
        Produce p(src,opt);Shift h(p,input);memory.train(h);
    });
}
