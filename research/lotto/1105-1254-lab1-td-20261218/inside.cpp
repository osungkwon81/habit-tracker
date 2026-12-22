#include "mix.hpp"
struct SourceFirst{
    Bag& bag;const Set4& r;
    U replace(U m,int count){
        U x=m;
        for(int i=0;i<count;i++)x^=1ULL<<State::sample(x,bag.rng);
        U free=FULL^m;
        for(U p=x;p;p&=p-1)free&=~bag.forbid[low(p)];
        while(bits(x)<6){
            if(!free)return 0;
            int p=State::sample(free,bag.rng);
            x|=1ULL<<p;free&=~(bag.forbid[p]|(1ULL<<p));
        }
        return x;
    }
    void build(int limit,bool local){
        bag.reserved=bag.cards.size();
        auto& gen=bag.rng;
        int target=limit+bag.reserved;
        for(int iter=0;bag.cards.size()<target;iter++){
            assert(iter<100000);
            U mask=0;
            if(!local||iter%4==0)mask=bag.sample(gen.roll(2));
            else{
                U game=r[2+gen.roll(2)].g[gen.roll(10)];
                mask=replace(game,1+gen.roll(3));
            }
            if(mask)bag.put(mask);
        }
        bag.fill(-1);
    }
    void compress(Choices& options){
        set<Ten> swept;
        auto visit=[&](Game g){
            if(swept.emplace(sortKey(g.g)).second)options.scan(g,4);
        };
        for(int u=2;u<=3;u++)visit(r[u]);
        auto rating=[&](Game g,int w){
            int a=g.v.a-max(r[2].v.a,r[3].v.a);
            int j=g.v.j-max(r[2].v.j,r[3].v.j);
            return (10*a+w*j+min(0,min(a,j))*6);
        };
        for(int pass=0;pass<3;pass++){
            for(int w:{30,21,60,34}){
                Game best=r[3];
                for(auto& cand:options.candidates)
                    if(!swept.count(sortKey(cand.g))&&rating(cand,w)>rating(best,w)-((pass==0)?0:50))best=cand;
                visit(best);
            }
        }
    }
};
int main(int argc,char**argv){
    Start src(argv);
    return makeBank(argc,argv,[&](int id,Builder& b,Choices& opt){
        Set4 r;
        assert(src.data.read((char*)&r,sizeof(r)));
        b.start();
        for(int i=2;i<=3;i++){
            for(U x:r[i].g)b.b.put(x);
            opt.add(r[i]);
        }
        assert(src.src.refs.read((char*)&src.src.current,sizeof(src.src.current)));
        Game n=src.src.current[4];
        for(U x:n.g)b.b.put(x);
        opt.add(n);
        SourceFirst run{b.b,r};
        run.build(id==158?740:540,id==158);
        run.compress(opt);
        if(r[2].g!=r[3].g){join(b.b,opt,r[2],r[3]);join(b.b,opt,r[3],r[2]);}
    });
}
