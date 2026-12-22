#include <algorithm>
#include <array>
#include <cassert>
#include <cstdint>
#include <filesystem>
#include <fstream>
#include <tuple>
#include <vector>
using namespace std;
struct Slot{int a,j,x,y,b;};
struct Rule{int guard,k,r,m;};
bool dominates(Slot p,Slot q){return p.a>=q.a&&p.j>=q.j;}
int main(int argc,char** argv){
    assert(argc==4);vector<Rule> rules;Rule c;
    ifstream spec(argv[1]);
    while(spec>>c.guard>>c.k>>c.r>>c.m)rules.push_back(c);
    int n,k,m=int(rules.size());
    ifstream in(argv[2],ios::binary);
    assert(in.read((char*)&n,4)&&in.read((char*)&k,4)&&k<=320&&m>0);
    assert(!filesystem::exists(argv[3]));
    ofstream out(argv[3],ios::binary);array<int,150> fixed;
    vector<Slot> data(150*k);vector<uint16_t> choose(150*m);
    for(int i=0;i<n;i++){
        assert(in.read((char*)data.data(),150*k*sizeof(Slot))&&in.read((char*)fixed.data(),600));
        vector<int> sumA(m),sumJ(m),active,front;
        int refA=0,refJ=0;
        for(int t=0;t<150;t++){
            int caps[]={81,320,815,3300,10000000};
            Slot* row=&data[t*k];

            refA+=row[4].a;refJ+=row[4].j;
            vector<int> allow;
            for(int h=1;h<k;h++){
                auto p=row[h];
                if(!dominates(p,row[1])||p.x<5)continue;
                int da=p.a-row[4].a,dj=p.j-row[4].j;
                if(min(da,dj)<0&&max(da,dj)<=0)continue;
                allow.push_back(h);
            }
            for(int j=0;j<m;j++){
                auto z=rules[j];
                int kind=z.guard/10,cap=caps[z.guard%10];
                int mina=max(refA-sumA[j],row[4].a-(kind==1?0:cap));
                int minj=max(refJ-sumJ[j],row[4].j-(kind==2?0:cap));
                active.clear();
                int level=-1;
                for(int h:allow){
                    auto p=row[h];
                    if(p.x<z.k||p.a<mina||p.j<minj)continue;
                    int priority=kind==3?int(dominates(p,row[3])):0;
                    if(priority<level)continue;
                    if(priority>level){level=priority;active.clear();}
                    active.push_back(h);
                }
                if(kind==4){
                    front.clear();
                    for(int h:active){
                        auto p=row[h];bool keep=true;
                        for(int l:active){
                            auto q=row[l];
                            if(dominates(q,p)&&(q.a>p.a||q.j>p.j)){keep=false;break;}
                        }
                        if(keep)front.push_back(h);
                    }
                }else front=active;
                assert(!front.empty());
                auto past=[&](int d){return data[(t-d)*k+choose[(t-d)*m+j]];};
                Slot prev=t?past(1):row[4],before=t>1?past(2):prev;
                int ha=0,hj=0,sa=0,sj=0,la=10000000,lj=10000000;
                int count=z.r==4||z.m==16?16:z.m==15?5:z.r==3?3:0;
                for(int d=1;d<=min(t,count);d++){
                    Slot a=past(d);
                    if(d<=3){ha=max(ha,a.a);hj=max(hj,a.j);}
                    if(d<=5){sa+=a.a;sj+=a.j;}
                    la=min(la,a.a);lj=min(lj,a.j);
                }
                int pa=0,pj=0;
                if(t&&z.r==4){
                    int t1=min(t,16);
                    for(int d=1;d<=t1;d++){auto q=past(d);pa+=q.a;pj+=q.j;}
                    pa=max(pa/t1,sumA[j]/t);pj=max(pj/t1,sumJ[j]/t);
                }
                tuple<int,long long,int,int,int> high{-1,0,0,0,0};
                int pick=-1;
                for(int b:front){
                    auto x=row[b];int a=x.a-prev.a,u=x.j-prev.j,f=min(a,u);
                    bool kept=t>1&&prev.a>before.a&&prev.j>before.j&&x.a>before.a&&x.j>before.j;
                    int score=(t&&z.r!=5)?(f>0)+(f>=0):0;
                    if(t){
                        if(z.r==1&&f>=815)score+=3;
                        if(z.r==2&&kept)score+=3;
                        if(z.r==3&&x.a>ha&&x.j>hj)score+=3;
                        if(z.r==4&&f>0&&x.a>pa&&x.j>pj)score++;
                    }
                    long long s=0;
                    switch(z.m){
                        case 1:s=x.x;break;
                        case 2:s=x.y;break;
                        case 3:s=x.b;break;
                        case 4:break;
                        case 5:s=t?f:0;break;
                        case 6:s=min(x.a-row[4].a,x.j-row[4].j);break;
                        case 7:s=kept;break;
                        case 8:s=x.j+x.x*320;break;
                        case 9:s=x.j+x.y*815;break;
                        case 10:s=11*x.b+x.x;break;
                        case 11:s=t&&a>0&&u>fixed[t]-fixed[t-1];break;
                        case 12:s=(t&&fixed[t]<fixed[t-1])?0:x.x;break;
                        case 13:s=4*x.j+x.a;break;
                        case 14:s=(x.a-row[4].a+81LL)*(x.j-row[4].j+81LL);break;
                        case 15:s=t&&x.a*min(t,5)>sa&&x.j*min(t,5)>sj;break;
                        case 16:s=t?min(x.a-la,x.j-lj):0;break;
                        default:assert(false);
                    }
                    auto val=make_tuple(score,s,x.j,x.a,x.x);
                    if(val>high){high=val;pick=b;}
                }
                assert(pick>=1);choose[t*m+j]=pick;
                sumA[j]+=row[pick].a;sumJ[j]+=row[pick].j;
            }
        }
        out.write((char*)choose.data(),choose.size()*2);
    }
    out.close();assert(out);
}
