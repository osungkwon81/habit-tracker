#include <algorithm>
#include <fstream>
#include <vector>
#include <cassert>
#include <cstdint>
#include <tuple>
#include <filesystem>
using namespace std;
struct V{int a,j,k,u,c;};
struct Cfg{int guard,keep,history,big,mode;};
int main(int argc,char** argv){
    assert(argc==4);ifstream params(argv[1]);vector<Cfg> rules;Cfg c;
    while(params>>c.guard>>c.keep>>c.history>>c.big>>c.mode)rules.push_back(c);
    int m=rules.size();
    ifstream input(argv[2],ios::binary);int n,k;
    assert(input.read((char*)&n,4)&&input.read((char*)&k,4)&&k<=255);
    assert(!filesystem::exists(argv[3]));ofstream out(argv[3],ios::binary);
    vector<V> grid(k*150);vector<uint8_t> path(150*m);
    for(int i=0;i<n;i++){
        assert(input.read((char*)grid.data(),k*150*sizeof(V)));input.seekg(600,ios::cur);
        vector<vector<vector<V>>> past(6);
        for(int t=0;t<150;t++){
            auto row=&grid[t*k];
            int last=-1,hist=-1;
            vector<int> top,rate;
            for(int a=0;a<m;a++){
                auto q=rules[a];int set=q.guard*3+q.keep-7;
                auto& mem=past[set];
                if(set!=last){
                    last=set;hist=-1;top.clear();
                    assert((int)mem.size()==t);
                    vector<int> ok;
                    bool strict=false;
                    for(int p=2;p<k;p++){
                        auto u=row[p];
                        if(u.k<7||u.u<q.keep||u.a<row[3].a||u.j<row[3].j)continue;
                        bool more=u.a>=row[4].a&&u.j>=row[4].j;
                        if(q.guard&&more&&!strict){strict=true;ok.clear();}
                        if(strict&&!more)continue;
                        ok.push_back(p);
                    }
                    for(int p:ok){
                        bool found=false;
                        for(int j:ok){
                            if(j==p)continue;
                            auto v=row[j],w=row[p];
                            if(v.a<w.a||v.j<w.j)continue;
                            if(v.a>w.a||v.j>w.j||v.u>w.u||(v.u==w.u&&j<p)){found=true;break;}
                        }
                        if(!found)top.push_back(p);
                    }
                    assert(!top.empty());
                    mem.emplace_back();
                    for(int p:top)mem[t].push_back(row[p]);
                }
                int days=min(t,q.history);
                if(hist!=q.history){
                    rate.assign(k,0);hist=q.history;
                    for(int p:top)for(int b=t-days;b<t;b++){
                        for(auto y:mem[b])if(y.a>row[p].a&&y.j>row[p].j){rate[p]++;break;}
                    }
                }
                int winner=-1;tuple<int,long long,int,int> best;
                for(int p:top){
                    auto u=row[p];
                    int stage=0;long long value=0;
                    if(t){
                        auto prev=grid[(t-1)*k+path[(t-1)*m+a]];
                        int d=min(u.a-prev.a,u.j-prev.j);
                        stage=(d>=0)+(d>0)+(q.big&&d>=815);
                        int weight[]={0,815,3300,10000,30000,3300,10000,3300,10000};
                        value=(4LL*u.j+(q.mode>=7?u.a:0)+(q.mode==5||q.mode==6?3260*u.u:0))*days+4LL*weight[q.mode]*rate[p];
                    }
                    auto score=make_tuple(stage,value,u.j,u.a);
                    if(winner<0||score>best){winner=p;best=score;}
                }
                assert(winner>=2);path[t*m+a]=winner;
            }
        }
        out.write((char*)path.data(),path.size());
    }
    out.close();assert(out);
}
