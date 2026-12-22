#pragma once
#define main hidden_main_lab2
#include "../30games-9h-20261220/blind.cpp"
#undef main
struct Frame{
    int t,p;
    U seed;
    Ten first,third,second;
    int firstThird,alone,combined,upper;
};
struct Group{U hi,mid;int rank[28];};
Group bands[1256];
using Root=array<int,6>;
vector<Root> pattern;
void init(){
    tables();
    ifstream f("base/groups.tsv");
    for(int t=655;t<=1255;t++){
        int u;auto& g=bands[t];f>>u>>g.hi>>g.mid;assert(f&&u==t);
        for(int k=0;k<28;k++){int v;f>>v;assert(f&&v>=0&&v<28);g.rank[v]=k;}
    }
    ifstream in("base/R5.tsv");
    U root;int period;
    while(in>>root>>period){
        assert(bits(root)==6);
        for(int i=0;i<period;i++){
            U x=root;Root p;
            for(int& k:p){k=(low(x)+45-i)%45;x&=x-1;}
            pattern.push_back(p);
        }
    }
    assert(pattern.size()==12000);
}
vector<U> orbit(const Frame& f){
    Rng a{f.seed^0x52494E4731323030ULL},b{f.seed^0x52454C4159535432ULL};
    auto v=a.perm();vector<U> masks(12000);
    for(int i=0;i<12000;i++){
        U m=0;for(int j:pattern[i])m|=v[j];masks[i]=m;
    }
    b.shuffle(masks);
    const auto& z=bands[f.t];int cnt[29]{};
    vector<unsigned char> labels(12000);
    for(int i=0;i<12000;i++){
        U m=masks[i];int h=bits(m&z.hi),l=bits(m&z.mid);
        int r=z.rank[7*h-h*(h-1)/2+l];labels[i]=r;cnt[r+1]++;
    }
    for(int j=1;j<29;j++)cnt[j]+=cnt[j-1];
    vector<U> result(12000);
    for(int i=0;i<12000;i++)result[cnt[labels[i]]++]=masks[i];
    return result;
}
template<class V> bool hasTicket(const V& g,U m){return find(g.begin(),g.end(),m)!=g.end();}
bool matchesOther(const Frame& f,U m){return hasTicket(f.first,m)||hasTicket(f.third,m);}
template<class F> Ten standard(const vector<U>& pool,F blocked){
    Ten v{};int n=0;
    for(U m:pool){
        if(blocked(m))continue;
        bool ok=true;for(int j=0;j<n;j++)if(bits(v[j]&m)>1){ok=false;break;}
        if(ok){v[n++]=m;if(n==10)return v;}
    }
    throw runtime_error("R5 선발 부족");
}
Pack bundle(const Frame& f,const Ten& v){
    Pack all;copy_n(f.first.begin(),10,all.begin());copy_n(f.third.begin(),10,all.begin()+10);
    copy_n(v.begin(),10,all.begin()+20);
    return all;
}
vector<Frame> load(int idx){
    vector<Frame> r(idx==0?150:idx==1?900:18900);
    ifstream f("data/set"+to_string(idx)+".bin",ios::binary);assert(f);
    assert(f.read((char*)r.data(),r.size()*sizeof(Frame))&&f.peek()==EOF);
    return r;
}
