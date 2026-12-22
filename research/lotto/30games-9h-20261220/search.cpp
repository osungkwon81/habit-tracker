#include "couple.hpp"
struct Meter{
    long long area[3]{},hit[3]{},ranks[5]{},same=0,count=0,high=0,overlap=0,spread=0;
    U signature=14695981039346656037ULL;
    void add(const Pack& g,const Input& x,int pos,const Pack& base){
        assert(validPack(g));int n=area30(g);assert(n>0&&n<=30*SINGLE);
        int k=pos%150/50;area[k]+=n;same+=retained(base,g);
        int best=0;U unionSet=0;
        for(int i=0;i<30;i++){
            U z=g[i];signature=(signature^z)*1099511628211ULL;unionSet|=z;
            int match=bits(z&draws[x.t].win);best=max(match,best);
            if(match>=3){
                int rank=match==6?4:match==5?2+int((z&draws[x.t].bonus)!=0):match-3;
                ranks[rank]++;
            }
            for(int j=0;j<i;j++)overlap+=bits(z&g[j])>=2;
        }
        high+=best>=4;hit[k]+=best>=3;spread+=bits(unionSet);count++;
    }
    void write(){
        cout<<count<<' '<<signature;
        for(auto v:area)cout<<' '<<v;
        for(auto v:hit)cout<<' '<<v;
        for(auto v:ranks)cout<<' '<<v;
        cout<<' '<<high<<' '<<same<<' '<<overlap<<' '<<spread<<endl;
    }
};
int main(int argc,char**argv){
    assert(argc==6);
    loadData();
    int first=stoi(argv[1]),p=stoi(argv[2]),size=stoi(argv[3]);
    auto v=inputs(p,size,first);
    auto x=contexts(first);Spec group=parseSpec(argv[4]);char selector=argv[5][0];
    vector<Pack> b;
    if(selector=='D')for(int i=0;i<(int)v.size();i++)b.push_back(six(v[i],group,x[i%150]));
    string label;
    while(cin>>label){
        auto s=parseSpec(label);Meter m;
        for(int i=0;i<(int)v.size();i++){
            const auto& t=v[i];auto& a=t.a;
            if(selector=='B')m.add(six(t,s,x[i%150]),t,i,a);
            else if(selector=='C')m.add(coordinate(a,10,s,t.seed),t,i,a);
            else if(selector=='D')m.add(coordinate(b[i],5,s,t.seed),t,i,b[i]);
            else if(selector=='A')m.add(a,t,i,a);
            else if(selector=='F')m.add(random30(t.seed),t,i,a);
            else abort();
        }
        m.write();
    }
}
