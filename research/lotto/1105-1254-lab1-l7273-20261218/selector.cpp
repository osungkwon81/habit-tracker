#include <algorithm>
#include <array>
#include <cassert>
#include <cstdint>
#include <fstream>
#include <iostream>
#include <vector>
#include <filesystem>
using namespace std;
struct Option{
    int a,j,k,u,both;
};
static_assert(sizeof(Option)==20);
struct Config{int last,level,shape,mode;};
inline bool better(const Option& x,const Option& y){return x.a>=y.a&&x.j>=y.j;}
int main(int argc,char** argv){
    assert(argc==5);
    ifstream rules(argv[1]);vector<Config> config;Config c;
    while(rules>>c.last>>c.level>>c.shape>>c.mode)config.push_back(c);
    assert(config.size()>0);
    int ns,cols;ifstream in(argv[2],ios::binary);
    assert(in.read((char*)&ns,4)&&in.read((char*)&cols,4)&&cols<255);
    assert(!filesystem::exists(argv[3])&&!filesystem::exists(argv[4]));
    ofstream out(argv[3],ios::binary),audit(argv[4],ios::binary);
    vector<Option> grid(cols*150);array<int,150> fixed;
    vector<uint8_t> row(config.size()*150);
    for(int i=0;i<ns;i++){
        assert(in.read((char*)grid.data(),grid.size()*sizeof(Option)));
        assert(in.read((char*)fixed.data(),600));
        for(int t=0;t<150;t++){
            const Option* data=&grid[t*cols];
            int last=-1,level=-1,shape=-1;
            vector<int> good;
            for(int z=0;z<int(config.size());z++){
                auto q=config[z];assert(q.last<=cols);
                if(q.last!=last||q.level!=level||q.shape!=shape){
                    last=q.last;level=q.level;shape=q.shape;
                    bool strict=false;good.clear();
                    for(int k=2;k<last;k++){
                        const Option& p=data[k];
                        if(p.k<7||p.k<(shape<=9?shape:7)||(shape>9&&p.u<(shape==10?7:9)))continue;
                        if(!better(p,data[level==0?2:3]))continue;
                        if(level==2){
                            if(!strict&&better(p,data[4])){good.clear();strict=true;}
                            if(strict&&!better(p,data[4]))continue;
                        }
                        good.push_back(k);
                    }
                    if(good.empty())good.push_back(level==0?2:3);
                }
                int pick=-1,top=-1,topJ=0,topA=0,mode=abs(q.mode);
                long long best=0;
                auto past=[&](int offset)->const Option&{
                    return grid[(t-offset)*cols+row[(t-offset)*config.size()+z]];
                };
                const Option& prev=t?past(1):data[3];
                const Option& back=t>1?past(2):prev;
                int xa=0,xj=0;
                if(mode>=15&&mode<=17){
                    int len=mode==15?3:mode==16?8:20;
                    for(int h=1;h<=min(t,len);h++){xa=max(xa,past(h).a);xj=max(xj,past(h).j);}
                }
                if(mode==23&&t){
                    for(int h=1;h<=min(t,5);h++){xa+=past(h).a;xj+=past(h).j;}
                    xa/=min(t,5);xj/=min(t,5);
                }
                for(int k:good){
                    const Option& p=data[k];
                    int da=p.a-prev.a,dj=p.j-prev.j,d=min(da,dj);
                    int order=t&&q.mode>0?int(d>0)+int(d>=0):0;
                    long long s=0;
                    switch(mode){
                        case 1:s=p.k;break;
                        case 2:s=p.u;break;
                        case 3:break;
                        case 4:s=t?d:0;break;
                        case 5:s=min(p.a-data[3].a,p.j-data[3].j);break;
                        case 6:case 7:case 8:case 9:{
                            constexpr int costs[]={80,320,815,1630};s=p.j+costs[mode-6]*p.u;break;
                        }
                        case 10:case 11:case 12:s=p.j*(mode==10?16:mode==11?4:1)+p.a;break;
                        case 13:case 14:
                            if(t&&d>=815)order=3;
                            if(mode==14)s=p.u;
                            break;
                        case 15:case 16:case 17:s=t&&d>0&&p.a>xa&&p.j>xj;break;
                        case 18:s=p.j+(t?clamp(d,0,815):0);break;
                        case 19:s=t&&fixed[t]>=fixed[t-1]?p.u:0;break;
                        case 20:s=t>=2&&prev.a>back.a&&prev.j>back.j&&p.a>back.a&&p.j>back.j;break;
                        case 21:s=p.both;break;
                        case 22:s=t&&da>0&&dj>fixed[t]-fixed[t-1];break;
                        case 23:s=t&&p.a>max(xa,data[3].a)&&p.j>max(xj,data[3].j);break;
                        case 24:s=p.j+320*p.u+(t?min(da,0):0);break;
                        default:assert(false);
                    }
                    if(order>top||(order==top&&(s>best||(s==best&&(p.j>topJ||(p.j==topJ&&p.a>topA)))))){
                        top=order;best=s;topJ=p.j;topA=p.a;pick=k;
                    }
                }
                assert(pick>=2&&pick<cols);
                row[t*config.size()+z]=pick;
            }
        }
        out.write((char*)row.data(),row.size());
        // Hindsight ceiling only. Never passed to the selector or used to choose a model.
        for(int last:{29,65,97,cols}){
            if(last>cols)continue;
            vector<int> dp(last,-1000),next(last,-1000);
            int possible=0,possible01=0,dom=0,domBoth=0;
            for(int t=0;t<150;t++){
                auto data=&grid[t*cols];fill(next.begin(),next.end(),-1000);
                bool can=false,big=false,any=false,two=false;
                for(int k=2;k<last;k++){
                    const auto& p=data[k];
                    if(p.k<7||!better(p,data[3]))continue;
                    if(p.a>data[3].a&&p.j>data[3].j)any=true;
                    if(p.a>max(data[3].a,data[4].a)&&p.j>max(data[3].j,data[4].j))two=true;
                    if(!t){next[k]=0;continue;}
                    int z=min(p.a-data[3-cols].a,p.j-data[3-cols].j);
                    can|=z>0;big|=z>=815;
                    for(int j=2;j<last;j++)if(dp[j]>=0){
                        const Option& q=data[j-cols];
                        next[k]=max(next[k],dp[j]+int(p.a>q.a&&p.j>q.j));
                    }
                }
                possible+=can;possible01+=big;dom+=any;domBoth+=two;
                dp.swap(next);
            }
            audit<<i<<" "<<last<<" "<<possible<<" "<<possible01<<" "<<dom<<" "<<domBoth<<" "<<*max_element(dp.begin(),dp.end())<<"\n";
        }
    }
    out.close();audit.close();assert(out&&audit);
    cout<<ns<<" "<<cols<<" "<<config.size()<<endl;
}
