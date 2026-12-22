#include "models.hpp"
int main(int argc,char** argv){
    string work=argv[1];loadModel(work);initBank(work);
    string tag;vector<int> targets,extra;
    for(int j=2;j<argc;j++){
        int code=stoi(argv[j]);
        if(code<0)extra.push_back(-code-1);else targets.push_back(code);
    }
    auto banks=make_unique<Suite>();auto chosen=make_unique<Portfolio>();
    while(cin>>tag){
        ifstream raw(work+"/../raw-"+tag+".dat",ios::binary),ix(work+"/select-"+tag+".part",ios::binary),wide(work+"/wide-"+tag+".bin",ios::binary);
        ofstream out(work+"/screen-detail-"+tag+".bin",ios::binary);
        Input src;M ws[88][10];
        while(raw.read((char*)&src,108452)){
            assert(ix.read((char*)chosen.get(),sizeof(Portfolio))&&wide.read((char*)&ws,sizeof(ws)));
            populate(*banks,src);
            for(int i:targets){
                M t[10];int n=0;for(int j:(*chosen)[i/methods][i%methods])t[n++]=(*banks)[i/methods][j];
                out.write((char*)t,80);
            }
            for(int k:extra)out.write((char*)ws[k],80);
        }
        out.close();assert(out&&raw.eof()&&ix.peek()==EOF&&wide.peek()==EOF);
    }
}
