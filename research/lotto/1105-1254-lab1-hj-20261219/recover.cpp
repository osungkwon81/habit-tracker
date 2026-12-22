#include "../1105-1254-lab1-streak-20261219/engine.hpp"
int main(int argc,char** argv) {
    assert(argc==3);
    tables();ios::sync_with_stdio(false);
    string key=argv[1];auto folder=filesystem::path(argv[2]);auto root=folder.parent_path().parent_path();
    ifstream state(root/"state"/(key+".ref"),ios::binary);
    ifstream core(root.parent_path()/"1105-1254-lab1-zpair-20261218"/"state"/(key+".replay.core"),ios::binary);
    ifstream input(folder/(key+".bin"),ios::binary);
    assert(state&&core&&input);
    Data data(key);
    for(int t=1105;t<=1254;t++){
        Source s;Baselines r;data.read(s,r,t);
        Row row{};row.seed=s.seed;row.anchor=s.fixed;row.p=stoi(key);row.r=t;Plan pl(row);
        Bag bag(s,pl,153,false);
        Saved fixed;assert(state.read((char*)&fixed,sizeof(fixed)));
        assert(fixed[0].g==r[0].g);
        Set4 tmp;int count,len;U before,after;
        auto get=[&](auto& v){assert(core.read((char*)&v,sizeof(v)));};
        get(tmp);get(before);get(after);get(count);get(len);
        assert(len>0&&len<1000&&count>0&&count<3000);
        core.seekg(len*sizeof(Game),ios::cur);
        for(int i=0;i<count;i++){U x;get(x);bag.put(x);}
        assert(count==int(bag.cards.size()));bag.rng.s=before;fillMix(bag,840,2);
        assert(bag.rng.s==after&&bag.cards.size()==12000);
        Pool original;swap(original,bag.cards);pl.reset();
        for(U x:fixed[4].g)bag.put(x);
        Basis info;assert(input.read((char*)&info,sizeof(info))&&info.count==12000);
        for(int i=0;i<244;i++){
            Game choice;assert(input.read((char*)&choice,sizeof(choice)));
            for(U x:choice.g)bag.put(x);
        }
        assert(int(bag.cards.size())==info.keep);
        for(U x:original)bag.put(x);
        assert(bag.cards.size()==12000);
        deliver(bag.cards);
    }
    assert(input.peek()==EOF && core.peek()==EOF && state.peek()==EOF);
    cout.flush();assert(cout);
}
