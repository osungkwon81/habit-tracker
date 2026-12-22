#include "study.hpp"
int main(int argc,char**argv){
    tables();ios::sync_with_stdio(false);cin.tie(nullptr);
    assert(argc==2);Data src(argv[1]);int width;
    assert(cin.read((char*)&width,4)&&width>0);
    const int seed=stoi(argv[1]);
    const bool independent=(seed<=2110||seed==2171||seed==3001||seed==3010);
    int count=0;
    for(int t=1105;t<=1254;t++){
        Source s;Baselines r;src.read(s,r,t);
        Exclusion root;root.attach(s.fixed);
        if(independent||t==1105)assert(root.exact()==s.base);
        else{Avoid y;int base=0;for(U x:s.fixed){base+=y.gain(x);y.add(x);}assert(base==s.base);}
        map<Ten,Score> q;
        vector<Game> a(width);assert(cin.read((char*)a.data(),a.size()*sizeof(Game)));
        for(auto& w:a){
            Ten k=sortKey(w.g);
            if(auto z=q.find(k);z!=q.end()){assert(z->second.a==w.v.a&&z->second.j==w.v.j);continue;}
            for(int i=0;i<10;i++){
                U x=k[i];assert(bits(x)==6&&x<=FULL);
                for(U v:s.fixed)assert(x!=v);
                if(i)assert(x!=k[i-1]);
            }
            q[k]=w.v;count++;
        }
        Ten prior{};Avoid sets[11]{};sets[0].attach(s.fixed);int sums[11]={s.base};
        for(auto& [k,v]:q){
            if(independent||t==1105){
                Exclusion check=root;check.attach(k);assert(check.exact()==v.j);
            }else{
                bool after=false;
                for(int i=0;i<10;i++){
                    if(k[i]!=prior[i])after=true;
                    if(after){sums[i+1]=sums[i]+sets[i].gain(k[i]);sets[i+1]=sets[i];sets[i+1].add(k[i]);}
                }
                prior=k;assert(sums[10]==v.j);
            }
            if(t==1105||(independent&&k==sortKey(r[0].g))){
                Exclusion single;single.attach(k);assert(single.exact()==v.a);
            }else if(k==sortKey(r[0].g)){
                int total=0;Avoid own;for(U x:k){total+=own.gain(x);own.add(x);}assert(total==v.a);
            }else assert(linearArea(k)==v.a);
        }
    }
    assert(cin.peek()==EOF);cout<<count<<endl;
}
