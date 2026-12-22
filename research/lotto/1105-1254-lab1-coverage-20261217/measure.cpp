#include "common.hpp"
// A six-ball result misses all tickets exactly when none of its 20 triples
// is a subset of a ticket. Pair -> excluded third balls. Count the final
// ball with a population count for each legal five-ball prefix.
struct Exclusion {
    U mask[45][45]{};
    void add(U m){
        for(U a=m;a;a&=a-1){
            int i=low(a);
            for(U b=a&(a-1);b;b&=b-1)mask[i][low(b)]|=m;
        }
    }
    template<class V> void attach(const V& v){for(U m:v)add(m);}
    int exact()const{
        int misses=0;
        for(int a=0;a<40;a++)for(int b=a+1;b<41;b++){
            U cc=(FULL<<0)&(~U(0)<<(b+1))&~mask[a][b];
            while(cc){
                int c=low(cc);cc&=cc-1;
                U dd=cc&~(mask[a][c]|mask[b][c]);
                while(dd){
                    int d=low(dd);dd&=dd-1;
                    U ee=dd&~(mask[a][d]|mask[b][d]|mask[c][d]);
                    while(ee){
                        int e=low(ee);ee&=ee-1;
                        U ff=ee&~(mask[a][e]|mask[b][e]|mask[c][e]|mask[d][e]);
                        misses+=bits(ff);
                    }
                }
            }
        }
        return ALL-misses;
    }
};
template<class V> int byEnumeration(const V& games){
    int count=0;
    for(U set=63;set<=FULL;){
        for(U g:games)if(bits(g&set)>=3){++count;break;}
        U bit=set&-set;U p=set+bit;set=p|(((set^p)>>2)/bit);
    }
    return count;
}
int single(const Ten& g){
    for(int i=0;i<10;i++)for(int j=0;j<i;j++)
        if(bits(g[i]&g[j])>=2){Exclusion x;x.attach(g);return x.exact();}
    return linearArea(g);
}
constexpr int methods=70;
int main(int argc,char**argv){
    assert(argc>=4);
    int p=stoi(argv[1]),limit=stoi(argv[2]);
    string path=argv[3];
    vector<int> selected;
    if(argc==4){for(int i=0;i<methods;i++)selected.push_back(i);}
    else for(int i=4;i<argc;i++){int id=stoi(argv[i]);assert(id>=0&&id<methods);selected.push_back(id);}
    auto frozen=fixed(p);ifstream in("chosen/"+to_string(p)+".bin",ios::binary);ofstream out(path,ios::binary);assert(in&&out);
    int prior=0;
    auto start=chrono::steady_clock::now();
    for(int r=0;r<limit;r++){
        auto& row=frozen[r];
        array<Ten,methods> g;
        copy_n(row.anchor.begin(),10,g[0].begin());copy_n(row.anchor.begin()+10,10,g[1].begin());g[2]=row.old;
        assert(in.read((char*)&g[3],sizeof(Ten)*(methods-3)));
        Exclusion anchors;anchors.attach(row.anchor);int both=anchors.exact();
        bool audit=(p==2001&&r==0);
        if(audit)assert(byEnumeration(row.anchor)==both);
        int growing=linearArea(g.back());assert(growing>=prior);prior=growing;
        emit(out,both);
        for(int k:selected){
            int own=single(g[k]);Exclusion all=anchors;all.attach(g[k]);
            int total=k<2?both:all.exact();assert(total>=both&&total-both<=own);
            if(audit&&(k<4||k==8||k==41||k==67||k==69)){
                Pool merged(row.anchor.begin(),row.anchor.end());merged.insert(merged.end(),g[k].begin(),g[k].end());
                assert(own==byEnumeration(g[k])&&total==byEnumeration(merged));
            }
            emit(out,own);emit(out,total);
        }
        if(audit)cerr<<"reference 10, 20 and 30 games verified by enumeration"<<endl;
    }
    if(limit==150)assert(in.peek()==EOF);
    out.close();assert(out);
    cout<<p<<" "<<limit<<" "<<selected.size()<<" "<<chrono::duration<double>(chrono::steady_clock::now()-start).count()<<endl;
}
