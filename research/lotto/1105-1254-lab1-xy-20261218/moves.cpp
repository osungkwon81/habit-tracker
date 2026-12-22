#include "moves.hpp"
int main(int argc,char**argv){
    return makeBank(argc,argv,[](int id,Builder& src,Choices& opt){
        Produce p(src,opt);
        if(id==101){p.individual(3,2);p.individual(2,2);p.finish(259,9);}
        if(id==102){p.paired(3,true);p.paired(2,true);p.finish(264,14);}
        if(id==103){p.individual(3,1);p.paired(3,false);p.individual(1,2);p.paired(4,true);p.finish(259,12);}
    });
}
