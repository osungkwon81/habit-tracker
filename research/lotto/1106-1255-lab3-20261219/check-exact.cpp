#define main count_upper
#include "upper.cpp"
#undef main
int main(int argc,char**argv){
    tables();
    const long stop=stol(argv[1]);
    assert(time(nullptr)<stop);
    long long checked=0;int batches=0;
    vector<string> tags={"main","prediction"};
    map<string,int> width;
    for(auto tag:tags){
       ifstream x("result/"+tag+".codes");int v;while(x>>v)width[tag]++;
    }
    assert(width["main"]+width["prediction"]==38);
    ofstream audit("result/exhaustive.tsv");assert(audit);
    // Each pass picks a different seed for each round, covering all 100 seed IDs.
    for(int rep=0;rep<5;rep++)for(int row=0;row<150;row++){
        if(time(nullptr)>=stop){cout<<"stopped "<<batches<<" "<<checked<<" "<<time(nullptr)<<endl;return 0;}
        int r=(row*101+rep*23)%150,seed=2101+(r*31+rep*37)%100;
        for(auto tag:tags){
            int n=width[tag];
            auto file="result/"+tag+"/"+to_string(seed);
            ifstream g(file+".decks",ios::binary),area(file+".exact",ios::binary),high(file+".high",ios::binary);
            assert(g&&area&&high);
            g.seekg(sizeof(Ten)*n*r);area.seekg(sizeof(int)*n*r);high.seekg(sizeof(int)*2*n*r);
            for(int i=0;i<n;i++){
                Ten ten;
                int v=0,h[2]{};
                assert(g.read((char*)&ten,sizeof(ten))&&area.read((char*)&v,sizeof(int))&&high.read((char*)h,sizeof(h)));
                auto census=complete(ten);
                assert(census[0]==v&&census[1]==h[0]&&census[2]==h[1]&&census[3]==10);
                checked++;
            }
        }
        audit<<rep<<'\t'<<r+1106<<'\t'<<seed<<'\t'<<checked<<'\t'<<time(nullptr)<<endl;
        if(++batches%30==0)cout<<"ok "<<batches<<' '<<checked<<' '<<time(nullptr)<<endl;
    }
    cout<<"all "<<batches<<' '<<checked<<' '<<time(nullptr)<<endl;
}
