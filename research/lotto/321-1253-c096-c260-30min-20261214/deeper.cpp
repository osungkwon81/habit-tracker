#include "blend.hpp"
struct V {
    Mask w[5]{};
    void add(int i){w[i/64]|=Mask(1)<<(i%64);}
    void erase(int i){w[i/64]&=~(Mask(1)<<(i%64));}
    void without(const V& o){for(int i=0;i<5;i++)w[i]&=~o.w[i];}
    int count()const{return bits(w[0])+bits(w[1])+bits(w[2])+bits(w[3])+bits(w[4]);}
    int together(const V& a)const{
        return bits(w[0]&a.w[0])+bits(w[1]&a.w[1])+bits(w[2]&a.w[2])+bits(w[3]&a.w[3])+bits(w[4]&a.w[4]);
    }
};
struct Fit{Ten y;int area,weight;};
struct Rare{
    const Engine& e;
    Fit best,model;
    Ten curr{};
    V has[45],ban[N],all;
    int supply[45]{},ranked[45],rarity[N]{};
    int budget,visits=0,total=0,leaves=0,limit=0,mode=0;
    int goal;
    Rare(const Engine& src,const Output& first,const Output& guarded):e(src){
        std::copy_n(first.pick,10,best.y.begin());best.area=first.covered;best.weight=score(best.y);
        std::copy_n(guarded.pick,10,model.y.begin());model.area=guarded.covered;model.weight=score(model.y);
        if(best.weight>model.weight)model=best;
        for(int i=0;i<N;i++){
            all.add(i);
            for(int b:e.balls[i]){has[b].add(i);supply[b]++;}
            for(int j=0;j<N;j++)if(e.overlap[i][j]>1)ban[i].add(j);
        }
        for(int i=0;i<N;i++)for(int b:e.balls[i])rarity[i]+=3000/supply[b];
        std::iota(ranked,ranked+45,0);
        std::stable_sort(ranked,ranked+45,[this](int a,int b){return supply[a]<supply[b];});
    }
    int score(const Ten& t)const{return 2*e.simulated(t,0)+e.simulated(t,1);}
    void accept(){
        ++leaves;
        int f=e.bounded(curr,e.in.coverage);
        if(f<e.in.coverage)return;
        Fit a{curr,f,score(curr)};
        if(a.area>best.area || (a.area==best.area&&a.weight>best.weight))best=a;
        if(a.weight>model.weight || (a.weight==model.weight&&a.area>model.area))model=a;
    }
    void dfs(V avail,Mask used,Mask twice,Mask skip,int debt,int depth,Bitmap captured){
        if(++visits>budget)return;
        const int left=10-depth;
        int have=bits(used);
        if(have+6*left<goal+debt)return;
        if(!left){accept();return;}
        if(avail.count()<left)return;
        int lost=bits(skip)+debt;
        int which=-1,lowest=N+1;
        for(int a=0;a<45;a++){
            int b=ranked[a];
            Mask flag=Mask(1)<<b;
            if((used|skip)&flag)continue;
            int cnt=avail.together(has[b]);
            if(!cnt){
                skip|=flag;
                if(++lost>45-goal)return;
            }else if(cnt<lowest){lowest=cnt;which=b;}
        }
        if(which<0 || have+6*left<goal)return;
        int maxShared=have+left*6-goal-debt;
        struct Branch{int x,key;};Branch choices[N];int n=0;
        for(int k=0;k<5;k++){
            Mask viable=avail.w[k]&has[which].w[k];
            for(Mask v=viable;v;v&=v-1){
                int i=64*k+__builtin_ctzll(v);
                Mask g=e.in.game[i];
                int common=bits(used&g);
                int charge=bits(g&twice);
                if(common+charge>maxShared || lost+charge>45-goal)continue;
                int extra=Engine::gain(e.won[0][i],captured);
                int key=rarity[i]+(mode==0?5:21)*extra-(mode==0?370:250)*(common+charge);
                choices[n++]={i,key};
            }
        }
        std::sort(choices,choices+n,[](const Branch& a,const Branch& b){return a.key==b.key?a.x<b.x:a.key>b.key;});
        for(int j=0;j<n;j++){
            int i=choices[j].x;
            avail.erase(i);
            V after=avail;after.without(ban[i]);
            Mask m=e.in.game[i];
            int addDebt=bits(m&twice);
            Mask doubled=twice|(m&used);
            Mask block=lost+addDebt>=45-goal?doubled:(m&twice);
            for(Mask u=block;u;u&=u-1)after.without(has[__builtin_ctzll(u)]);
            Bitmap newCap=captured;Engine::add(newCap,e.won[0][i]);
            curr[depth]=i;
            dfs(after,used|m,doubled,skip,debt+addDebt,depth+1,newCap);
            if(visits>=budget || leaves>=limit)return;
        }
        if(lost<45-goal){
            avail.without(has[which]);
            dfs(avail,used,twice,skip|(Mask(1)<<which),debt,depth,captured);
        }
    }
    void find(){
        for(int target=45;target>=40;target--){
            int estimate=10*one-45*pairs[0]-(60-target)*(pairs[1]-pairs[0])+20*64;
            if(estimate<e.in.coverage)break;
            goal=target;mode=target>=44?0:1;
            budget=target==45?8000:target==44?32000:target==43?30000:18000;
            visits=0;limit=leaves+85;
            dfs(all,0,0,0,0,0,Bitmap{});
            total+=visits;
            if(leaves>180)break;
        }
        assert(e.bounded(best.y,0)==best.area && e.bounded(model.y,0)==model.area);
    }
    void emit(std::ofstream& out,const Fit& a){
        Output rec;
        std::copy_n(a.y.begin(),10,rec.pick);rec.covered=a.area;
        for(int j=0;j<4;j++)rec.simulated[j]=e.simulated(a.y,j==3?8:j);
        out.write(reinterpret_cast<char*>(&rec),sizeof(rec));
    }
};
int main(int argc,char** argv){
    if(argc!=6)return 2;
    tables();
    std::ifstream inp(argv[1],std::ios::binary),prior(argv[2],std::ios::binary);
    std::ofstream out(argv[3],std::ios::binary);
    int a=std::stoi(argv[4]),b=std::stoi(argv[5]);
    inp.seekg(a*sizeof(Input));prior.seekg(a*2*sizeof(Output));
    for(int r=a;r<b;r++){
        Input record;Output x[2];
        inp.read(reinterpret_cast<char*>(&record),sizeof(record));
        prior.read(reinterpret_cast<char*>(x),sizeof(x));assert(inp&&prior);
        Engine e(record);
        Rare search(e,x[0],x[1]);search.find();
        search.emit(out,search.best);search.emit(out,search.model);
        out.write(reinterpret_cast<char*>(&search.total),4);
        out.write(reinterpret_cast<char*>(&search.leaves),4);
    }
    out.close();return out?0:9;
}
