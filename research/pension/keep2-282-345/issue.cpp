#include "engine.hpp"
struct Table{
    double v[4][10][10]{};
};
Table counts[5][6][3];
void learn(){
    for(int b=0;b<5;b++)for(int w=0;w<6;w++)for(int s=0;s<3;s++){
        int cut=30+63*b,n=min(span[w],cut);
        for(int j=0;j<n;j++){
            int y=history[cut-j]/10;
            for(int p=0;p<4;p++){
                counts[b][w][s].v[p][y%10][y/10%10]+=exp(-s*2.*j/n);
                y/=10;
            }
        }
    }
}
double real01(uint64_t& a){a=mix64(a);return ((a>>11)+1.)/9007199254740994.;}
int emit(const Ticket& t,const Method& x){
    if(x.f!=0&&(x.f<17||x.f>=21))return combine(t,x);
    uint64_t key=mix64(seed+uint64_t(x.id)*10000019ULL+t.idx*109337ULL);
    if(!x.f)return t.end()+100*int(key%10000);
    auto a=x.rules;int len=min(t.cut,span[a[0]]);int y=history[t.cut]/100;
    int q=history[t.cut-key%len],z=history[t.cut-mix64(key)%len],v=0;
    if(x.f==17){
        int step=array<int,8>{1,-1,2,t.h,1+(t.h-1)%7,t.k+1,1+t.u,1+t.t}[a[1]];
        int anchor=a[2]%2?y:q/100;
        int correction=a[2]/2==0?0:a[2]/2==1?t.end()-q%100:t.t-t.u;
        v=mod(anchor+(q/100-z/100)*step+correction,10000);
    }
    if(x.f==18){
        int prev=t.t;
        for(int p=0;p<4;p++){
            double high=-1e100;int best=0;
            for(int d=0;d<10;d++){
                double mass=counts[(t.cut-30)/63][a[0]][a[1]%3].v[p][prev][d]+0.1*(1+a[1]);
                double u=real01(key);
                double rate=a[2]==0?mass+u*1.e-6:a[2]==1?log(u)/mass:a[2]==2?log(u)/(mass*mass):
                    a[2]==3?log(u)*mass:a[2]==4?log(u)*(1+gap(t.u,d,10))/mass:log(u)*(.5+gap(t.t,d,10))/mass;
                if(rate>high){high=rate;best=d;}
            }
            prev=best;v+=best*scale[p];
        }
    }
    if(x.f==19){
        int best=0;double high=-1.e100;
        for(int k=0;k<12;k++){
            int j=min(len-1,int(real01(key)*len)),m=history[t.cut-j];
            int dist=gap(t.t,m/10%10,10)+gap(t.u,m%10,10);
            double weight=exp(-double(j)*(a[1]%4)/len)/(1.+dist);
            if(a[1]>=4)weight=1./weight;
            double val=log(real01(key))/weight;
            if(val>high){high=val;best=m;}
        }
        int delta=t.end()-best%100;
        int add=array<int,6>{delta,-delta,t.h*delta,y-z/100,t.k*delta+q/100-z/100,t.t-best/10%10}[a[2]];
        v=mod(best/100+add,10000);
    }
    if(x.f==20){
        int prev=t.t;
        for(int p=0;p<4;p++){
            int from=history[t.cut-int(real01(key)*len)];
            int d=from/scale[p+2]%10,lower=from/scale[p+1]%10;
            int gap0=prev-lower;
            int extra=array<int,6>{gap0,-gap0,t.t-t.u+from%10-from/10%10,prev+t.u-lower-from%10,t.h*gap0,t.u-from%10}[a[2]];
            int alt=(a[1]>>(p%3))&1?extra:0;
            prev=mod(d+alt,10);v+=scale[p]*prev;
        }
    }
    return v*100+t.end();
}
void define(){
    if(ifstream("fixed.lst"))throw runtime_error("Existing list");
    ofstream f("fixed.lst");int seq[21]={};
    auto add=[&](Method& m){m.id=900000000+m.f*1000000+seq[m.f]++;m.write(f);};
    for(int i=0;i<16384;i++){Method m;add(m);}
    for(int model=0;model<P;model++)for(int w=0;w<W;w++)for(int v=0;v<V;v++)
        for(int group=0;group<10;group++)for(int kind=0;kind<4;kind++)for(int direction=0;direction<3;direction++){
            Method m;m.f=model+1;m.layout=group;m.type=kind;
            for(int k=0;k<groups[group];k++)for(int p=0;p<4;p++){
                int t=(w+k+direction*p)%W,rank=(v+(direction==0?0:k)+(direction==2?p:0))%V;
                m.rules[4*k+p]=(model*W+t)*V+rank;
            }
            add(m);
        }
    for(int model=17;model<=20;model++)for(int w=0;w<W;w++)for(int p=0;p<8;p++)
        for(int v=0;v<6;v++)for(int i=0;i<12;i++){
            Method m;m.f=model;m.type=4;m.rules[0]=w;m.rules[1]=p;m.rules[2]=v;m.rules[3]=i;add(m);
        }
    f.close();assert(f);cout<<accumulate(seq,seq+21,0)<<" methods including controls\n";
}
int main(int argc,char**argv){
    if(argc==1){define();return 0;}
    load(true);learn();ios::sync_with_stdio(false);
    ifstream file(argv[1]);Method x;
    array<uint32_t,N+1> row;
    while(x.read(file)){
        row[0]=x.id;
        for(int r=31;r<=345;r++)for(int k=0;k<4;k++){
            Ticket t(r,k);int v=emit(t,x);assert(v>=0&&v<1000000&&v%100==t.end());
            row[1+t.idx]=v;
        }
        cout.write((const char*)row.data(),sizeof row);
    }
    assert(file.eof()&&cout);
}
