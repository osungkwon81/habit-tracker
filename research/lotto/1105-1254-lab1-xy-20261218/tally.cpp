#include <iostream>
#include <fstream>
#include <vector>
#include <cassert>
using namespace std;
using U=uint64_t;
int main(){
    ios::sync_with_stdio(false);cin.tie(nullptr);
    ifstream in("../1105-1254-lab1-coverage-20261217/draws.tsv");assert(in);
    vector<U> cards(12000*150*3);
    cin.read((char*)cards.data(),8*cards.size());long n=cin.gcount()/8/12000/150;
    assert((n==1||n==3)&&cin.gcount()==n*12000*150*8);
    int p=0;
    for(int t=1;t<=1254;t++){
        int k,a;in>>k;assert(t==k);U truth=0;
        for(int j=0;j<6;j++){in>>a;truth|=1ULL<<(a-1);}
        in>>a;U bonus=1ULL<<(a-1);assert(in&&__builtin_popcountll(truth)==6&&!(truth&bonus));
        if(t<1105)continue;
        for(int i=0;i<n;i++){
            int ans[5]{};
            for(int j=0;j<12000;j++){
                U v=cards[p++];int b=__builtin_popcountll(truth&v);
                if(b>=3)ans[b==6?4:b==5?(v&bonus?3:2):b-3]++;
            }
            cout.write((char*)ans,sizeof(ans));
        }
    }
    cout.flush();assert(cout);return 0;
}
