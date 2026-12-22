#include "../1105-1254-lab1-td-20261218/mix.hpp"
int main(int argc,char**argv){
    
    string name=string("../1105-1254-lab1-td-20261218/runs/Z/")+argv[1]+".bin";
    char* args[]={argv[0],argv[1],name.data()};Start file(args);
    ofstream core(string(argv[2])+".core",ios::binary);assert(core);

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
        
        assert(id==153);emit(core,r);emit(core,p.b.rng.s);
        fillMix(p.b,840,2);
        emit(core,p.b.rng.s);emit(core,p.b.reserved);
        for(auto& x:p.todo)opt.measure(x);
        int n=opt.candidates.size();emit(core,n);
        core.write((char*)opt.candidates.data(),sizeof(Game)*n);
        core.write((char*)p.b.cards.data(),8*p.b.reserved);
        assert(core);
        compareNow(p,r,true,4);
    });
}
