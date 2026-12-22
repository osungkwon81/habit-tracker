#include "engine.hpp"
struct Rule {int group,type,w,h,limit;};
using All=array<Game,244>;
struct CardInfo {
    int a,j,delta,used;
    int feature[14]{};
    CardInfo(const Game& x,const Game& base,const Recent& r){
        a=x.v.a-base.v.a;j=x.v.j-base.v.j;used=10-retain(x.g,base.g);
        int repeated=0,hot=0,pair=0,trips=0,quartets=0,near=0;
        for(U m:x.g){
            repeated+=bits(m&r.past[r.upto]);hot+=r.feature(m,3);pair+=r.feature(m,5);
            for(int i=0;i<100;i++){
               int k=bits(m&r.past[r.upto-i]);trips+=k>=3;quartets+=k>=4;
               if(i<16)near+=k>=3;
            }
        }
        int pos=0;for(int v:{repeated,hot,pair,trips,quartets,near}){feature[++pos]=v;feature[++pos]=-v;}
    }
};
int main(int argc,char**argv){
 assert(argc==4);ios::sync_with_stdio(false);
 ifstream param(argv[1]);vector<Rule> rules;Rule r;
 while(param>>r.group>>r.type>>r.w>>r.h>>r.limit)rules.push_back(r);
 assert(!rules.empty()&&rules.size()<250);
 ifstream source(argv[2],ios::binary);
 assert(!filesystem::exists(argv[3]));ofstream out(argv[3],ios::binary);assert(source&&out);
 Recent past;
 for(int draw=1105;draw<=1254;draw++){
    past.next(draw);
    All data;Basis b;
    assert(source.read((char*)&b,sizeof(b))&&b.count==L);
    assert(source.read((char*)&data,sizeof(data)));
    vector<CardInfo> info;info.reserve(data.size());
    for(auto& g:data)info.emplace_back(g,data[0],past);
    for(auto [group,type,w,h,limit]:rules){
        if(type==0){emit(out,(unsigned char)w);continue;}
        int begin=group<0?0:4+48*group,stop=group<0?244:begin+48;
        int pos=-1;tuple<int,int,int,int,int> best;
        for(int j=begin;j<stop;j++){
            auto& m=info[j];int x=m.a,y=m.j;
            int first=0,second=0,score=10*x+w*y;
            if(type==1){first=x;second=y;}
            if(type==2){first=y;second=x;}
            if(type==3){first=min(x,y);}
            if(type==4){first=min(0,y+limit);second=x;}
            if(type==5){first=min(0,x+limit);second=y;}
            if(type==6){first=min(0,min(x,y)+limit);second=m.feature[h];}
            if(type==7){first=min(limit,m.used);second=score;}
            if(type==8){first=-abs(m.used-limit);}
            if(type==9){first=(x>=0&&y>=0);second=score;}
            if(type==10){first=min(y+limit,0);second=score+50*m.feature[h];}
            auto rank=make_tuple(first,second,score,y,x);
            if(pos<0||rank>best){pos=j;best=rank;}
        }
        assert(pos>=0&&pos<244);emit(out,(unsigned char)pos);
    }
 }
 assert(source.peek()==EOF);out.close();assert(out);
}
