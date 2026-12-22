#include "pool.hpp"
using Entry=array<int,235>;
vector<Entry> reach;
vector<int> owner,covered;
int six(M x){
    int k=0,n=0;
    while(x){n+=C[low(x)][++k];x&=x-1;}
    return n;
}
void around(M x,auto fn){
    fn(x);
    for(M a=x;a;a&=a-1)for(M b=full^x;b;b&=b-1)fn(x^(a&-a)^(b&-b));
}
int main(int argc,char**argv){
    setup();
    int n=all.size(),d=n+mini.size();
    auto orbit=[&](int i){return i<n?45:15;};
    owner.resize(C[45][6],-1);covered.resize(d);
    auto mask=[&](int i){return i<n?all[i].base:mini[i-n].base;};
    for(int i=0;i<d;i++)for(int k=0;k<orbit(i);k++){
        auto& u=owner[six(rot(mask(i),k))];assert(u==-1);u=i;
    }
    assert(*min_element(owner.begin(),owner.end())==0);
    reach.resize(n);
    for(int i=0;i<n;i++){
        int j=0;around(mask(i),[&](M x){reach[i][j++]=owner[six(x)];});assert(j==235);
    }
    int area=0;
    auto add=[&](int k){
        for(int j:reach[k])if(covered[j]++==0)area+=orbit(j);
    };
    auto drop=[&](int k){
        for(int j:reach[k])if(--covered[j]==0)area-=orbit(j);
    };
    ifstream f("R5.tsv");
    M x;int p;vector<int>small,state;vector<bool>used(n,false);
    while(f>>x>>p){
        int id=owner[six(x)];assert(orbit(id)==p);
        if(p==15){
            small.push_back(id);
            for(int k=0;k<15;k++)around(rot(x,k),[&](M y){
                int j=owner[six(y)];
                if(y==mask(j)&&covered[j]++==0)area+=orbit(j);
            });
        }else{
            assert(!used[id]);used[id]=true;state.push_back(id);add(id);
        }
    }
    assert(small.size()==2&&state.size()==266);
    auto begin=time(nullptr);long end=stol(argv[1]);
    cout<<begin<<" initial "<<area<<endl;
    assert(area==8145060-5478825);
    Rng r{0x385f524152453531ULL};
    int best=area;
    auto winner=state;
    long long iterations=0,accepted=0;
    long epoch=0;
    for(long start=begin;start<end;start=time(nullptr)){
        if(epoch%3==0){
            for(int j:state){drop(j);used[j]=false;}
            state=winner;
            for(int j:state){add(j);used[j]=true;}
            assert(area==best);
        }
        for(int g=0;g<600;g++){
            double heat=epoch%3==0?0.0:((epoch%3==1)?55.0:23.0)*pow(0.006,g/600.);
            for(int h=0;h<8192;h++){
                int slot=r.roll(266),prev=state[slot],trial;
                do{trial=r.roll(n);}while(used[trial]);
                int before=area;drop(prev);add(trial);
                if(area>=before||(heat&&r.roll(1000000)<1e6*exp((area-before)/heat))){
                    used[prev]=false;used[trial]=true;state[slot]=trial;++accepted;
                    if(area>best){
                        best=area;winner=state;
                        cout<<time(nullptr)<<" improved "<<best<<" "<<iterations<<endl;
                    }
                }else{drop(trial);add(prev);assert(area==before);}
                iterations++;
            }
            if(g%10==0&&time(nullptr)>=end)break;
        }
        if((epoch++)%4==0)cout<<time(nullptr)<<" checkpoint "<<iterations<<" "<<accepted<<" "<<best<<endl;
    }
    ofstream out("R8.tsv");
    for(int j:small)out<<mask(j)<<"\t15\n";
    for(int j:winner)out<<mask(j)<<"\t45\n";
    out.close();assert(out);
    cout<<time(nullptr)<<" complete "<<best<<" "<<iterations<<endl;
}
