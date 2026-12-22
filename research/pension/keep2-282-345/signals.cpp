#include "engine.hpp"
void build(const Ticket& t,int p){
    const int off=p<4?2+p:p==4?2:4;
    int n=p<4?10:100;
    auto d=[&](int i){assert(i>0&&i<=t.cut);return history[i]/scale[off]%n;};
    for(int w=0;w<W;w++){
        int len=min(t.cut,span[w]),a=t.cut-len+1;
        int lag=1+(t.h-1)%min(len-1,13),anchor=t.cut-(t.h-1)%len;
        double score[P][100]={};
        int recent[100]={},prior[100]={};
        for(int j=t.cut;j>=a;j--){
            int age=t.cut-j,x=d(j),y=history[j]%100,m=y/10,u=y%10;
            int dt=gap(m,t.t,10),du=gap(u,t.u,10);
            double rec=exp(-3.*age/len);
            if(!recent[x])recent[x]=age+1;else if(!prior[x])prior[x]=age+1;
            score[0][x]++;
            score[1][x]+=rec;
            score[2][x]+=(1+rec)/(1+dt*dt+du*du);
            score[3][x]+=(m==t.t?3.:0.1)+(u==t.u?2.:0.1)+(y==t.end()?20:0);
            score[4][mod(x+t.t-m,n)]+=1./(1+du);
            score[5][mod(x+t.t+t.u-m-u,n)]+=rec;
            score[6][mod(x+t.t-t.u-m+u,n)]+=1+rec;
            score[7][x]+=(1+rec)/(1+gap((age+t.h)%(w+3),0,w+3));
            score[8][x]+=1./(1+abs((m==u)-(t.t==t.u))*5+abs((m+u)-(t.t+t.u)));
            score[9][x]+=(1+rec)/(1+abs(j-anchor));
            if(j-lag>=a){
                int prev=d(j-lag);
                score[10][mod(x+d(t.cut)-prev,n)]+=1./(1+dt+du);
                score[11][x]+=(1+rec)/(1+gap(prev,d(t.cut),n)+gap(history[j-lag]%100,history[t.cut]%100,100));
            }
            if(j>a+1){
                int diff=0;
                for(int l=1;l<=2;l++)diff+=gap(d(j-l),d(t.cut+1-l),n)+gap(history[j-l]%10,history[t.cut+1-l]%10,10);
                score[12][x]+=(1.+rec)/(1+diff*diff);
                score[13][mod(d(t.cut)+(x-d(j-1))*t.h,n)]+=rec;
            }
        }
        for(int x=0;x<n;x++){
            int old=recent[x]?recent[x]:len+1;
            score[14][x]=1./(1+abs(old+t.h-1-n));
            score[15][x]=1./(1+abs((old+t.h-1)%(prior[x]?prior[x]-old:n)));
        }
        for(int tpe=0;tpe<P;tpe++){
            int id=(tpe*W+w)*V;
            uint64_t key=mix64(seed+id*137ULL+t.idx*16777259ULL+p*17737ULL);
            int top=-1,second=-1,low=-1;
            double val[100],total=0;
            for(int j=0;j<n;j++){
                val[j]=score[tpe][j]+(mix64(key+j)&0xffffU)*1.e-14;
                if(top<0||val[j]>val[top]){second=top;top=j;}
                else if(second<0||val[j]>val[second])second=j;
                if(low<0||val[j]<val[low])low=j;
                total+=score[tpe][j];
            }
            auto& row=predictions[t.idx][p];
            row[id]=top;row[id+1]=second;row[id+2]=low;
            for(int mode=3;mode<=5;mode++){
                double high=-1.e100;int chosen=0;
                for(int j=0;j<n;j++){
                    double q=score[tpe][j]*n/(total+1.e-10);
                    double u=((mix64(key+mode*113+j)>>11)+1.)/9007199254740994.;
                    double value=log(u)/(mode==3?q+.1:mode==4?q*q+.05:1./(.1+q));
                    if(value>high){chosen=j;high=value;}
                }
                row[id+mode]=chosen;
            }
        }
    }
}
int main(){
    load(false);if(ifstream("features.dat"))return 2;
    for(int r=31;r<=345;r++)for(int k=0;k<4;k++)for(int p=0;p<6;p++)build(Ticket(r,k),p);
    ofstream f("features.dat",ios::binary);f.write((char*)predictions,sizeof predictions);f.close();
    assert(f);cout<<N<<" tickets, "<<6*M<<" signals each\n";
}
