#include "base.hpp"
static Batch priority;
Batch prioritized(int,const Batch& a){
    auto x=a,z=priority;sort(x.begin(),x.end());sort(z.begin(),z.end());assert(x==z);
    return priority;
}
#ifdef FINAL
#include "group6.hpp"
#else
#include "group5.hpp"
#endif
using Path=array<Batch,346>;
struct Shadow{
    Spec c[7];
    Path truth[7];
    Batch next[7]{};
    Counts score[7];
    vector<int> target;
    Shadow(){
#ifdef FINAL
        target={3,6};
#else
        target={0,1,2,3,4,5};
#endif
        for(int i:target){
            if(!i)continue;
            ifstream f("chosen"+to_string(i)+".dat"),data("paths"+to_string(i)+".csv");
            string line;getline(f,line);for(int& k:c[i])f>>k;assert(f);
            getline(data,line);
            for(int j=2;j<=345;j++){
                getline(data,line);auto sep=line.find(',');
                assert(stoi(line.substr(0,sep))==j);
                for(int& v:truth[i][j]){v=stoi(line.substr(sep+1,6));sep+=7;}
            }
        }
    }
    template<class M> Batch issue(int id,int r,const History& history){
        M rule{};
        rule.prepare(history,r,M::useA?next[0]:Batch{});
        rule.begin(c[id]);
        return rule.issue(c[id],keyFor(r,0));
    }
    void offer(int r,const History& history,Batch a,bool real){
        next[0]=a;
        priority=next[3]=issue<Case3>(3,r,history);
#ifdef FINAL
        next[6]=issue<Case6>(6,r,history);
#else
        next[1]=issue<Case1>(1,r,history);
        next[2]=issue<Case2>(2,r,history);
        next[4]=issue<Case4>(4,r,history);
        next[5]=issue<Case5>(5,r,history);
#endif
        if(real)for(int j:target)if(j)assert(truth[j][r]==next[j]);
    }
};
int main(int argc,char** args){
    assert(argc==3);
    Shadow s;
    History init{};ifstream hist("../install-a-345/history.dat"),old("../install-a-345/frozen.dat");
    for(int r=1;r<=345;r++){
        if(r>1){
            Batch a;int n;old>>n;assert(n==r);for(int& v:a)old>>v;
            s.offer(r,init,a,true);
        }
        int r2;hist>>r2>>init[r];assert(r2==r);
    }
    for(int j=283;j<=345;j++)init[j]=0;
    ifstream input(args[1]);assert(input);
    ofstream out(args[2]);
    out<<"block,model,p7,p6,p5,p4,p3,p1,f7,f6,f5,f4,f3,f1\n";
    for(int b=0;b<4096;b++){
        auto h=init;
        for(int i:s.target)s.score[i]=Counts{};
        for(int r=283;r<=345;r++){
            int block,number;Batch x;
            input>>block>>number;assert(block==b&&number==r);
            for(int& v:x)input>>v;
            s.offer(r,h,x,false);
            input>>h[r];assert(input&&h[r]>=0&&h[r]<1000000);
            for(int i:s.target){
                auto batch=s.next[i];
                int pair=max(suffix(batch[0],h[r]),suffix(batch[1],h[r]));
                int full=max(pair,max(suffix(batch[2],h[r]),suffix(batch[3],h[r])));
                s.score[i].add(pair,full);
            }
        }
        for(int i:s.target){out<<b<<','<<i;s.score[i].print(out);out<<'\n';}
    }
    out.close();assert(out);cout<<"past outputs matched, 258048 synthetic draws\n";
}
