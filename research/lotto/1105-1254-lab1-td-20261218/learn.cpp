#include "mix.hpp"
struct ArmRecord{
    int count[24]{};
    double earn[24]{};
    void observe(int k,double v){count[k]++;earn[k]+=v;}
};
struct Learner{
    ArmRecord global,contexts[4];
    int arm(Rng& rng,int zone,int step,bool use,int recent[]){
        int trial=step%24;
        if(!use||step<24||rng.roll(6)==0){
            while(recent[trial])trial=(trial+1)%24;
            return trial;
        }
        auto& m=contexts[zone];int pick=-1;double best=0;
        for(int j=0;j<24;j++){
            if(recent[j]>=2)continue;
            double r=(m.earn[j]+.4*global.earn[j])/(2+m.count[j]+.4*global.count[j]);
            double score=r+.23*sqrt(log(step+1.)/(1.+m.count[j]))+rng.roll(800)/10000.-recent[j]*.11;
            if(pick<0||score>best){pick=j;best=score;}
        }
        assert(pick>=0);return pick;
    }
};
double price(Score s,Score p,Score d){
    int a=s.a-max(p.a,d.a),j=s.j-max(p.j,d.j);
    return 0.50*clamp((min(a,j)+700.)/1400.,0.,1.)+.25*clamp((a+3*j+450.)/900.,0.,1.)+.25*clamp((a+6*j+900.)/1800.,0.,1.);
}
int main(int argc,char**argv){
    Start file(argv);Learner memory;int step=0;
    bool use=stoi(argv[3])==156;
    argv[3]=const_cast<char*>("155");
    ofstream stats(string(argv[2])+".profile",ios::binary);assert(stats);
    return makeBank(argc,argv,[&](int id,Builder& b,Choices& opt){
        Produce p(b,opt);Shift q(p,file.src);file.get(p);
        auto& r=file.ref;
        auto& rng=p.b.rng;
        int zone=(p.b.d.base>3240000)+2*(r[2].v.a>r[3].v.a);
        int recent[24]{};
        vector<pair<int,vector<Ten>>> explore;
        auto original=rng.s;
        for(int i=0;i<12;i++){
            int k=memory.arm(rng,zone,step++,use,recent);
            U token=original^(0xf5665bb7bb34f609ULL*(1+k+recent[k]*24));
            recent[k]++;
            Rng local{token};
            auto s=k%4<2?r[2+k%4]:q.seed(k%4==2?0:6);
            State z(s,q.env);
            int regimes[]={0,5,1,7,4,0};
            int a=regimes[k/4];
            int temp[]={540,1570,3700,2600,650,1250};
            vector<Ten> v;
            Score goal=(k/4==4?r[2].v:r[3].v);
            if(k>=12)z.walk(local,2950,a,goal,temp[k/4],v,true);
            z.walk(local,5100,a,goal,temp[k/4],v,false);
            if(k/4==5)z.walk(local,3000,1,goal,430,v,false);
            vector<Ten> batch;
            for(int m=max(0,int(v.size())-3);m<int(v.size());m++){
                Ten y=v[m];for(U x:y)p.b.put(x);batch.push_back(y);
            }
            explore.push_back({k,batch});
        }
        rng.s=original^0x55af3dcc3871c7d7ULL;
        fillMix(p.b,1260,1);
        for(auto& w:explore){
            double peak=0;
            for(auto& g:w.second){
                opt.measure(g);
                peak=max(peak,price(p.b.measure(g),r[2].v,r[3].v));
            }
            memory.global.observe(w.first,peak);memory.contexts[zone].observe(w.first,peak);
            stats.put(char(w.first));stats.put(char(lround(250*peak)));
        }
        compareNow(p,r,true,4);
    });
}
