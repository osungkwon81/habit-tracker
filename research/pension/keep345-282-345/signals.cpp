#include "engine.hpp"
void predict(Arm& a,const Ticket& t,int p){
    int off=a.length+p,ss=sumdigits(t.s);
    auto d=[&](int i){assert(i>=1&&i<=t.cut);return digit(a.history[i],off);};
    for(int w=0;w<W;w++){
        int len=min(t.cut,period[w]),start=t.cut-len+1;
        int lag=1+(t.h-1)%min(len-1,13),anchor=t.cut-(t.h-1)%len;
        double q[F][10]={};
        int recent[10]={},prior[10]={};
        for(int i=t.cut;i>=start;i--){
            int age=t.cut-i,x=d(i),s=a.history[i]%a.base,m=digit(s,a.length-1);
            int dist=0,same=0;
            for(int l=0;l<a.length;l++){
                int diff=ring(digit(s,l),digit(t.s,l));
                dist+=diff*diff;same+=!diff;
            }
            double decay=exp(-3.*age/len);
            if(!recent[x])recent[x]=age+1;else if(!prior[x])prior[x]=age+1;
            q[0][x]++;
            q[1][x]+=decay;
            q[2][x]+=(1+decay)/(1+dist);
            q[3][x]+=(1<<same)+(m==t.mid?3:0);
            q[4][mod(x+t.mid-m)]+=1./(1+ring(t.s%10,s%10));
            q[5][mod(x+ss-sumdigits(s))]+=decay;
            q[6][mod(x+t.mid-t.s%10-m+s%10)]+=1+decay;
            q[7][x]+=(1+decay)/(1+ring((age+t.h)%(w+3),0,w+3));
            q[8][x]+=1./(1+abs(ss-sumdigits(s)));
            q[9][x]+=(1+decay)/(1+abs(i-anchor));
            if(i-lag>=start){
                int v=d(i-lag);
                q[10][mod(x+d(t.cut)-v)]+=1./(1+dist);
                q[11][x]+=(1+decay)/(1+ring(v,d(t.cut))+ring(a.history[i-lag]%10,a.history[t.cut]%10));
            }
            if(i>start+1){
                int diff=0;
                for(int l=1;l<=2;l++)diff+=ring(d(i-l),d(t.cut+1-l));
                q[12][x]+=(1.+decay)/(1+diff*diff);
                q[13][mod(d(t.cut)+(x-d(i-1))*t.h)]+=decay;
            }
            q[16][mod(x+m-t.mid)]+=decay;
            q[17][x]+=(1.+decay)/(1+abs((x==m)-(x==t.mid))*8+abs(s%100-t.s%100));
            q[18][mod(x+digit(t.s,w%a.length)-digit(s,w%a.length))]+=1./(1+abs(ss-sumdigits(s)));
            q[19][x]+=(1+decay)*(1+(i%4==t.k)*3)/(1+ring(m,t.mid));
        }
        for(int x=0;x<10;x++){
            int old=recent[x]?recent[x]:len+1;
            q[14][x]=1./(1+abs(old+t.h-1-10));
            q[15][x]=1./(1+(old+t.h-1)%(prior[x]?prior[x]-old:10));
        }
        for(int f=0;f<F;f++){
            int id=(f*W+w)*V;
            uint64_t key=mix(seed+id*137ULL+t.i*16777259ULL+off*17737ULL);
            int ix[10];double y[10],total=0;
            for(int x=0;x<10;x++){
                ix[x]=x;y[x]=q[f][x]+unit(key)*1e-9;total+=q[f][x];
            }
            sort(ix,ix+10,[&](int x,int z){return y[x]>y[z];});
            auto& res=a.choices[t.i][p];
            res[id]=ix[0];res[id+1]=ix[1];res[id+2]=ix[9];
            for(int mode=3;mode<6;mode++){
                double best=-1e100;
                for(int x=0;x<10;x++){
                    double v=q[f][x]*10/(total+1.e-10);
                    double h=log(unit(key))/(mode==3?v+.1:mode==4?v*v+.05:1./(.1+v));
                    if(h>best){res[id+mode]=x;best=h;}
                }
            }
        }
    }
}
int main(){
    for(int n=3;n<=5;n++){
        Arm a;a.init(n,false);
        for(auto& t:a.slots)for(int p=0;p<a.missing;p++)predict(a,t,p);
        ofstream out(a.file("bank")+".bin",ios::binary);
        out.write((char*)a.choices.data(),a.choices.size()*sizeof(Bank));out.close();
        assert(out);cout<<n<<" "<<a.slots.size()<<" "<<a.missing*M<<"\n";
    }
}
