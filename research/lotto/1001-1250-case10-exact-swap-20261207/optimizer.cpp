#include <algorithm>
#include <array>
#include <cassert>
#include <cstdint>
#include <fstream>
#include <iostream>
#include <sstream>
#include <unordered_map>
#include <vector>

using Mask=uint64_t;
using Set=std::array<Mask,10>;
using Ten=std::array<int,10>;
constexpr int D=8145060, one=194130;
constexpr Mask full=(Mask(1)<<45)-1;
inline int bits(Mask m){return __builtin_popcountll(m);}
int choose[46][7], pairs[7], triples[7][7][7][7];
using Pattern=std::array<int,4>;
std::vector<Pattern> pairPatterns[7];

int tripleCount(const std::array<int,8>& sizes,int cell,int left,int a,int b,int c){
    if(left==0) return a>=3 && b>=3 && c>=3;
    if(cell==0) return a>=3 && b>=3 && c>=3 ? choose[sizes[0]][left] : 0;
    if(a+left<3 || b+left<3 || c+left<3) return 0;
    int n=0;
    for(int k=0;k<=std::min(left,sizes[cell]);++k)
        n+=choose[sizes[cell]][k]*tripleCount(sizes,cell-1,left-k,a+((cell&1)?k:0),
                                                b+((cell&2)?k:0),c+((cell&4)?k:0));
    return n;
}

void tables(){
    for(int n=0;n<=45;++n){
        choose[n][0]=1;
        for(int k=1;k<=std::min(n,6);++k) choose[n][k]=choose[n-1][k]+choose[n-1][k-1];
    }
    for(int s=0;s<=6;++s)
        for(int t=0;t<=s;++t) for(int a=0;a<=6-s;++a) for(int b=0;b<=6-s;++b){
            int o=6-t-a-b;
            if(o<0 || t+a<3 || t+b<3) continue;
            pairs[s]+=choose[s][t]*choose[6-s][a]*choose[6-s][b]*choose[33+s][o];
            pairPatterns[s].push_back({t,a,b,o});
        }
    assert(pairs[0]==400 && pairs[6]==one && choose[45][6]==D);
    for(int a=0;a<=6;++a) for(int b=0;b<=6;++b) for(int c=0;c<=6;++c)
        for(int t=0;t<=std::min({a,b,c});++t){
            std::array<int,8> sizes={27+a+b+c-t,6-a-b+t,6-a-c+t,a-t,6-b-c+t,b-t,c-t,t};
            if(*std::min_element(sizes.begin(),sizes.end())>=0 && a+b+c-t>=3)
                triples[a][b][c][t]=tripleCount(sizes,7,6,0,0,0);
        }
}

void subsets(Mask source,int count,Mask take,std::vector<Mask>& out){
    if(count==0){out.push_back(take);return;}
    while(source){
        Mask bit=source&-source;source^=bit;
        subsets(source,count-1,take|bit,out);
    }
}

struct Cohit{Mask draw; int members;};
struct Layout{
    Set games;
    int covered=10*one;
    Ten unique;
    int shared[10][10]{};
    Mask common[10][10]{};
    std::vector<Cohit> exceptional;

    explicit Layout(const Set& set):games(set){
        unique.fill(one);
        int thirdList[10][10]{};
        for(int i=0;i<10;++i) for(int j=i+1;j<10;++j){
            common[i][j]=set[i]&set[j];
            int s=shared[i][j]=bits(common[i][j]);
            covered-=pairs[s];unique[i]-=pairs[s];unique[j]-=pairs[s];
        }
        for(int i=0;i<10;++i) for(int j=i+1;j<10;++j) for(int k=j+1;k<10;++k){
            int a=shared[i][j], b=shared[i][k], c=shared[j][k], t=bits(common[i][j]&set[k]);
            if(triples[a][b][c][t]==0) continue;
            if(a<=b && a<=c) thirdList[i][j]|=1<<k;
            else if(b<=c) thirdList[i][k]|=1<<j;
            else thirdList[j][k]|=1<<i;
        }
        std::unordered_map<Mask,int> all;
        for(int i=0;i<10;++i) for(int j=i+1;j<10;++j){
            int others=thirdList[i][j];
            if(!others) continue;
            Mask cells[]={common[i][j],set[i]&~set[j],set[j]&~set[i],full&~(set[i]|set[j])};
            std::vector<Mask> options[4][7];
            for(auto p:pairPatterns[shared[i][j]]){
                for(int l=0;l<4;++l) if(options[l][p[l]].empty())
                    subsets(cells[l],p[l],0,options[l][p[l]]);
                for(auto w:options[0][p[0]]) for(auto x:options[1][p[1]])
                    for(auto y:options[2][p[2]]) for(auto z:options[3][p[3]]){
                        Mask draw=w|x|y|z;
                        int hit=0;
                        for(int rest=others;rest;rest&=rest-1){
                            int k=__builtin_ctz(rest);
                            if(bits(draw&set[k])>=3) hit|=1<<k;
                        }
                        if(hit) all[draw]|=hit|(1<<i)|(1<<j);
                    }
            }
        }
        for(auto [draw,hit]:all){
            int h=bits(hit);
            covered+=(h-1)*(h-2)/2;
            for(int rest=hit;rest;rest&=rest-1) unique[__builtin_ctz(rest)]+=h-2;
            exceptional.push_back({draw,hit});
        }
    }
};

