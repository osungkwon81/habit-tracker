#include <array>
#include <algorithm>
#include <vector>
#include <fstream>
#include <cassert>
#include <tuple>
#include <iostream>
#include <filesystem>
using namespace std;
struct A{int a,j;};
using LL=long long;
A operator+(A x,A y){return {x.a+y.a,x.j+y.j};}
A operator-(A x,A y){return {x.a-y.a,x.j-y.j};}
A upper(A x,A y){return {max(x.a,y.a),max(x.j,y.j)};}
A lower(A x,A y){return {min(x.a,y.a),min(x.j,y.j)};}
int both(A x){return (x.a>0&&x.j>0)-(x.a<0&&x.j<0);}
int low(A x){return min(x.a,x.j);}
int deficit(A x){return min(0,x.a)+min(0,x.j);}
int trunc0(int x,int step){return clamp(x/step,-4,4);}
struct Rule{int floor,kind,w,b;};
int main(int argc,char** argv){
    ios::sync_with_stdio(false);cin.tie(nullptr);
    assert(argc==3&&!filesystem::exists(argv[2]));
    ifstream file(argv[1]);assert(file);
    ofstream dst(argv[2],ios::binary);assert(dst);
    vector<Rule> params;Rule q;
    while(file>>q.floor>>q.kind>>q.w>>q.b)params.push_back(q);
    int seeds,width;cin>>noskipws;
    assert(cin.read((char*)&seeds,4)&&cin.read((char*)&width,4));
    assert(width>5&&width<256&&params.size());
    const int n=int(params.size());
    vector<A> data(150*width);
    vector<unsigned char> receipt(150*n);
    for(int u=0;u<seeds;u++){
        assert(cin.read((char*)data.data(),data.size()*sizeof(A)));
        vector<A> sums(n),recent(n);
        A pSum{},dSum{};
        for(int t=0;t<150;t++){
            A* now=data.data()+t*width;
            A x=now[1],p=now[2],d=now[3],oldN=now[4],lo=lower(p,d),hi=upper(p,d);
            pSum=pSum+p;dSum=dSum+d;
            int m=6;
            while(m<width&&now[m].a!=now[5].a)m++;
            for(int h=0;h<n;h++){
                auto [guard,kind,w,credit]=params[h];
                auto old=[&](int step){return data[step*width+receipt[step*n+h]];};
                A prev=t?old(t-1):oldN;
                bool chain=t>1&&both(prev-old(t-2))>0;
                A cum=upper(pSum,dSum)-sums[h];
                A avg=t?A{sums[h].a/t,sums[h].j/t}:prev;
                int span=min(t,16);
                A local=t?A{recent[h].a/span,recent[h].j/span}:prev;
                if(kind==7&&t)w=clamp(w+trunc0((cum.j-hi.j)-(cum.a-hi.a),1200)*6,6,120);
                int chosen=-1;tuple<int,LL,int,int,int> best;
                for(int i=5;i<m;i++){
                    A v=now[i];
                    bool pass;
                    switch(guard){
                        case 0:pass=low(v-x)>=0;break;
                        case 1:pass=low(v-oldN)>=0;break;
                        case 2:pass=low(v-p)>=0;break;
                        case 3:pass=low(v-d)>=0;break;
                        case 4:pass=low(v-lo)>=0;break;
                        case 5:pass=low(v-p)>=0||low(v-d)>=0;break;
                        case 6:pass=low(v-lo)>=0;break;
                        case 7:pass=low(v-x)>=0;break;
                        case 8:pass=low(v-d)>=0||low(v-x)>=0;break;
                        default:pass=low(v-lo)>=0||low(v-x)>=0;
                    }
                    if(!pass)continue;
                    A y=v-oldN,delta=v-prev,surplus=v-cum;
                    int sign=both(delta),cont=chain&&low(v-old(t-2))>0;
                    int pressure=0,bonus=0;
                    if(guard==6)pressure=deficit(surplus);
                    if(guard==7)pressure=low(surplus)>=0;
                    if(guard==8)pressure=deficit(surplus)/120;
                    if(guard==9)pressure=low(v-hi)>=0;
                    if(t)switch(kind){
                        case 0:break;
                        case 1:bonus=sign;break;
                        case 2:bonus=sign+cont;break;
                        case 3:bonus=sign+cont-2*(sign<0);break;
                        case 4:bonus=sign+cont+both(v-avg)+both(v-local);break;
                        case 5:bonus=2*sign+cont+trunc0(low(delta),1200);break;
                        case 6:bonus=sign+cont+2*both(v-hi)+both(v-lo);break;
                        case 7:bonus=sign+cont;break;
                        case 8:bonus=(sign>0)+cont+(low(delta)>500)-(sign<0)*(1+(low(delta)<-4000));break;
                        case 9:bonus=sign+cont+2*both(surplus);break;
                        case 10:bonus=sign+cont+trunc0(low(v-avg),1400)+trunc0(low(v-local),1500);break;
                        case 11:bonus=sign+cont+(sign<0?trunc0(low(delta),1800):0)+both(v-local);break;
                        case 12:bonus=sign+cont+both(v-avg)+(low(v-p)>=0)+(low(v-d)>=0);break;
                    }
                    LL val=10LL*y.a+LL(w)*y.j+10LL*credit*bonus;
                    auto rank=make_tuple(pressure,val,low(y),v.j,v.a);
                    if(chosen<0||rank>best){chosen=i;best=rank;}
                }
                assert(chosen>=5);
                receipt[t*n+h]=chosen;
                sums[h]=sums[h]+now[chosen];
                if(t>=16)recent[h]=recent[h]-old(t-16);
                recent[h]=recent[h]+now[chosen];
            }
        }
        dst.write((char*)receipt.data(),receipt.size());
    }
    dst.close();assert(dst&&cin.peek()==EOF);
}
