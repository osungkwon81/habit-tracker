#include "fill.hpp"
int main(int argc,char**argv){
    return makeBank(argc,argv,[](int id,Builder& src,Choices& opt){
        if(id==91)oldY(src.b,src.r);
        else {
            src.start();if(id==92)src.geometric();else src.cyclic(264,11);
        }
        opt.scan(src.r[3],3);opt.scan(src.r[2],3);
        List list(src.b.cards,src.b.plan);
        for(int k:{1,2}){auto a=list.greedy(k);opt.measure(a);opt.measure(list.refine(a,k,0,false));}
    });
}
