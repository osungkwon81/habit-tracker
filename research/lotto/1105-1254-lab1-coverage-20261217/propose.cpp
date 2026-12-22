#include "pool.hpp"
int main(int argc,char**argv){
    assert(argc==2);init();
    int p=stoi(argv[1]);auto frozen=fixed(p);
    string tag=to_string(p);
    ofstream picks("chosen/"+tag+".tmp",ios::binary);
    ofstream hashes("chosen/"+tag+".pool",ios::binary);
    ofstream raw("scratch/"+tag+".tmp",ios::binary);
    assert(picks&&raw&&hashes);
    Evolution state;
    for(auto& r:frozen){
        vector<Pool> pools;auto res=generate(r,state,&pools);
        emit(picks,res.out);
        emit(hashes,res.fingerprints);
        for(const auto& v:pools)raw.write((const char*)v.data(),sizeof(U)*L);
    }
    picks.close();raw.close();hashes.close();
    assert(picks&&raw&&hashes);
    filesystem::rename("chosen/"+tag+".tmp","chosen/"+tag+".bin");
}
