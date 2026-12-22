#include "geometry.hpp"
// The layout search never reads draw history or grade data.
Ten mutate(const Ten& a,Rng& rand,int mode){
 Ten b=a;
 int z=rand.roll(10);int t=(z+1+rand.roll(9))%10;
 if(mode==0){
   U x=sampleOne(b[z],rand),y=sampleOne(FULL^b[z],rand);
   b[z]^=(x|y);
 }else if(mode==1){
   U x=sampleOne(b[z]&~b[t],rand),y=sampleOne(b[t]&~b[z],rand);
   b[z]^=x|y;b[t]^=x|y;
 }else if(mode==2){
   U used=0;
   for(int i=0;i<10;i++)if(i!=z)used|=b[i];
   U m=FULL^used;b[z]=0;
   while(bits(b[z])<6){
     U v=(m && rand.roll(4))?sampleOne(m,rand):sampleOne(FULL^b[z],rand);
     b[z]|=v;m&=~v;
   }
 }else if(mode==3){
   U x=sampleOne(b[z]&~b[t],rand),y=sampleOne(b[t]&~b[z],rand);
   U free=FULL&~(b[t]|b[z]);U f=sampleOne(free,rand);
   b[z]^=x|f;b[t]^=y|x;
 }else{
   int freq[45]{};for(U game:b)for(U x=game;x;x&=x-1)freq[low(x)]++;
   U most=0,least=0;int hi=-1,lo=11;
   for(int j=0;j<45;j++){
     U x=1ULL<<j;int k=freq[j];
     if(x&b[z]){
       if(k>hi)most=0,hi=k;
       if(k==hi)most|=x;
     }else{
       if(k<lo)least=0,lo=k;
       if(k==lo)least|=x;
     }
   }
   b[z]^=sampleOne(most,rand)|sampleOne(least,rand);
 }
 return valid(b)?b:a;
}
int main(int argc,char**argv){
 tables();
 long start=stol(argv[1]),end=stol(argv[2]);assert(end>start);
 Rng rand{0x4c334445433139ULL};
 int best=-1;Ten champion{};
 ofstream trace("result/layouts.tsv");assert(trace);
 auto record=[&](int phase,long long count,const Ten& candidate,int value){
    Detail d(candidate);assert(d.area==value);
    trace<<time(nullptr)<<'\t'<<phase<<'\t'<<count<<'\t'<<value<<'\t'<<d.seen<<'\t'<<d.pairSum<<'\t'<<d.maxOverlap;
    tenout(trace,candidate);trace<<endl;
    if(value>best){best=value;champion=candidate;}
 };
 for(int i=0;i<6;i++){
   auto a=direct(i);int v=single(a);assert(v==byEnumeration(a));
   record(-1,i,a,v);
 }
 long long n=0,accepted=0;
 for(int phase=0;phase<6;phase++){
   long stop=start+(end-start)*(phase+1)/6;
   long long from=n;
   int top=0;Ten ref{};long mark=time(nullptr);
   do{
     Ten a=(phase==0 || !rand.roll(4))?independent(rand):phase==2?champion:direct(rand.roll(6));
     if(phase==4)for(int i=0;i<10;i++)a=mutate(a,rand,rand.roll(5));
     int cur=single(a);n++;
     for(int step=0;step<180;step++){
       int kind=rand.roll(5);
       if(phase==0)kind=rand.roll(2)?0:4;
       if(phase==1)kind=rand.roll(4)?1:4;
       if(phase==2)kind=rand.roll(4)?3:1;
       if(phase==3)kind=rand.roll(2)?2:4;
       Ten b=mutate(a,rand,kind);
       if(phase>=4 && rand.roll(3)==0)for(int r=1+rand.roll(4);r>0;--r)b=mutate(b,rand,rand.roll(5));
       if(a==b)continue;
       int val=single(b);++n;
       if(val>top){top=val;ref=b;}
       if(val>best)record(phase,n,b,val);
       double temp=(phase==5?7000:phase==4?3200:phase==1?210:1700)*pow(0.002,step/180.0);
       if(val>=cur||rand.roll(1000000)<1000000.0*exp((val-cur)/temp)){a=b;cur=val;accepted++;}
     }
     if(time(nullptr)-mark>=90){
        mark=time(nullptr);cout<<mark<<' '<<phase<<' '<<n<<' '<<top<<' '<<best<<endl;
     }
   }while(time(nullptr)<stop);
   assert(valid(ref)&&byEnumeration(ref)==top);
   record(phase,n,ref,top);
   cout<<"complete "<<phase<<' '<<time(nullptr)<<' '<<n-from<<' '<<n<<' '<<top<<' '<<best<<endl;
 }
 assert(valid(champion)&&byEnumeration(champion)==best);
 ofstream out("result/layout.best");
 out<<best;tenout(out,champion);out<<endl;
 cout<<"verified "<<n<<" searched, "<<accepted<<" accepted. "<<best<<' '<<time(nullptr)<<endl;
}
