#include "models.hpp"
int main(int argc,char**argv){
    string work=argv[1],tag;
    loadModel(work);initBank(work);
    auto suite=make_unique<Suite>();auto chosen=make_unique<Portfolio>();
    array<Ten,2051> original;
    while(cin>>tag){
        ifstream raw(work+"/../raw-"+tag+".dat",ios::binary),index(work+"/../ix-"+tag+".dat",ios::binary);
        ifstream ix(work+"/select-"+tag+".part",ios::binary),spread(work+"/wide-"+tag+".bin",ios::binary);
        ofstream tickets(work+"/screen-review-"+tag+".bin",ios::binary);
        Input src;M ws[88][10];
        while(raw.read((char*)&src,108452)){
            assert(ix.read((char*)chosen.get(),sizeof(Portfolio))&&spread.read((char*)ws,sizeof(ws))&&index.read((char*)&original,sizeof(original)));
            populate(*suite,src);
            auto emit=[&](const Bank& bank,const Ten& line){
                M v[10];int n=0;
                for(int id:line)v[n++]=bank[id];
                tickets.write((char*)v,sizeof(v));
            };
            for(int i:{21*64+1*8+2,29*64+3*8+4,23*64+3*8})emit(src.pool,original[i]);
            emit((*suite)[5],(*chosen)[5][8]);
            emit((*suite)[10],(*chosen)[10][1]);
            tickets.write((char*)ws[7*8+2],80);
        }
        tickets.close();assert(tickets&&raw.eof()&&ix.peek()==EOF&&spread.peek()==EOF&&index.peek()==EOF);
    }
}
