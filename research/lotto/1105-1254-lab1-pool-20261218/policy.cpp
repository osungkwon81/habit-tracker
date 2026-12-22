#include <iostream>
#include <array>
#include <cassert>
#include <vector>
#include <algorithm>
#include <tuple>
#include <cstdint>
#include <fstream>
#include <filesystem>
using namespace std;
struct Areas{int a,j;};
bool ge(Areas a,Areas b){return a.a>=b.a&&a.j>=b.j;}
struct Policy{int kind,time,weight,x,y;};
int main(int argc,char**argv){
    assert(argc==5);
    ifstream in(argv[1],ios::binary),rules(argv[2]);
    assert(in&&rules&&!filesystem::exists(argv[3]));
    bool include=stoi(argv[4])==1;
    ofstream out(argv[3],ios::binary);
    vector<Policy> table;
    Policy p;
    while(rules>>p.kind>>p.time>>p.weight>>p.x>>p.y)table.push_back(p);
    int count=table.size(),n,k;
    assert(in.read((char*)&n,4)&&in.read((char*)&k,4)&&count&&k<640);
    vector<Areas> row(150*k);vector<uint16_t> picks(150*count);
    vector<int> sorted,front;
    for(int i=0;i<n;i++){
        assert(in.read((char*)row.data(),row.size()*8));
        for(int t=0;t<150;t++){
            Areas* now=row.data()+t*k;
            sorted.clear();
            for(int h=include?1:4;h<k;h++)sorted.push_back(h);
            sort(sorted.begin(),sorted.end(),[&](int a,int b){
                return make_tuple(now[a].a,now[a].j,-a)>make_tuple(now[b].a,now[b].j,-b);
            });
            int best=-1;front.clear();
            for(int h:sorted)if(now[h].j>best){best=now[h].j;front.push_back(h);}
            auto v=now[3],m=now[2];bool all=false;
            for(int h:front)if(ge(now[h],v)&&ge(now[h],m))all=true;
            for(int j=0;j<count;j++){
                auto r=table[j];int at=-1;
                auto past=[&](int d){return row[(t-d)*k+picks[(t-d)*count+j]];};
                Areas prev=t?past(1):v,before=t>1?past(2):prev;
                tuple<int,long long,int,int,int> high{-1,0,0,0,0};
                for(int h:front){
                    auto z=now[h];
                    if(r.kind==0&&!ge(z,v))continue;
                    if(r.kind==1&&(!ge(z,v)||(all&&!ge(z,m))))continue;
                    if(r.kind==2&&z.j<v.j)continue;
                    if(r.kind==3&&z.a<v.a)continue;
                    int rise=min(z.a-prev.a,z.j-prev.j);
                    int time=(t&&r.time)?(rise>0)+(rise>=0):0;
                    if(t&&r.time==2&&rise>=815)time+=3;
                    if(r.time==3&&t>=2&&prev.a>before.a&&prev.j>before.j&&z.a>before.a&&z.j>before.j)time+=3;
                    long long a=z.a-v.a,b=z.j-v.j,w=0;
                    if(r.weight==0)w=r.x*a+r.y*b;
                    if(r.weight==1)w=min(r.x*a,r.y*b);
                    if(r.weight==2)w=min(a,(long long)r.x)+r.y*b;
                    if(r.weight==3)w=min(b,(long long)r.x)*r.y+a;
                    auto score=make_tuple(time,w,z.j,z.a,-h);
                    if(score>high){high=score;at=h;}
                }
                assert(at>=0);picks[t*count+j]=at;
            }
        }
        out.write((char*)picks.data(),picks.size()*2);
    }
    out.close();assert(out&&in.peek()==EOF);
}
