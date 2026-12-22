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
using ll=long long;
struct Area {int a,j;};
struct Rule {int guard,weight,type,credit;};
inline bool safe(Area x,Area f){return x.a>=f.a&&x.j>=f.j;}
inline int gap(Area x,Area f){return min(x.a-f.a,x.j-f.j);}
inline int sign(Area x,Area f){return (x.a>f.a&&x.j>f.j)-(x.a<f.a&&x.j<f.j);}
int main(int argc,char**argv){
    ios::sync_with_stdio(false);cin.tie(nullptr);
    assert(argc==3&&!filesystem::exists(argv[2]));ifstream in(argv[1]);ofstream out(argv[2],ios::binary);
    int qty,width;assert(in&&out&&cin.read((char*)&qty,4)&&cin.read((char*)&width,4)&&width>8);
    Rule k;vector<Rule> rules;while(in>>k.guard>>k.weight>>k.type>>k.credit)rules.push_back(k);
    int n=rules.size();assert(n&&width<256);
    vector<Area> records(150*width);
    vector<uint8_t> results(150*n);
    for(int j=0;j<qty;j++){
        assert(cin.read((char*)records.data(),records.size()*sizeof(Area)));
        vector<Area> cum(n),small(n);vector<int> diff(n,0);Area ref{};
        for(int t=0;t<150;t++){
            auto now=&records[t*width];int m=9;
            while(m<width&&now[m].a!=now[8].a)m++;
            auto old=[&](int h,int b){return records[h*width+results[h*n+b]];};
            for(int b=0;b<n;b++){
                auto r=rules[b];
                auto floor=now[r.guard];
                auto prev=t?old(t-1,b):now[4];int w=r.weight;
                if(r.type==7&&t)w=clamp(w+(cum[b].a-ref.a-cum[b].j+ref.j)/(90*t),2,82);
                tuple<ll,int,int,int> top;int selected=-1;
                for(int h=8;h<m;h++){
                    Area v=now[h];if(!safe(v,floor))continue;
                    int a=v.a-now[4].a,c=v.j-now[4].j;
                    int bonus=0;
                    if(t){
                        int rise=sign(v,prev),shortfall=gap(v,prev);
                        int span=min(t,16);
                        int cumgap=min(t*v.a-cum[b].a,t*v.j-cum[b].j);
                        int lastgap=min(span*v.a-small[b].a,span*v.j-small[b].j);
                        switch(r.type){
                            case 0:bonus=0;break;
                            case 1:bonus=rise;break;
                            case 2:bonus=rise-(rise<0)*2;break;
                            case 3:bonus=rise+(rise>0)*2;break;
                            case 4:bonus=2*rise+(cumgap>0)+(lastgap>0);break;
                            case 5:bonus=rise+(shortfall>=815)-(max(v.a-prev.a,v.j-prev.j)<=-815);break;
                            case 6:bonus=rise+(t>1&&sign(prev,old(t-2,b))>0&&gap(v,old(t-2,b))>0);break;
                            case 7:bonus=rise;break;
                            case 8:bonus=rise+max(-4,min(4,diff[b]/3))*(rise<0?1:0);break;
                            case 9:bonus=rise+((v.a>prev.a&&v.j>prev.j&&lastgap>0)?1:0)-(cumgap<0&&lastgap<0&&rise<0);break;
                            case 10:bonus=rise+(cumgap>0)-(max(t*v.a-cum[b].a,t*v.j-cum[b].j)<0);break;
                            case 11:bonus=rise+max(-3,min(0,shortfall/1000))*(rise<0);break;
                        }
                    }
                    ll utility=10LL*a+w*c+10LL*r.credit*bonus;
                    if(r.type==8&&t&&diff[b]>0&&sign(v,prev)<0)utility-=10LL*r.credit*max(-4,min(4,diff[b]/3));
                    auto v0=make_tuple(utility,min(a,c),v.j,v.a);
                    if(selected<0||v0>top){selected=h;top=v0;}
                }
                assert(selected>=8);results[t*n+b]=selected;
                Area x=now[selected];cum[b].a+=x.a;cum[b].j+=x.j;
                if(t>=16){auto earlier=old(t-16,b);small[b].a-=earlier.a;small[b].j-=earlier.j;}
                if(t)diff[b]+=sign(x,prev)-sign(now[4],records[(t-1)*width+4]);
                small[b].a+=x.a;small[b].j+=x.j;
            }
            ref.a+=now[4].a;ref.j+=now[4].j;
        }
        out.write((char*)results.data(),results.size());assert(out);
    }
    out.close();assert(cin.peek()==EOF&&out);
}
