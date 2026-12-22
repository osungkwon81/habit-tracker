#include "arms.hpp"
using Signal=array<int,45>;
Ten weighted(const Signal& signal,int no,U seed){
 int style=no%6,sign=no/6%2?-1:1;
 Rng rng{seed^((style+1)*0x63acfb1437cd3177ULL)};
 auto p=rng.perm();
 stable_sort(p.begin(),p.end(),[&](U a,U b){return signal[low(a)]*sign>signal[low(b)]*sign;});
 if(style<2){
    for(int i=14;i>0;i--)swap(p[i],p[rng.roll(i+1)]);
    for(int i=44;i>15;i--)swap(p[i],p[15+rng.roll(i-14)]);
    return permuteAll(direct(style==0?1:0),p);
 }
 U allow=accumulate(p.begin(),p.begin()+21,U(0));
 return unique10([&](int j){
    if(style==2)return pull(allow,6,rng);
    if(style==3){
       U x=0;
       for(int z=0;z<6;z++){
          int m=min(rng.roll(45),rng.roll(45));while(p[m]&x)m=(m+1)%45;
          x|=p[m];
       }
       return x;
    }
    if(style==4){
       U core=p[rng.roll(4)]|p[4+rng.roll(6)];
       return core|pull(FULL^core,4,rng);
    }
    U best=0;int largest=-1000000000;
    for(int l=0;l<8;l++){
        U x=rng.draw();int merit=0;
        for(U v=x;v;v&=v-1)merit+=signal[low(v)]*sign;
        if(merit>largest)largest=merit,best=x;
    }
    return best;
 },rng);
}
int main(int argc,char**argv){
 tables();
 string folder="result/"+string(argv[1]);
 int first=stoi(argv[2]),begin=stoi(argv[3]),end=stoi(argv[4]);
 vector<int> ids;
 ifstream ls(folder+".codes");int id;
 while(ls>>id)ids.push_back(id);
 assert(ids.size()>=3);
 ifstream in("signals.bin",ios::binary);
 vector<array<Signal,24>> scores(751);
 assert(in.read((char*)scores.data(),sizeof(scores[0])*scores.size())&&in.peek()==EOF);
 for(int p=begin;p<=end;p++){
    string file=folder+"/"+to_string(p)+".decks";
    assert(!filesystem::exists(file));ofstream out(file,ios::binary);
    for(int t=first;t<first+150;t++){
       auto seed=experimentSeed(p,t);
       for(int id:ids){
          int n=id-2000;assert(n>=0&&n<288);
          auto g=weighted(scores.at(t-505)[n/12],n,seed);
          assert(valid(g));emit(out,g);
       }
    }
    out.close();assert(out);cout<<p<<' '<<ids.size()<<' '<<time(nullptr)<<endl;
 }
}
