#include "core.hpp"
struct Counts{
    int sum=0;
    int digits[5][10]{},next[5][10][10]{},pair[10][100]{},pairBase[100]{};
};
Counts m[5][6][3];
void learn(){
    for(int z=0;z<5;z++)for(int w=0;w<W;w++)for(int decay=0;decay<3;decay++){
        auto& c=m[z][w][decay];
        int cut=30+63*z,n=min(cut,periods[w]);
        for(int j=0;j<n;j++){
            int x=hist[cut-j],v=decay==0?1:decay==1?n-j:1+(n-j)*(n-j)/n;
            c.sum+=v;
            c.pair[x%10][x/10%100]+=v;c.pairBase[x/10%100]+=v;
            for(int p=0;p<5;p++){
                int lower=x%10;x/=10;
                c.digits[p][x%10]+=v;c.next[p][lower][x%10]+=v;
            }
        }
    }
}
template<class Fn> int choose(int length,uint64_t& key,int mode,Fn mass){
    int selected=0;double high=-1e100;
    for(int i=0;i<length;i++){
        double wt=mass(i);
        key=hash64(key);
        double u=((key>>11)+1)/9007199254740994.;
        double score=mode==0?wt+u*1.e-7:mode==1?log(u)/wt:mode==2?log(u)/(wt*wt):mode==3?log(u)*wt:-wt+u*1.e-7;
        if(score>high){selected=i;high=score;}
    }
    return selected;
}
int conditionalIssue(const Ticket& t,const Recipe& x,uint64_t key){
    auto& a=x.a;
    auto& c=m[(t.cut-30)/63][a[0]][a[1]];
    double prior=array<double,4>{0.25,1.,4.,16.}[a[3]];
    int value=t.u,prev=t.u,first=0;
    if(x.family==21){
        int both=choose(100,key,a[2],[&](int j){return prior+c.pairBase[j]*0.15+c.pair[t.u][j]*2.0;});
        value+=10*both;prev=both/10;first=2;
    }
    for(int p=first;p<5;p++){
        int v=choose(10,key,p>=2?a[4]:a[2],[&](int j){
            return prior+c.digits[p][j]*0.15+c.next[p][prev][j]*2.0;
        });
        value+=powers[p+1]*v;prev=v;
    }
    return value;
}
int whole(const Ticket& t,const Recipe& x,uint64_t key){
    auto& a=x.a;int n=min(t.cut,periods[a[0]]),i=key%n,j=hash64(key)%n;
    int l=hist[t.cut]/10,u=t.u;
    if(x.family==19){
        int b=hist[t.cut-i]/10,d=hist[t.cut-j]/10;
        int step=b-d,origin=l;
        switch(a[1]){
            case 0:break;
            case 1:origin=b;step=l-d;break;
            case 2:origin=(b+d)/2;step=hist[t.cut-1]/10-l;break;
            case 3:step=hist[t.cut-i]/10-hist[t.cut-(i+1)%n]/10;break;
            case 4:origin=d;step=hist[t.cut]/10-hist[t.cut-1]/10;break;
            case 5:origin=l;step=b-d+u-hist[t.cut]%10;break;
        }
        int k=array<int,5>{1,-1,t.h,1+(t.h-1)%7,t.k+1}[a[2]];
        return 10*mod(origin+k*step,100000)+u;
    }
    int best=0;double hi=-1e90;
    for(int off=0;off<n;off++){
        key=hash64(key);double v=((key>>11)+1)/9007199254740994.;
        int y=hist[t.cut-off];
        double w=pow(1+ring(u,y%10,10),-(a[1]%4))*exp(-(a[1]/4)*2.*off/n);
        double score=log(v)/w;
        if(score>hi){best=y;hi=score;}
    }
    int out=best/10;
    if(a[2]==1)out=mod(out+u-best%10,100000);
    if(a[2]==2)out=mod(out+l-hist[t.cut-j]/10,100000);
    if(a[2]==3)out=mod(out+t.h*(u-best%10),100000);
    if(a[2]==4)out=mod(out-t.h*(u-best%10),100000);
    return 10*out+u;
}
int generate(const Ticket& t,const Recipe& x){
    if((x.family>=1&&x.family<=18)||x.family>=23)return x.gen(t);
    uint64_t key=randomKey(t.r,t.k,0,x.id);
    if(x.family==0)return 10*int(key%100000)+t.u;
    if(x.family==19||x.family==20)return whole(t,x,key);
    return conditionalIssue(t,x,key);
}
void define(){
    if(ifstream("fixed.lst"))throw runtime_error("Existing list");
    ofstream out("fixed.lst");int seq[29]={};
    auto record=[&](Recipe v){v.id=850000000+1000000*v.family+seq[v.family]++;v.write(out);};
    for(int i=0;i<8192;i++)record(Recipe{});
    for(int f=0;f<F;f++)for(int w=0;w<W;w++)for(int v=0;v<V;v++)
        for(int kind=0;kind<2;kind++)for(int map=0;map<8;map++)for(int style=0;style<4;style++){
            Recipe x;x.family=f+1;x.layout=map;x.kind=kind;
            for(int g=0;g<sizes[map];g++)for(int p=0;p<5;p++){
                int win=(w+g+(style==0?0:p*style))%W;
                int variant=(v+g+(style==1?0:style*(p+1)))%V;
                x.a[g*5+p]=(f*W+win)*V+variant;
            }
            record(x);
        }
    for(int f=19;f<=20;f++)for(int w=0;w<W;w++)for(int m=0;m<(f==19?6:8);m++)
        for(int rank=0;rank<5;rank++)for(int i=0;i<12;i++){
            Recipe x;x.family=f;x.kind=2;x.a={w,m,rank,i,0};record(x);
        }
    for(int f=21;f<=22;f++)for(int w=0;w<W;w++)for(int m=0;m<3;m++)for(int choice=0;choice<5;choice++)
        for(int shrink=0;shrink<4;shrink++)for(int next=0;next<5;next++){
            Recipe x;x.family=f;x.kind=f==21?0:1;x.a={w,m,choice,shrink,next};record(x);
        }
    out.close();assert(out);cerr<<"Fixed and same-end random: "<<accumulate(seq,seq+29,0)<<endl;
}
int main(int argc,char**argv){
    loadInputs();readBank();
    if(argc==1){define();return 0;}
    assert(argc==2);ios::sync_with_stdio(false);
    learn();ifstream in(argv[1]);Recipe x;
    array<uint32_t,T+1> buf{};
    while(x.read(in)){
        buf[0]=x.id;
        for(int r=START;r<=END;r++)for(int k=0;k<4;k++){
            Ticket t(r,k);int v=generate(t,x);
            assert(v%10==t.u&&v>=0&&v<1000000);
            buf[t.i+1]=v;
        }
        cout.write((const char*)buf.data(),sizeof buf);
    }
    assert(in.eof()&&cout);
}
