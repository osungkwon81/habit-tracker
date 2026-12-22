#include <cstdint>
#include <array>
#include <algorithm>
#include <vector>
#include <iostream>
#include <fstream>
#include <cassert>
#include <tuple>
#include <filesystem>
using namespace std;
struct V{int a,j;};
bool covers(V u,V v){return u.a>=v.a&&u.j>=v.j;}
struct Rule{int mask,mode,x,y,method;};
using ll=long long;
int main(int argc,char** argv){
    assert(argc==3);ios::sync_with_stdio(false);cin.tie(nullptr);
    ifstream file(argv[1]);
    vector<Rule> rules;Rule r;
    while(file>>r.mask>>r.mode>>r.x>>r.y>>r.method)rules.push_back(r);
    assert(rules.size()>0&&!filesystem::exists(argv[2]));
    ofstream out(argv[2],ios::binary);int num,m;
    assert(cin.read((char*)&num,4)&&cin.read((char*)&m,4)&&m>0&&m<250);
    int n=rules.size();
    vector<V> data(150*m);
    vector<uint8_t> h(150*n);
    for(int seed=0;seed<num;seed++){
        assert(cin.read((char*)data.data(),data.size()*8));
        vector<V> cum(n),avg(n);
        V gross{};
        for(int t=0;t<150;t++){
            auto cell=[&](int u,int k)->V{return data[u*m+h[u*n+k]];};
            auto here=data.data()+t*m;
            int end=5;
            while(end<m&&here[end].a!=here[4].a)end++;
            V w=here[1],x10=here[2],x1=here[3];
            bool joint=false;
            for(int b=4;b<end;b++){
                assert(covers(here[b],w));
                if(covers(here[b],x1)&&covers(here[b],x10))joint=true;
            }
            for(int k=0;k<n;k++){
                auto rule=rules[k];
                V floor=rule.mask==0?x1:rule.mask==1?w:rule.mask==2?x10:V{x1.a,joint?max(x1.j,x10.j):x1.j};
                V prior=t?cell(t-1,k):x1;
                int selected=-1;
                tuple<int,ll,ll,int,int> high={-1,0,0,0,0};
                for(int j=4;j<end;j++){
                    auto y=here[j];
                    if(!covers(y,floor))continue;
                    ll a=y.a-x1.a,b=y.j-x1.j;
                    int rank=0;
                    ll extra=0;
                    ll main=rule.method==0?rule.x*a+rule.y*b: min(rule.x*a,rule.y*b);
                    if(t){
                        int u=rule.mode;
                        int span=min(t,16);
                        ll diff=min(y.a-prior.a,y.j-prior.j);
                        ll d1=min(ll(t)*y.a-cum[k].a,ll(t)*y.j-cum[k].j);
                        ll d2=min(ll(span)*y.a-avg[k].a,ll(span)*y.j-avg[k].j);
                        if(u==1)rank=(diff>0)+(diff>=0);
                        if(u==2)rank=(d1>0)+(d1>=0);
                        if(u==3)rank=(d2>0)+(d2>=0);
                        if(u==4)rank=(diff>=815)*2+(diff>0)+(diff>=0);
                        if(u==5)extra=min(cum[k].a-gross.a+a,cum[k].j-gross.j+b);
                        if(u==6)extra=min(d1,0LL);
                        if(u==7)extra=min(d2,0LL);
                        if(u==8)rank=(diff>0)+(d1>0)+(d2>0);
                        if(u==9){
                            ll selfgain=cum[k].a-gross.a,jointgain=cum[k].j-gross.j;
                            ll p=max(1LL,min(12LL,6+(selfgain-jointgain)/(220*t)));
                            main=(13-p)*rule.x*a+p*rule.y*b;
                        }
                    }
                    auto u=make_tuple(rank,extra,main,y.j,y.a);
                    if(selected<0||u>high){high=u;selected=j;}
                }
                assert(selected>=4);h[t*n+k]=selected;
                auto now=here[selected];
                if(t>=16){auto q=cell(t-16,k);avg[k].a-=q.a;avg[k].j-=q.j;}
                cum[k].a+=now.a;cum[k].j+=now.j;
                avg[k].a+=now.a;avg[k].j+=now.j;
            }
            gross.a+=x1.a;gross.j+=x1.j;
        }
        out.write((char*)h.data(),h.size());assert(out);
    }
    out.close();assert(cin.peek()==EOF&&out);return 0;
}
