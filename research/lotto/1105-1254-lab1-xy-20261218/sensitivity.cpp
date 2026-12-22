#include "../1105-1254-lab1-coverage-20261217/common.hpp"
bool hit(const U* v,int n,U x){
    int m=0;
    for(int i=0;i<n;i++)m=max(m,bits(v[i]&x));
    return m>=3;
}
int main(int argc,char**argv){
    ios::sync_with_stdio(false);cin.tie(nullptr);assert(argc==4);
    int n=stoi(argv[1]),b=stoi(argv[2]),m=stoi(argv[3]);
    assert(n>=4&&n<=12&&b>=0&&m>0);
    constexpr int seeds=71;
    int width=20+10*n;
    vector<U> cards(seeds*width);vector<int> sums(m*2*n);
    for(int t=0;t<150;t++){
        assert(cin.read((char*)cards.data(),8*cards.size()));
        for(int j=0;j<m;j++){
            Rng rng{(0xf210ac4e95de64b9ULL^(U(j+b+1)*0x76ca9e3779b97f4bULL))+(t+1105)*1000003ULL};
            U x=rng.draw();
            int* record=sums.data()+j*2*n;
            for(int k=0;k<seeds;k++){
                const U* a=cards.data()+width*k;
                bool fixed=hit(a,20,x);
                for(int l=0;l<n;l++){
                    bool own=hit(a+20+l*10,10,x);
                    record[2*l]+=own;record[2*l+1]+=fixed||own;
                }
            }
        }
        if(t==49||t==99||t==149){
            cout.write((char*)sums.data(),sums.size()*4);
            fill(sums.begin(),sums.end(),0);
        }
    }
    cout.flush();assert(cin.peek()==EOF&&cout);
}
