#pragma once
#include "evolve.hpp"
struct Family{
    vector<ifstream> files;
    vector<int> sizes;
    Family(string p,string tags){
        for(char k:tags){
            files.emplace_back("runs/"+string(1,k)+"/"+p+".bin",ios::binary);
            assert(files.back());
            sizes.push_back(k=='I'||k=='J'||k=='K'||k=='L'||k=='M'?48:k=='H'?40:k=='C'||k=='Y'||k=='B'?24:32);
        }
    }
    vector<Game> readGroup(){
        vector<Game> all;
        for(int i=0;i<files.size();i++){
            auto& in=files[i];Basis m;
            assert(in.read((char*)&m,sizeof(m))&&m.count==L);
            Game h;int first=-1;
            for(int j=0;j<sizes[i];j++){
                assert(in.read((char*)&h,sizeof(h)));
                if(first==h.v.a)continue;
                if(!j)first=h.v.a;
                all.push_back(h);
            }
        }
        stable_sort(all.begin(),all.end(),[](const Game& a,const Game& b){return make_pair(a.v.a,a.v.j)>make_pair(b.v.a,b.v.j);});
        vector<Game> front;
        for(auto& v:all)if(front.empty()||v.v.j>front.back().v.j)front.push_back(v);
        return front;
    }
    void inject(Produce& p,const vector<Game>& front){
        for(auto& v:front){for(U x:v.g)p.b.put(x);p.opt.add(v);}
    }
};
struct Learning{
    static constexpr int n=12;
    int draws[n]{},step=0;
    double total[n]{},recent[n]{};
    int choose(Rng& rng,bool history,int path,int limit){
        if(!history)return path%n;
        if(path<3)return path;
        int best=-1;double v=-1e15;
        for(int i=3;i<n;i++)if(!(limit&(1<<i))){
            double z=draws[i]?total[i]/draws[i]*0.42+recent[i]*0.58+0.56*sqrt(log(step+2.)/draws[i]):1e6;
            z+=rng.roll(1000)/5000.;
            if(z>v){v=z;best=i;}
        }
        assert(best>=0);return best;
    }
    static int merit(Score v,Score b,int m){
        int a=v.a-b.a,j=v.j-b.j;
        if(m==0)return 2*j+a;
        if(m==1)return 4*j+a;
        if(m==2)return a+min(j,0)*4+j/8;
        if(m==3)return 6*min(a,j)+a+j;
        if(m==4)return a+j;
        return 3*j+2*a;
    }
    void move(Produce& p,const vector<Game>& front,int id){
        Env env(p.pred);
        int used=0;
        vector<array<int,3>> endpoints;
        bool train=(id==122);
        auto y=p.r[3].v;
        int armPref[]={0,1,2,4,0,1,2,3,4,1,0,2};
        int armMode[]={0,1,3,2,7,1,3,4,6,5,0,2};
        int heat[]={1200,1550,980,800,3100,3700,2800,1800,4500,690,550,540};
        int k=train?8:n;
        for(int path=0;path<k;path++){
            int arm=choose(p.b.rng,train,path,used);used|=1<<arm;
            int pos=0;
            for(int j=1;j<front.size();j++)if(merit(front[j].v,y,armPref[arm])>merit(front[pos].v,y,armPref[arm]))pos=j;
            Game src=front[pos];
            State z(src,env);int lo=p.todo.size();
            z.walk(p.b.rng,train?5500:3000,armMode[arm],y,heat[arm],p.todo,false);
            endpoints.push_back({arm,lo,int(p.todo.size())});
        }
        for(auto& g:p.todo)for(U x:g)p.b.put(x);
        p.finish(251,12);
        if(train){
            for(auto entry:endpoints){
                auto [arm,lo,hi]=entry;double reward=0;
                for(int j=lo;j<hi;j++){
                    auto v=p.b.memo.at(sortKey(p.todo[j]));
                    if(!ok(v,p.r[1].v))continue;
                    int utility=0;
                    for(int m=0;m<6;m++){
                        int best=INT32_MIN;
                        for(auto& par:front)best=max(best,merit(par.v,y,m));
                        int gain=merit(v,y,m)-best;
                        if(gain>0)utility+=min(3000,gain);
                    }
                    reward=max(reward,min(2.,utility/1800.));
                }
                recent[arm]=draws[arm]?recent[arm]*.8+.2*reward:reward;
                total[arm]+=reward;draws[arm]++;
            }
            ++step;
        }
    }
};
