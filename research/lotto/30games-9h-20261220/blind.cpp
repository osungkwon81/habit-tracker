#include "couple.hpp"
template<class F> inline void combinationsOf(U all,int n,F f,U selected=0){
    if(n==0){f(selected);return;}
    while(bits(all)>=n){
        U y=all&-all;all^=y;combinationsOf(all,n-1,f,selected|y);
    }
}
// Count extra hits by attaching each game to its first earlier winner.
int upperArea(const Pack& g,int q){
    int kept=30*(q==4?11350:235);
    for(int i=1;i<30;i++)for(int j=0;j<i;j++){
        U common=g[i]&g[j],a=g[i]^common,b=g[j]^common,rest=FULL^(common|a|b);
        int s=bits(common);if(s<2*q-6)continue;
        bool triples=false;
        for(int p=0;p<j;p++)if(bits(g[i]&g[p])>=2*q-6&&bits(g[j]&g[p])>=2*q-6)triples=true;
        for(int k=2*q-6;k<=s;k++)for(int x=max(0,q-k);x<=6-s;x++)for(int y=max(0,q-k);y<=6-s;y++){
            int z=6-k-x-y;if(z<0)continue;
            if(!triples){kept-=C[s][k]*C[6-s][x]*C[6-s][y]*C[33+s][z];continue;}
            combinationsOf(common,k,[&](U w){combinationsOf(a,x,[&](U u){combinationsOf(b,y,[&](U v){combinationsOf(rest,z,[&](U o){
                for(int r=0;r<j;r++)if(bits(g[r]&(w|u|v|o))>=q)return;
                --kept;
            });});});});
        }
    }
    return kept;
}
using Totals=array<int,3>;
Totals census(const Pack& g){
    int freq[7]{};
    for(U x=63;x<=FULL;){
        int v=0;for(U e:g)v=max(v,bits(x&e));freq[v]++;
        U bit=x&-x;U m=x+bit;x=m|(((x^m)>>2)/bit);
    }
    assert(freq[6]==30&&accumulate(freq,freq+7,0)==ALL);
    return {ALL-freq[0]-freq[1]-freq[2],freq[4]+freq[5]+freq[6],freq[5]+freq[6]};
}
Pack manyIndependent(U seed,int block){
    Rng r{seed^0x641f77eccba9b3c5ULL};Pack g{};
    for(int i=0;i<30;i+=block){
        for(;;){
            auto p=r.perm();
            if(block==10){
                auto pack=permuteAll(direct(1),p);copy(pack.begin(),pack.end(),g.begin()+i);
            }else for(int j=0;j<block;j++)g[i+j]=unite(p,6*j,6);
            bool ok=true;
            for(int k=i;k<i+block;k++)if(find(g.begin(),g.begin()+i,g[k])!=g.begin()+i)ok=false;
            if(ok)break;
        }
    }
    assert(validPack(g));return g;
}
Pack permutePack(const Pack& f,U seed){
    Rng r{seed^0xf60793e792ce9c26ULL};auto p=r.perm();Pack g{};
    for(int i=0;i<30;i++)g[i]=relabel(f[i],p);
    return g;
}
int main(int argc,char**argv){
    string type=argv[1],base=argv[2];
    bool optimizing=type=="E";
    Pack reference{};Totals saved{};
    if(optimizing){
        tables();
        ifstream f(argv[3]);assert(f);
        long long dt,o,count,best;f>>dt>>o>>count>>best;
        for(auto& m:reference)f>>m;
        assert(f&&validPack(reference));saved=census(reference);
        assert(best==saved[0]&&best==area30(reference)&&saved[1]==upperArea(reference,4)&&saved[2]==upperArea(reference,5));
    }else loadData();
    int first=stoi(argv[4]),begin=stoi(argv[5]),num=stoi(argv[6]);
    vector<Context> x;
    Spec planB{},planC{},planD{};
    if(!optimizing){
        x=contexts(first);
        planB=parseSpec(argv[7]);planC=parseSpec(argv[8]);planD=parseSpec(argv[9]);
    }
    for(int p=begin;p<begin+num;p++){
        string name=base+"/"+type+to_string(p)+".raw";if(filesystem::exists(name))continue;
        ofstream dest(name+".part",ios::binary);assert(dest);
        auto v=inputs(p,1,first);int checked=0;
        for(int i=0;i<150;i++){
            const auto& z=v.at(i);
            vector<Pack> packs;
            if(optimizing)packs.push_back(permutePack(reference,z.seed));
            else{
                auto b=six(z,planB,x[i]);auto c=coordinate(z.a,10,planC,z.seed);auto d=coordinate(b,5,planD,z.seed);
                packs={z.a,b,c,d,random30(z.seed),manyIndependent(z.seed,10),manyIndependent(z.seed,5)};
            }
            bool audit=!optimizing?((p>=2101&&p<=2200)?(p-2101==(i*17+31)%100):(p==begin&&i==0)):(i==0&&p==begin);
            for(auto& g:packs){
                assert(validPack(g));
                Totals a=optimizing?saved:Totals{area30(g),upperArea(g,4),upperArea(g,5)};
                assert(a[0]>=a[1]&&a[1]<=30*11350&&a[1]>=a[2]&&a[2]<=30*235&&a[2]>=30);
                if(audit){assert(census(g)==a);checked++;}
                emit(dest,g);emit(dest,a);
            }
        }
        dest.close();assert(dest);filesystem::rename(name+".part",name);
        cout<<type<<" "<<p<<" "<<checked<<" "<<time(nullptr)<<endl;
    }
}
