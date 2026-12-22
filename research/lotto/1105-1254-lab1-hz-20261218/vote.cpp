#include <iostream>
#include <fstream>
#include <algorithm>
#include <vector>
#include <cassert>
#include <tuple>
#include <filesystem>
using namespace std;
struct A{int a,j;};
A operator+(A x,A y){return {x.a+y.a,x.j+y.j};}
A operator-(A x,A y){return {x.a-y.a,x.j-y.j};}
A peak(A x,A y){return {max(x.a,y.a),max(x.j,y.j)};}
int gap(A v){return min(v.a,v.j);}
int up(A v){return (v.a>0&&v.j>0)-(v.a<0&&v.j<0);}
struct Rule{int guard,m,w,b,c;};
int main(int argc,char**argv){
    ios::sync_with_stdio(false);cin.tie(nullptr);
    assert(argc==3&&!filesystem::exists(argv[2]));
    ifstream fp(argv[1]);ofstream dst(argv[2],ios::binary);Rule r;vector<Rule> rules;
    while(fp>>r.guard>>r.m>>r.w>>r.b>>r.c)rules.push_back(r);
    int n,d;assert(cin.read((char*)&n,4)&&cin.read((char*)&d,4)&&d<256);
    int k=rules.size();vector<A> v(d);
    vector<unsigned char> out(k);
    for(int a=0;a<n;a++){
        vector<A> sums(k),prev(k),older(k);A totalG{},totalH{};
        for(int t=0;t<150;t++){
            assert(cin.read((char*)v.data(),d*sizeof(A)));
            unsigned char group[298];assert(cin.read((char*)group,298));
            int votes[256]{},popular=1;
            for(auto z:group){assert(z>=7&&z<d);popular=max(popular,++votes[z]);}
            A x=v[1],g=v[5],h=v[6],lo={min(g.a,h.a),min(g.j,h.j)};
            A prior=peak(totalG,totalH);totalG=totalG+g;totalH=totalH+h;
            A goal=peak(totalG,totalH);
            int len=8;while(len<d&&v[len].a!=v[7].a)len++;
            for(int i=0;i<k;i++){
                auto [guard,m,w,b,c]=rules[i];
                A surplus=sums[i]-prior;
                int wallet=gap(surplus);
                if(m==2||m==5||m==7)w=clamp(w+(surplus.a-surplus.j)/600,10,92);
                if(m==3||m==7)b=b*clamp(4+wallet/1500,1,9)/4;
                int at=-1;tuple<int,int,int,int,int> best;
                for(int l=7;l<len;l++){
                    A y=v[l];int diffH=gap(y-h),diffG=gap(y-g);
                    if(guard==0&&gap(y-x)<0)continue;
                    if(guard==1&&gap(y-x)<0&&gap(y-v[3])<0)continue;
                    if(guard==2&&gap(y-lo)<0)continue;
                    if(guard==3&&max(diffG,diffH)<0)continue;
                    if(guard==4&&diffH<0)continue;
                    A rem=sums[i]+y-goal;
                    int level=gap(rem);
                    int sign=t?up(y-prev[i]):0;
                    int streak=t>1&&up(prev[i]-older[i])>0&&gap(y-older[i])>0;
                    int pressure=0,extra=0;
                    if(guard==1)pressure=(min(0,rem.a)+min(0,rem.j))/120;
                    if(m==1||m==5)extra=streak+min(0,sign);
                    if(m==4)pressure+=(level>=0);
                    if(m==6)extra=(diffH>=0)+(diffG>=0);
                    if(m==7)extra=min(0,sign);
                    A delta=y-h;
                    int val=delta.a*10+w*delta.j+10*b*(sign+extra)+10*c*votes[l]/popular;
                    if(m==2||m==5)val+=6*clamp(level,-3600,0);
                    if(m==7)val+=10*clamp(level,-3000,300);
                    auto rank=make_tuple(pressure,val,level,y.j,y.a);
                    if(at<0||rank>best){at=l;best=rank;}
                }
                assert(at>=7);out[i]=at;older[i]=prev[i];prev[i]=v[at];sums[i]=sums[i]+v[at];
            }
            dst.write((char*)out.data(),k);
        }
    }
    assert(cin.peek()==EOF);dst.close();assert(dst);
}
