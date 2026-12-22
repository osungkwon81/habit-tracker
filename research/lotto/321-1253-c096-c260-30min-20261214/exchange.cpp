#include "blend.hpp"
struct Novel{
    Ten t;
    int fair;
    int scenario;
};
struct Exchange {
    const Engine& e;
    int units=pairs[1]-pairs[0];
    Novel best,mc1,mc2;
    int floorHigh,floorLow;
    std::array<int,10> slots{};
    int kk=0,lim=0,checks=0,caps=0;
    int tested=0;
    Ten base,trial;
    int total;
    int index[N],freq[N],size=0;
    bool active[N]{};
    int shared[N],invalid[N];
    Exchange(const Engine& engine,Ten initial,int fair):e(engine){
        assert(e.bounded(initial,0)==fair);
        floorHigh=fair;floorLow=e.in.coverage;
        best=mc1=mc2={initial,fair,score(initial)};
        if(score(e.c260)>mc2.scenario)mc2={e.c260,floorLow,score(e.c260)};
    }
    int score(const Ten& x)const{return 2*e.simulated(x,0)+e.simulated(x,1);}
    void consider(){
        ++tested;
        int f=e.bounded(trial,floorLow);
        if(f<floorLow)return;
        Novel alt{trial,f,score(trial)};
        if(f>best.fair || (f==best.fair && alt.scenario>best.scenario))best=alt;
        if(f>=floorHigh && (alt.scenario>mc1.scenario||(alt.scenario==mc1.scenario&&f>mc1.fair)))mc1=alt;
        if(alt.scenario>mc2.scenario||(alt.scenario==mc2.scenario&&f>mc2.fair))mc2=alt;
    }
    void add(int position,int first,int budget){
        int rest=kk-position;
        if(first+rest>size || budget<0)return;
        int left=size-rest;
        for(int j=first;j<=left;j++){
            if(budget<rest*freq[j])break;
            if(++checks>lim)return;
            int x=index[j],remain=budget-freq[j];
            bool safe=true;
            for(int t=0;t<position;t++){
                int s=e.overlap[x][trial[slots[t]]];
                if(s>1){safe=false;break;}
                remain-=s;
            }
            if(!safe||remain<0)continue;
            trial[slots[position]]=x;
            if(rest==1)consider();
            else add(position+1,j+1,remain);
        }
    }
    void chooseSlots(int depth,int lower){
        if(checks>lim)return;
        if(depth<kk){
            for(int i=lower;i<=10-kk+depth;i++){
                slots[depth]=i;chooseSlots(depth+1,i+1);
                if(checks>lim)return;
            }
            return;
        }
        int allowance=0;
        for(int i=0;i<kk;i++){
            int v=base[slots[i]];
            allowance+=shared[v]-e.cost[v][v];
            for(int j=0;j<i;j++)allowance-=e.cost[v][base[slots[j]]];
        }
        allowance=allowance/units;
        int count[9]{},start[9]{};
        int bucket[N];
        const int upper=std::min(allowance,10-kk);
        for(int i=0;i<N;i++){
            int repeated=invalid[i];
            int val=shared[i];
            for(int k=0;k<kk;k++){
                int u=base[slots[k]];
                repeated-=int(e.overlap[u][i]>=2);
                val-=e.cost[u][i];
            }
            if(!active[i] && !repeated && val<=units*upper){
                int b=val/units;bucket[i]=b;count[b]++;
            }else bucket[i]=-1;
        }
        size=0;
        for(int k=0;k<=upper;k++){start[k]=size;size+=count[k];}
        if(size<kk)return;
        for(int i=0;i<N;i++){
            int k=bucket[i];if(k<0)continue;
            int j=start[k]++;index[j]=i;freq[j]=k;
        }
        trial=base;
        add(0,0,allowance);
    }
    void sweep(int num){
        kk=num;
        lim=num==2?30000:num==3?75000:220000;
        checks=0;
        base=best.t;
        std::fill_n(active,N,false);std::fill_n(shared,N,0);std::fill_n(invalid,N,0);
        for(int i:base){
            active[i]=true;
            for(int j=0;j<N;j++){shared[j]+=e.cost[i][j];invalid[j]+=e.overlap[i][j]>=2;}
        }
        chooseSlots(0,0);
        if(checks>lim)++caps;
    }
    void save(std::ofstream& stream,const Novel& y){
        Output rec;
        std::copy_n(y.t.begin(),10,rec.pick);
        rec.covered=y.fair;
        for(int j=0;j<4;j++)rec.simulated[j]=e.simulated(y.t,j==3?8:j);
        stream.write(reinterpret_cast<char*>(&rec),sizeof(rec));
    }
    void run(std::ofstream& stream){
        for(int k=2;k<=4;k++){
            sweep(k);save(stream,best);
        }
        save(stream,mc1);save(stream,mc2);
        stream.write(reinterpret_cast<char*>(&tested),sizeof(tested));
        stream.write(reinterpret_cast<char*>(&caps),sizeof(caps));
    }
};
int main(int argc,char** argv){
    if(argc!=6)return 2;
    tables();
    std::ifstream inp(argv[1],std::ios::binary),chosen(argv[2],std::ios::binary);
    std::ofstream result(argv[3],std::ios::binary);
    int a=std::stoi(argv[4]),b=std::stoi(argv[5]);
    inp.seekg(a*sizeof(Input));chosen.seekg(a*sizeof(Output));
    for(int r=a;r<b;++r){
        Input row;Output lead;
        inp.read(reinterpret_cast<char*>(&row),sizeof(row));
        chosen.read(reinterpret_cast<char*>(&lead),sizeof(lead));
        assert(inp&&chosen);
        Ten initial;std::copy_n(lead.pick,10,initial.begin());
        Engine en(row);
        assert(en.simulated(initial,0)==lead.simulated[0]);
        Exchange search(en,initial,lead.covered);
        search.run(result);
    }
    result.close();return result?0:4;
}
