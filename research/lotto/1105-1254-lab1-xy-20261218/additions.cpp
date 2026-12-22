#include "adapt.hpp"
int main(int argc,char**argv){
    Next next(argv[1],"N");
    return makeBank(argc,argv,[&](int id,Builder& src,Choices& opt){
        Produce p(src,opt);Shift s(p,next);s.direct(id);
    });
}
