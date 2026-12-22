#include <fstream>
#include <iostream>
#include <filesystem>
#include <cassert>
#include <vector>
#include <tuple>
#include <algorithm>
using namespace std;
struct A{int a,j;};
A operator+(A x,A y){return {x.a+y.a,x.j+y.j};}
A operator-(A x,A y){return {x.a-y.a,x.j-y.j};}
A peak(A x,A y){return {max(x.a,y.a),max(x.j,y.j)};}
int gap(A x){return min(x.a,x.j);}
int up(A x){return (x.a>0&&x.j>0)-(x.a<0&&x.j<0);}
struct Rule{int kind,w,bonus,drift;};
int main(int argc,char**argv){
 ios::sync_with_stdio(false);cin.tie(nullptr);
 assert(argc==3&&!filesystem::exists(argv[2]));
 ifstream fp(argv[1]);ofstream dst(argv[2],ios::binary);
 Rule q;vector<Rule> rules;
 while(fp>>q.kind>>q.w>>q.bonus>>q.drift)rules.push_back(q);
 int n,d;assert(cin.read((char*)&n,4)&&cin.read((char*)&d,4)&&d<256);
 vector<A> v(d);int k=rules.size();
 vector<unsigned char> out(k);
 for(int j=0;j<n;j++){
    vector<A> prev(k),sums(k),avg(k);A totalH{},totalB{};
    for(int t=0;t<150;t++){
        assert(cin.read((char*)v.data(),d*sizeof(A)));
        totalH=totalH+v[7];totalB=totalB+v[8];
        A goal=peak(totalH,totalB);int m=10;
        while(m<d&&v[m].a!=v[9].a)m++;
        for(int i=0;i<k;i++){
            auto [kind,w,b,e]=rules[i];
            A need=goal-sums[i];
            A delta=need-v[8];
            if(kind&1)w=clamp(w+(delta.j-delta.a)/120,8,94);
            int at=-1;tuple<int,int,int,int> best;
            for(int h=9;h<m;h++){
                A y=v[h],dif=y-v[8],margin=y-need,step=y-prev[i];
                int s=t?up(step):0;
                int debt=min(margin.a,0)+min(margin.j,0);
                int trend=t?up(y-avg[i]):0;
                int level=0,bonus=b*s;
                if(kind==2||kind==3)bonus=b*(s+min(0,s));
                if(kind==4||kind==5)bonus=b*(s+trend);
                if(kind>=6)level=debt/300;
                if(kind==8||kind==9)bonus=b*(s+min(0,trend));
                int reward=10*dif.a+w*dif.j+10*bonus+e*clamp(debt,-12000,0);
                auto rank=make_tuple(level,reward,gap(margin),y.j);
                if(at<0||rank>best){at=h;best=rank;}
            }
            assert(at>=9);out[i]=at-2;
            prev[i]=v[at];sums[i]=sums[i]+v[at];
            if(!t)avg[i]=v[at];
            else {avg[i].a+=(v[at].a-avg[i].a)/8;avg[i].j+=(v[at].j-avg[i].j)/8;}
        }
        dst.write((char*)out.data(),k);
    }
 }
 assert(cin.peek()==EOF);dst.close();assert(dst);
}
