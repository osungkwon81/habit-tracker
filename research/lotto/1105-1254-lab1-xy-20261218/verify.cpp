#include "study.hpp"
int main(int argc,char**argv){
    tables();ios::sync_with_stdio(false);cin.tie(nullptr);
    assert(argc==2);Data src(argv[1]);int width;
    assert(cin.read((char*)&width,4)&&width>0);
    int count=0;
    for(int t=1105;t<=1254;t++){
        Source s;Baselines r;src.read(s,r,t);
        Exclusion root;root.attach(s.fixed);
        assert(root.exact()==s.base);
        map<Ten,Score> q;
        vector<Game> a(width);assert(cin.read((char*)a.data(),a.size()*sizeof(Game)));
        for(auto w:a){
            Ten k=sortKey(w.g);
            if(auto z=q.find(k);z!=q.end()){assert(z->second.a==w.v.a&&z->second.j==w.v.j);continue;}
            for(int i=0;i<10;i++){
                U x=k[i];assert(bits(x)==6&&x<=FULL);
                for(U v:s.fixed)assert(x!=v);
                if(i)assert(x!=k[i-1]);
            }
            Exclusion check=root;check.attach(k);assert(check.exact()==w.v.j);
            if(t==1105||k==sortKey(r[0].g)){
                Exclusion single;single.attach(k);assert(single.exact()==w.v.a);
            }else assert(linearArea(k)==w.v.a);
            q[k]=w.v;count++;
        }
    }
    assert(cin.peek()==EOF);cout<<count<<endl;
}
