#include "evolve.hpp"
int main(int argc,char**argv){
    return makeBank(argc,argv,[](int id,Builder& src,Choices& opt){
        Produce p(src,opt);
        if(id==111){evolve(p,9,1200,0);p.finish(259,10);}
        if(id==112){evolve(p,12,3600,2);p.finish(251,12);}
        if(id==113){evolve(p,17,6500,4);p.finish(251,11);}
    });
}
