#include "../1105-1254-lab1-coverage-20261217/exact.hpp"
#include <map>
struct Batch{Ten t;int own,joint;};
static_assert(sizeof(Batch)==88);
int main(){
    int n;cin.read((char*)&n,4);assert(n>=6&&n<64);
    array<U,20> fixed;
    vector<Batch> sets(n);vector<int> diff(n*4);
    for(int t=0;t<150;t++){
        assert(cin.read((char*)&fixed,sizeof(fixed))&&cin.read((char*)sets.data(),sizeof(Batch)*n));
        Exclusion reference;reference.attach(sets[0].t);
        auto sorted=sets[0].t;sort(sorted.begin(),sorted.end());
        map<Ten,pair<int,int>> unionCount;
        unionCount[sorted]={sets[0].own,sets[0].joint};
        for(int j=0;j<n;j++){
            auto b=sets[j];sort(b.t.begin(),b.t.end());
            if(!unionCount.count(b.t)){
                Exclusion merged=reference;merged.attach(b.t);
                int own=merged.exact();
                merged.attach(fixed);
                int joint=merged.exact();
                unionCount[b.t]={own,joint};
            }
            auto [own,joint]=unionCount[b.t];
            diff[4*j]=own-sets[0].own;diff[4*j+1]=own-b.own;
            diff[4*j+2]=joint-sets[0].joint;diff[4*j+3]=joint-b.joint;
            for(int k=0;k<2;k++){
                assert(diff[4*j+k+2]>=0&&diff[4*j+k]>=diff[4*j+k+2]);
            }
        }
        cout.write((char*)diff.data(),diff.size()*4);
    }
    assert(cin.peek()==EOF&&cout);
}
