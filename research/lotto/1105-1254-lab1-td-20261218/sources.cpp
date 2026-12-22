#include "mix.hpp"
int main(int argc,char**argv){
    Start file(argv);
    return makeBank(argc,argv,[&](int id,Builder& b,Choices& opt){
        Produce p(b,opt);Shift q(p,file.src);file.get(p);
        auto& r=file.ref;
        if(id==150){
            fillMix(p.b,0,0);return;
        }
        bool paired=id==151;
        for(int j=0;j<8;j++){
            auto seed=j<6?r[2+j%2]:q.seed(j-6);
            State st(seed,q.env);
            int modes[]={0,5,7,1,4,2,0,5};
            int mode=modes[j];
            vector<Ten> path;
            if(paired||j<4)st.walk(p.b.rng,2500,mode,r[3-j%2].v,j<4?410:1850,path,true);
            st.walk(p.b.rng,3200,mode,r[3-j%2].v,j<3?600:j<6?1700:4100,path,false);
            for(int k=max(int(path.size())-3,0);k<int(path.size());k++)p.todo.push_back(path[k]);
        }
        install(p);
        if(id==151)fillMix(p.b,350,0);
        if(id==152)fillMix(p.b,650,1);
        if(id==153)fillMix(p.b,840,2);
        compareNow(p,r,true,4);
    });
}
