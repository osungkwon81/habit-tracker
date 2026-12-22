#include "geometry.hpp"
// Exact count of six-number outcomes covered by a set of 10 tickets.
int main(int argc,char**argv){
 tables();
 string prefix=string("result/")+argv[1];
 int a=stoi(argv[2]),b=stoi(argv[3]),step=stoi(argv[4]);
 ifstream ls(prefix+".codes");vector<int> ids;int id;
 while(ls>>id)ids.push_back(id);
 assert(!ids.empty());
 auto stamp=chrono::steady_clock::now();
 long long count=0;
 for(int p=a;p<=b;p+=step){
    string file=prefix+"/"+to_string(p);
    ifstream in(file+".decks",ios::binary);
    assert(in && !filesystem::exists(file+".exact"));
    ofstream out(file+".exact",ios::binary);
    long long other=0;
    for(int t=0;t<150;t++)for(int id:ids){
        Ten g;assert(in.read((char*)&g,sizeof(g)) && valid(g));
        int v=single(g);
        assert(v>=SINGLE&&v<=10*SINGLE);
        if(p==a&&t==0&&(id==0||id==1||id==101||id==1312))assert(v==byEnumeration(g));
        if(id==101||id/100==13)assert(v==1875065);
        if(id==100||id/100==12)assert(v==1873800);
        other+=v;emit(out,v);count++;
    }
    assert(in.peek()==EOF);
    out.close();assert(out);
    cout<<p<<" "<<count<<" "<<time(nullptr)<<" "<<fixed<<setprecision(3)<<chrono::duration<double>(chrono::steady_clock::now()-stamp).count()<<endl;
 }
}
