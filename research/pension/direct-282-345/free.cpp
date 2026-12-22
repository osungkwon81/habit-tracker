#include "core.hpp"
struct History{
    double c[1000]{},ends[10]{},prefix[3][10][10]{};
    int gap[1000]{},last[10]{};
};
History past[5][6][3];
void init(){
    ifstream in("past.dat");
    for(int r=1;r<=TRAIN;r++){int i;in>>i>>hist[r];assert(in&&i==r);}
    for(int f=0;f<5;f++)for(int w=0;w<W;w++)for(int slope=0;slope<3;slope++){
        auto& p=past[f][w][slope];int end=30+f*63,n=min(periods[w],end);
        for(int i=0;i<n;i++){
            int v=hist[end-i],x=v%1000;
            double weight=exp(-2.*slope*i/n);
            p.c[x]+=weight;p.ends[x%10]+=weight;
            if(!p.gap[x])p.gap[x]=i+1;
            if(!p.last[x%10])p.last[x%10]=i+1;
            for(int j=0;j<3;j++)p.prefix[j][v/powers[j+2]%10][v/powers[j+3]%10]+=weight;
        }
    }
}
double unit(uint64_t& state){
    state=hash64(state);
    return (double(state>>11)+1)/9007199254740994.;
}
int front(int p,int code,int method,const History& s,uint64_t& state){
    int u=code/powers[p+2]%10;
    if(method==0)return int(unit(state)*10);
    int chosen=0;double best=-1e100;
    for(int x=0;x<10;x++){
        double n=s.prefix[p][u][x];
        double r=unit(state),value=method==1?n+r*1.e-4:method==2?log(r)/(1+n):log(r)*(.2+n);
        if(value>best){best=value;chosen=x;}
    }
    return chosen;
}
void issue(const Recipe& x,int r,uint32_t* out){
    int f=(r-START)/63,cut=30+63*f,h=r-cut;
    auto& a=x.a;
    uint64_t key=randomKey(r,0,7,x.id);
    if(x.family==33){
        int used=0;
        for(int k=0;k<4;k++){
            int code;
            do{code=int(unit(key)*1000000);}while(used>>(code%10)&1);
            used|=1<<(code%10);out[k]=code;
        }
        return;
    }
    const auto& p=past[f][a[0]][a[1]];
    int n=min(periods[a[0]],cut);
    double best[10];fill_n(best,10,-1.e100);int values[10]{};
    for(int u=0;u<10;u++){
        double val=p.ends[u],sm=val*10/n;
        int g=(p.last[u]?p.last[u]:n+1)+h;
        double urn=unit(key);
        if(x.family==29){
            double weight=a[2]==0?sm+0.4:a[2]==1?1./(0.3+sm):a[2]==2?1./(1+abs(g-10)):a[2]==3?1./(1+g):1.+g%10;
            best[u]=log(urn)/weight;
            double high=-1.e100;
            for(int i=0;i<20;i++){
                int v=u+10*int(unit(key)*100);
                double y=log(unit(key))/(.15+p.c[v]+p.ends[v/10%10]*.01);
                if(y>high){high=y;values[u]=v;}
            }
        }else{
            for(int j=0;j<20;j++){
                int v=u+10*int(unit(key)*100);
                double weight=1;
                if(x.family==30){
                    if(j<10){int q=hist[cut-int(unit(key)*n)]/10%100;v=q*10+u;}
                    weight=0.2+p.c[v]+(1+a[2])*0.25*sm;
                }else if(x.family==31){
                    int gap=(p.gap[v]?p.gap[v]:n+1)+h;
                    weight=a[2]==0?gap:a[2]==1?1./gap:a[2]==2?1./(1+abs(gap-100)):
                           a[2]==3?1./(1+sm+p.c[v]):(1.+gap%11)/(1.+p.c[v]);
                }else{
                    int s=hist[cut-int(unit(key)*(n-1))]%1000;
                    int q=hist[cut-int(unit(key)*n)]%1000;
                    int relative=mod((hist[cut]%1000)+(s-q)*(a[2]==0?h:a[2]==1?-1:a[2]+1),1000);
                    v=relative/10*10+u;
                    weight=(1.+p.c[v])/(1.+ring(relative%10,u,10));
                }
                double score=log(unit(key))/weight;
                if(score>best[u]){values[u]=v;best[u]=score;}
            }
        }
    }
    int mask=0;
    for(int k=0;k<4;k++){
        int i=-1;
        for(int j=0;j<10;j++)if(!(mask>>j&1)&&(i<0||best[j]>best[i]))i=j;
        mask|=1<<i;int v=values[i];assert(v%10==i);
        for(int q=0;q<3;q++)v+=powers[q+3]*front(q,v,a[3],p,key);
        out[k]=v;
    }
}
int main(int argc,char**argv){
    if(argc==1){
        if(ifstream("free.lst"))return 4;
        ofstream out("free.lst");int total=0;
        for(int family=29;family<=32;family++){
            int seq=0;
            for(int w=0;w<W;w++)for(int slope=0;slope<3;slope++)for(int tune=0;tune<5;tune++)
                for(int front=0;front<4;front++)for(int repeat=0;repeat<8;repeat++){
                    Recipe v;v.family=family;v.id=850000000+family*1000000+seq++;v.kind=3;v.a={w,slope,tune,front,repeat};v.write(out);total++;
                }
        }
        for(int j=0;j<4096;j++){
            Recipe v;v.family=33;v.id=883000000+j;v.kind=3;v.write(out);total++;
        }
        out.close();assert(out);cout<<total<<" independent cases incl. random"<<endl;return 0;
    }
    init();ios::sync_with_stdio(false);
    ifstream in(argv[1]);Recipe x;array<uint32_t,T+1> row;
    while(x.read(in)){
        row[0]=x.id;
        for(int r=START;r<=END;r++){
            auto buf=&row[pos(r,0)+1];
            issue(x,r,buf);
            int mask=0;for(int i=0;i<4;i++){mask|=1<<(buf[i]%10);assert(buf[i]<1000000);}
            assert(__builtin_popcount(mask)==4);
        }
        cout.write((char*)row.data(),sizeof row);
    }
    assert(in.eof()&&cout);
}
