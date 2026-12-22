#include "inputs.hpp"
#include <thread>
using Signal2162=array<int,45>;
Ten drawThird(const Signal2162& scores,Rng& rng){
    auto p=rng.perm();
    stable_sort(p.begin(),p.end(),[&](U a,U b){return scores[low(a)]<scores[low(b)];});
    for(int i=14;i>0;i--)swap(p[i],p[rng.roll(i+1)]);
    for(int i=44;i>15;i--)swap(p[i],p[15+rng.roll(i-14)]);
    return permuteAll(direct(1),p);
}
int main(){
    init();ifstream signals("signals.bin",ios::binary);
    vector<array<Signal2162,24>> scores(751);
    assert(signals.read((char*)scores.data(),scores.size()*sizeof(scores[0])));
    string pre3="../1106-1255-lab3-20261219/result/";
    int replaced=0,regenerated=0,firstDifferent=0;
    for(int id=0;id<=2;id++){
        string name="data/set"+to_string(id)+".bin";
        if(filesystem::exists(name))continue;
        ofstream dest(name+".part",ios::binary);assert(dest);
        vector<array<int,3>> schedule={{655,3321,1},{805,3341,6},{955,2001,16},{1106,2101,100},{1106,3001,10}};
        for(int block=id;block<=(id==2?4:id);block++){
            auto [first,q,n]=schedule[block];
            string tag=vector<string>{"past1","past2","fit","prediction","extra"}[block];
            ifstream tags(pre3+tag+".codes");int count=0,which=-1,code;
            while(tags>>code){if(code==2162)which=count;count++;}
            assert(which>=0);
            for(int p=q;p<q+n;p++){
                string lab1="data/"+to_string(p)+".tsv";
                while(!filesystem::exists(lab1))this_thread::sleep_for(chrono::seconds(2));
                ifstream ref(lab1),prior("../30games-9h-20261220/input/"+to_string(p)+".tsv");
                ifstream archive(pre3+tag+"/"+to_string(p)+".decks",ios::binary);assert(archive);
                for(int i=0;i<150;i++){
                    Frame h{};ref>>h.t>>h.p>>h.seed;
                    assert(h.t==first+i&&h.p==p&&h.seed==experimentSeed(p,h.t));
                    for(U& m:h.first)ref>>m;
                    int t,r;U s;Ten oldA,oldB,oldC;
                    prior>>t>>r>>s;assert(t==h.t&&r==p&&s==h.seed);
                    for(auto x:{&oldA,&oldB,&oldC})for(auto& m:*x)prior>>m;
                    assert(ref&&prior&&valid(h.first));
                    firstDifferent+=oldC!=h.first;
                    Ten saved;
                    archive.seekg((i*count+which)*sizeof(Ten));
                    assert(archive.read((char*)&saved,sizeof(Ten)));
                    Rng rng{h.seed^0x63acfb1437cd3177ULL};
                    for(int trial=0;;trial++){
                        h.third=drawThird(scores[t-505][13],rng);
                        if(trial==0)assert(h.third==saved);
                        bool ok=true;for(U m:h.third)if(hasTicket(h.first,m))ok=false;
                        if(ok)break;
                        assert(trial<100);regenerated++;
                    }
                    auto pool=orbit(h);
                    auto cached=standard(pool,[&](U m){return hasTicket(oldA,m);});
                    assert(cached==oldB);
                    h.second=standard(pool,[&](U m){return matchesOther(h,m);});
                    replaced+=h.second!=oldB;
                    auto hand=bundle(h,h.second);assert(validPack(hand));
                    Exclusion ex;ex.attach(h.first);ex.attach(h.third);h.firstThird=ex.exact();
                    h.alone=single(h.second);h.combined=area30(hand);h.upper=upperArea(hand,4);
                    if(i==p%150){
                        assert(unordered_set<U>(pool.begin(),pool.end()).size()==12000);
                        assert(single(h.third)==1875065);
                        assert(census(hand)==(Totals{h.combined,h.upper,upperArea(hand,5)}));
                    }
                    emit(dest,h);
                }
                cout<<id<<" "<<p<<" "<<time(nullptr)<<" "<<firstDifferent<<" "<<regenerated<<" "<<replaced<<endl;
            }
        }
        dest.close();assert(dest);filesystem::rename(name+".part",name);
    }
}
