#include <iostream>
#include <fstream>
#include <algorithm>
#include <vector>
#include <tuple>
#include <filesystem>
#include <cassert>
using namespace std;
struct Area{int a,j;};
Area operator+(Area u,Area v){return {u.a+v.a,u.j+v.j};}
Area operator-(Area u,Area v){return {u.a-v.a,u.j-v.j};}
Area high(Area u,Area v){return {max(u.a,v.a),max(u.j,v.j)};}
int gap(Area u){return min(u.a,u.j);}
int direction(Area u){return (u.a>0&&u.j>0)-(u.a<0&&u.j<0);}
struct Setting{int guard,rule,w,reserve,bonus;};
int main(int argc,char**argv){
    ios::sync_with_stdio(false);cin.tie(nullptr);
    int n,width;
    assert(argc==3&&!filesystem::exists(argv[2]));
    assert(cin.read((char*)&n,4)&&cin.read((char*)&width,4));
    vector<Setting> settings;Setting r;
    ifstream f(argv[1]);while(f>>r.guard>>r.rule>>r.w>>r.reserve>>r.bonus)settings.push_back(r);
    int size=settings.size();assert(size>0&&width<256);
    ofstream out(argv[2],ios::binary);assert(out);vector<Area> v(width);
    for(int z=0;z<n;z++){
        vector<unsigned char> ix(size);
        vector<Area> curr(size),prev(size),sums(size);
        Area p{},d{};
        for(int t=0;t<150;t++){
            assert(cin.read((char*)v.data(),width*sizeof(Area)));
            int length=6;while(length<width&&v[length].a!=v[5].a)length++;
            Area reference=high(p,d);
            p=p+v[2];d=d+v[3];
            Area goal=high(p,d);
            Area lo{min(v[2].a,v[3].a),min(v[2].j,v[3].j)};
            for(int h=0;h<size;h++){
                auto [g,k,w,minGain,credit]=settings[h];
                Area margin=sums[h]-reference;
                int bank=gap(margin)-t*minGain;
                int weight=w;
                if(k==1||k==3||k==4||k==6)weight+=clamp((margin.a-margin.j)/600,-15,28);
                int press=clamp(bank/1200,-7,5);
                int limit=credit;
                if(k==0||k==1||k==4)limit=credit*clamp(6+press,1,10)/6;
                bool streak=t>1&&direction(curr[h]-prev[h])>0;
                tuple<int,int,int,int> best;int chosen=-1;
                for(int j=5;j<length;j++){
                    Area x=v[j];
                    if((g==1&&gap(x-v[1])<0)||(g==2&&gap(x-lo)<0)||(g==3&&gap(x-v[4])<0))continue;
                    int sign=t?direction(x-curr[h]):0;
                    int cont=streak&&gap(x-prev[h])>0;
                    int bonus=sign+cont;
                    if(k==2||k==3)bonus+=min(sign,0);
                    if(k==5)bonus=sign+(sign>0&&streak);
                    if(k==6)bonus=sign+2*min(sign,0);
                    Area change=x-v[2];
                    int balance=gap(sums[h]+x-goal)-(t+1)*minGain;
                    int gate=0;
                    int reward=change.a*10+weight*change.j+limit*10*bonus;
                    if(k==2||k==3)reward+=clamp(balance,-3200,0)*10;
                    if(k==4)gate=min(0,balance)/400;
                    if(k==5)gate=balance>=0;
                    if(k==6)reward+=clamp(balance,-5300,1300)*4;
                    auto value=make_tuple(gate,reward,balance,x.j);
                    if(chosen<0||value>best){best=value;chosen=j;}
                }
                assert(chosen>=5);
                prev[h]=curr[h];curr[h]=v[chosen];sums[h]=sums[h]+curr[h];ix[h]=chosen;
            }
            out.write((char*)ix.data(),size);
        }
    }
    assert(cin.peek()==EOF);out.close();assert(out);
}
