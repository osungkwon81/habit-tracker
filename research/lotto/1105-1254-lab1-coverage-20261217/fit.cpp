#include "common.hpp"
#include "exact.hpp"
struct Fit{
    const Row& row;
    inline int loss(U m)const{int x=0;for(U a:row.anchor)x+=cost[bits(a&m)]-400;return x;}
    void refine(Ten& curr,Rng& rng,int &value){
        // Track ticket indices using each number so that a proposed
        // exchange only reevaluates the tickets that would change.
        int who[45]{},v[10]{};
        value=0;
        for(int j=0;j<10;j++){
            value+=v[j]=loss(curr[j]);
            for(U m=curr[j];m;m&=m-1)who[low(m)]|=1<<j;
        }
        for(int t=0;t<48;t++){
            int a=rng.roll(45),b=rng.roll(45);
            int mask=who[a]^who[b];
            if(!mask)continue;
            int delta=0,upd[10]{};
            U toggle=(U(1)<<a)|(U(1)<<b);
            for(int w=mask;w;w&=w-1){
                int i=low(w);upd[i]=loss(curr[i]^toggle);delta+=upd[i]-v[i];
            }
            if(delta>=0)continue;
            for(int w=mask;w;w&=w-1){
                int i=low(w);curr[i]^=toggle;v[i]=upd[i];
            }
            value+=delta;swap(who[a],who[b]);
        }
    }
    Ten pick(const Ten& model,Index& index,ostream& raw){
        Rng rng{row.seed^0x5a7e41bfb2311d67ULL};
        index.reset();for(U m:row.anchor)assert(index.add(m));
        int best=INT32_MAX;Ten selected{},trial{};
        int count=0,att=0;
        while(count<1200){
            assert(++att<30000);
            auto p=rng.perm();for(int j=0;j<10;j++)trial[j]=relabel(model[j],p);
            int price=0;refine(trial,rng,price);
            if(any_of(trial.begin(),trial.end(),[&](U m){return index.present(m);}))continue;
            for(U m:trial)assert(index.add(m));
            if(price<best){best=price;selected=trial;}
            ++count;emit(raw,trial);
        }
        assert(linearArea(model)==linearArea(selected));
        return selected;
    }
};
int main(int argc,char** argv){
    assert(argc==2);int p=stoi(argv[1]);auto tag=to_string(p);tables();Index index;
    auto rows=fixed(p);ifstream in("chosen/"+tag+".bin",ios::binary);
    ofstream out("fit/"+tag+".bin",ios::binary),raw("scratch/fit-"+tag+".tmp",ios::binary);
    assert(out&&raw&&in);int prior=0;
    for(auto& row:rows){
        array<Ten,67> cand{};assert(in.read((char*)cand.data(),sizeof(cand)));
        assert(linearArea(cand[66])>=prior);prior=linearArea(cand[66]);
        Exclusion fixed20;fixed20.attach(row.anchor);
        for(int id:{66,64}){
            Ten pick=Fit{row}.pick(cand[id],index,raw);
            int area=linearArea(pick);Exclusion merged=fixed20;merged.attach(pick);int all=merged.exact();
            emit(out,pick);emit(out,area);emit(out,all);
        }
    }
    raw.close();out.close();assert(raw&&out);
}
