#include <algorithm>
#include <cassert>
#include <cstdint>
#include <cstdlib>
#include <fstream>
#include <iostream>
#include <tuple>
#include <vector>
#include <filesystem>
using namespace std;
struct Row{int a,j,r,u,c;};
struct Policy{int kind,r,minup,mode;};
bool covers(Row a,Row b){return a.a>=b.a&&a.j>=b.j;}
int main(int argc,char** argv){
    assert(argc==4);
    vector<Policy> rules;Policy p;
    ifstream config(argv[1]);while(config>>p.kind>>p.r>>p.minup>>p.mode)rules.push_back(p);
    int m=rules.size(),n,k;
    ifstream in(argv[2],ios::binary);
    assert(in.read((char*)&n,4)&&in.read((char*)&k,4)&&k<255&&m>0);
    assert(!filesystem::exists(argv[3]));ofstream out(argv[3],ios::binary);
    vector<Row> data(k*150);int fixed[150];vector<uint8_t> choose(150*m);
    for(int i=0;i<n;i++){
        assert(in.read((char*)data.data(),20*k*150)&&in.read((char*)fixed,600));
        for(int t=0;t<150;t++){
            auto row=&data[t*k];int last=-1,prevR=-1;
            vector<int> options,front;
            for(int j=0;j<m;j++){
                auto q=rules[j];
                if(q.kind!=last||q.r!=prevR){
                    last=q.kind;prevR=q.r;front.clear();options.clear();
                    bool doubleGuard=false;
                    for(int b=2;b<k;b++){
                        if(row[b].u<q.r||!covers(row[b],row[3]))continue;
                        if(q.r>=7&&row[b].r<7)continue;
                        if(last==2||last==3){
                            if(!doubleGuard&&covers(row[b],row[4])){
                                doubleGuard=true;options.clear();
                            }
                            if(doubleGuard&&!covers(row[b],row[4]))continue;
                        }
                        options.push_back(b);
                    }
                    // Prune strictly dominated points. Equal area pairs retain the most L72 tickets.
                    for(int b:options){
                        auto& u=row[b];bool ok=true;
                        for(int h:options){
                            if(b==h)continue;
                            auto& v=row[h];
                            if((last&1)&&v.u<u.u)continue;
                            if(!covers(v,u))continue;
                            if(v.a>u.a||v.j>u.j||v.u>u.u||(v.u==u.u&&h<b)){ok=false;break;}
                        }
                        if(ok)front.push_back(b);
                    }
                    assert(front.size());
                }
                auto previous=[&](int h){return data[(t-h)*k+choose[(t-h)*m+j]];};
                Row recent=t?previous(1):row[3],before=t>1?previous(2):recent;
                int ahead=0,lead=0;
                if(q.mode==9||q.mode==10){
                    int days=q.mode==9?3:10;
                    for(int d=1;d<=min(days,t);d++){
                        auto a=previous(d);
                        ahead=max(ahead,a.a);lead=max(lead,a.j);
                    }
                }
                int pick=-1;tuple<int,long long,int,int,int> best;
                for(int b:front){
                    Row v=row[b];
                    int a=v.a-row[3].a,x=v.j-row[3].j;
                    int da=v.a-recent.a,dj=v.j-recent.j;
                    int r=min(da,dj);
                    int prior=q.minup&&t?int(r>=0)+int(r>0)+int(r>=q.minup):0;
                    long long s=0;
                    switch(q.mode){
                        case 1:s=v.u;break;
                        case 2:s=v.j;break;
                        case 3:s=min(a,x);break;
                        case 4:s=t?min(da,dj):0;break;
                        case 5:s=t>1&&recent.a>before.a&&recent.j>before.j&&v.a>before.a&&v.j>before.j;break;
                        case 6:s=(a+81LL)*(x+81LL);break;
                        case 7:s=4*x+a;break;
                        case 8:s=t&&da>0&&dj>fixed[t]-fixed[t-1];break;
                        case 9:case 10:s=t&&v.a>ahead&&v.j>lead;break;
                        case 11:s=t&&fixed[t]>fixed[t-1]?v.a:v.j;break;
                        case 12:s=x+815*v.u+min(a,815);break;
                        default:assert(false);
                    }
                    auto rank=make_tuple(prior,s,v.j,v.a,v.u);
                    if(pick<0||rank>best){pick=b;best=rank;}
                }
                assert(pick>0);choose[t*m+j]=pick;
            }
        }
        out.write((char*)choose.data(),choose.size());
    }
    out.close();assert(out);
    cout<<n<<" "<<k<<" "<<m<<endl;
}
