#include "families.hpp"
int main(int argc,char**argv){
    int kind=stoi(argv[3]);
    Family mix(argv[1],kind==121?"GH":"GHIJ");
    Learning policies;
    return makeBank(argc,argv,[&](int id,Builder& src,Choices& opt){
        Produce p(src,opt);auto front=mix.readGroup();mix.inject(p,front);
        policies.move(p,front,kind);
    });
}