struct Move{int bound,slot,index;};
bool priority(const Move& a,const Move& b){
    if(a.bound!=b.bound) return a.bound<b.bound;
    if(a.slot!=b.slot) return a.slot>b.slot;
    return a.index>b.index;
}

Move bestMove(const Layout& current,const std::vector<Mask>& raw){
    std::vector<Move> list;
    Ten overlap;
    for(int x=0;x<int(raw.size());++x){
        Mask g=raw[x];
        int totalPair=0;
        bool selected=false;
        for(int i=0;i<10;++i){
            overlap[i]=bits(g&current.games[i]);
            if(overlap[i]==6){selected=true;break;}
            totalPair+=pairs[overlap[i]];
        }
        if(selected) continue;
        Ten incident{};
        int totalTriple=0;
        for(int i=0;i<10;++i) for(int j=i+1;j<10;++j){
            int a=overlap[i], b=overlap[j], c=current.shared[i][j];
            if(a+b+c<3) continue;
            int t=triples[a][b][c][bits(g&current.common[i][j])];
            totalTriple+=t;incident[i]+=t;incident[j]+=t;
        }
        for(int i=0;i<10;++i){
            int upper=one-current.unique[i]-totalPair+pairs[overlap[i]]+totalTriple-incident[i];
            if(upper>0) list.push_back({upper,i,x});
        }
    }
    std::make_heap(list.begin(),list.end(),priority);
    Move best{0,-1,-1};
    while(!list.empty() && list.front().bound>best.bound){
        std::pop_heap(list.begin(),list.end(),priority);
        auto m=list.back();list.pop_back();
        int delta=m.bound;
        for(auto co:current.exceptional) if(bits(raw[m.index]&co.draw)>=3){
            int h=bits(co.members&~(1<<m.slot));
            delta-=(h-1)*(h-2)/2;
            if(delta<=best.bound) break;
        }
        if(delta>best.bound) best={delta,m.slot,m.index};
    }
    return best;
}

int exhaustive(const Set& games){
    int n=0;
    Mask d=63;
    while(d<=full){
        for(auto game:games) if(bits(game&d)>=3){++n;break;}
        Mask low=d&-d, next=d+low;
        d=next|(((d^next)>>2)/low);
    }
    return n;
}

int main(int argc,char** argv){
    if(argc!=6) return 2;
    tables();
    std::ifstream rawFile(argv[1],std::ios::binary), start(argv[2]);
    int lower=std::stoi(argv[3]),upper=std::stoi(argv[4]);
    std::ofstream out(argv[5]);
    for(int row=0;row<upper;++row){
        int draw;
        Set games;
        if(!(start>>draw)) return 2;
        for(auto& g:games) if(!(start>>g) || bits(g)!=6) return 2;
        if(row<lower) continue;
        std::vector<Mask> raw(12000);
        rawFile.seekg(row*12000*8);
        if(!rawFile.read(reinterpret_cast<char*>(raw.data()),12000*8)) return 2;
        std::ostringstream trace;
        int before=-1,expected=-1,steps=0;
        for(;;){
            Layout layout(games);
            if(before<0) before=layout.covered;
            else assert(expected==layout.covered);
            if((row==0 || row==249) && steps==0) assert(before==exhaustive(games));
            auto move=bestMove(layout,raw);
            if(move.bound==0){
                if(row==0 || row==249) assert(layout.covered==exhaustive(games));
                out<<draw<<' '<<before<<' '<<layout.covered<<' '<<steps;
                for(auto g:games) out<<' '<<g;
                out<<trace.str()<<std::endl;
                break;
            }
            games[move.slot]=raw[move.index];
            trace<<' '<<move.slot<<' '<<move.index<<' '<<move.bound;
            expected=layout.covered+move.bound;
            ++steps;
        }
    }
    out.close();
    return out?0:1;
}
