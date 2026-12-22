#include "models.hpp"
int main(int argc,char**argv){
    string work=argv[1];loadModel(work);initBank(work);
    vector<int> codes;
    for(int i=2;i<argc;i++)codes.push_back(stoi(argv[i]));
    string tag;
    auto banks=make_unique<Suite>();auto chosen=make_unique<Portfolio>();
    while(cin>>tag){
        ifstream origin(work+"/../raw-"+tag+".dat",ios::binary);
        ifstream selected(work+"/select-"+tag+".part",ios::binary);
        ofstream file(work+"/screen-"+tag+".bin",ios::binary);
        Input src;
        while(origin.read((char*)&src,108452)){
            assert(selected.read((char*)chosen.get(),sizeof(Portfolio)));
            populate(*banks,src);
            for(auto c:codes){
                int g=c/methods,k=c%methods;
                M ticket[10];int n=0;
                for(int j:(*chosen)[g][k])ticket[n++]=(*banks)[g][j];
                file.write((char*)ticket,sizeof(ticket));
            }
        }
        file.close();assert(file&&selected.peek()==EOF&&origin.eof());
    }
}
