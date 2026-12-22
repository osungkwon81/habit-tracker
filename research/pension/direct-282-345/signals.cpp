#include "core.hpp"
void pool(const Ticket& t,int p){
    int div=p==0?10:powers[p],M=p==0?100:10,lo,cut=t.cut;
    auto d=[&](int i){assert(i>=1&&i<=cut);return hist[i]/div%M;};
    auto last=[](int v){return hist[v]%10;};
    auto ds=[](int x){int n=0;for(;x;x/=10)n+=x%10;return n;};
    for(int w=0;w<W;w++){
        int len=min(cut,periods[w]);lo=cut-len+1;
        int center=cut-((t.h-1)%len),target=t.u;
        double s[F][100]={};int gap[100]={},gap2[100]={};
        int phase=2+2*w,lag=1+(t.h-1)%min(13,len-1);
        int idx=cut-((t.h-1)%min(7,len));
        int lag2=1+(t.h-1)%min(5,len-1);
        for(int j=cut;j>=lo;j--){
            int age=cut-j,x=d(j),u=last(j),dist=ring(target,u,10);
            double decay=exp(-3.*age/len);
            if(!gap[x])gap[x]=age+1;else if(!gap2[x])gap2[x]=age+1;
            s[0][x]+=1;
            s[1][x]+=decay;
            s[2][x]+=(1.+decay)/(1+dist*dist);
            s[3][x]+=(u==target?10:0.1)+decay*0.1;
            s[4][mod(x+target-u,M)]+=0.3+decay;
            s[5][mod(x-target+u,M)]+=0.3+decay;
            s[6][x]+=(1.+decay)/(1+ring((age+t.h)%phase,0,phase));
            if(j-lag>=lo){
                int b=d(j-lag);
                s[7][x]+=(1.+decay)/(1+ring(b,d(cut),M)+ring(last(j-lag),last(cut),10));
                s[8][mod(x+d(cut)-b,M)]+=1./(1+dist);
                s[9][mod(x+d(center)-b,M)]+=1+decay;
            }
            if(j-lag2>=lo){
                int distance=0;
                for(int h=1;h<=lag2;h++)
                    distance+=ring(d(j-h),d(cut+1-h),M)+ring(last(j-h),last(cut+1-h),10);
                s[10][x]+=(0.5+decay)/(1+distance*distance);
            }
            s[11][x]+=1./(1+abs(ds(hist[j])-ds(hist[center])))+(u==target?0.2:0);
            if(j>lo){
                int step=mod(d(j)-d(j-1),M);
                s[12][mod(d(cut)+t.h*step,M)]+=decay;
                s[13][mod(x+last(idx)-last(j-1),M)]+=1./(1+dist);
            }
            s[14][x]+=1./(1+abs(j-center));
            if(p==0){
                int tens=x%10,hundreds=x/10;
                for(int v=0;v<10;v++){
                    s[15][10*v+tens]+=(1+decay)/(1+dist);
                    s[15][10*hundreds+v]+=(1+decay)/(1+ring(tens,v,10));
                }
            }else{
                int neighbour=hist[j]/powers[p-1]%10;
                s[15][x]+=1./(1+ring(neighbour,t.u,10)+dist);
            }
        }
        for(int x=0;x<M;x++){
            int g=gap[x]?gap[x]:len+1;
            s[16][x]=1./(1+abs(g+t.h-1-M));
            int delta=gap2[x]?gap2[x]-g:M;
            s[17][x]=1./(1+abs((g+t.h-1)%delta))+(gap2[x]?0.2:0);
        }
        for(int f=0;f<F;f++){
            int id=(f*W+w)*V;
            uint64_t z=randomKey(t.r,t.k,p,id);
            double total=0;
            int mx=-1,second=-1,mn=-1;
            double val[100];
            for(int j=0;j<M;j++){
                val[j]=s[f][j]+double(hash64(z+j)&0xFFFF)/65536.*1.e-9;
                if(mx<0||val[j]>val[mx]){second=mx;mx=j;}
                else if(second<0||val[j]>val[second])second=j;
                if(mn<0||val[j]<val[mn])mn=j;
                total+=s[f][j];
            }
            auto& v=bank[t.i][p];
            v[id]=mx;v[id+1]=second;v[id+2]=mn;
            for(int variant=3;variant<V;variant++){
                int best=-1;double hi=-1e100;
                for(int j=0;j<M;j++){
                    double u=((hash64(z+1000*variant+j)>>11)+0.5)/9007199254740992.;
                    double weight=s[f][j]*M/(total+1e-14);
                    double v1=variant==3?weight+0.10:variant==4?weight*weight+0.02:1./(0.25+weight);
                    double score=log(u)/v1;
                    if(score>hi){hi=score;best=j;}
                }
                assert(best>=0&&best<M);
                v[id+variant]=best;
            }
        }
    }
}
int main(){
    loadInputs();
    if(ifstream("signals.bin"))return 2;
    for(int r=START;r<=END;r++)for(int k=0;k<4;k++){
        Ticket t(r,k);for(int p=0;p<=5;p++)pool(t,p);
    }
    ofstream f("signals.bin",ios::binary);f.write((char*)bank,sizeof bank);f.close();
    assert(f);cout<<"Independent forecasts: "<<T<<" sets, "<<R<<" rules per output, 5 frozen origins."<<endl;
}
