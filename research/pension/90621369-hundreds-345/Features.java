import java.util.*;
final class Features {
    static final int K=3072, BASE=110000001, STEP=97, N=K*STEP, CUT=120000001;
    static final long TIE=90621369000L, SIM=2026121730000L;
    final Tens.Frame f=new Tens.Frame();
    final int[][] s=new int[K][10];
    final int[] order=f.order;
    final double[] t=f.t;
    static final int[] A={3,1,1,1},B={1,1,3,-1};
    Features(){System.arraycopy(f.score,0,s,0,Tens.K);}
    static int p(int id){return id>=CUT?(id-CUT)/5/K:(id-BASE)/STEP;}
    static int q(int id){
        if(id>=CUT)return (id-CUT)/5%K;
        int p=p(id),j=((id-BASE)%STEP-1);
        if(j<0)return p;
        j/=4;
        return ((p/128+1+j)%24)*128+((p/16+1+j%7)%8)*16+((p/2+1+j*3)%8)*2+((p%2)^(j/12));
    }
    static int size(int id){return id>=CUT?2+(id-CUT)%5:10;}
    static String spec(int v){return (v/128)+","+Tens.WINDOWS[v/16%8]+","+v/2%8+","+v%2;}
    static String settings(int id){
        int a=(id-BASE)%STEP-1;
        return id+","+spec(p(id))+","+spec(q(id))+","+size(id)+","+(id>=CUT?0:a<0?1:A[a%4])+","+(id>=CUT||a<0?0:B[a%4]);
    }
    void tie(int r,int z,long seed){f.tie(seed,r,z);}
    void prepare(int[] h,int r,int z){
        f.prepare(h,r,z%10);tie(r,z,TIE);
        for(int i=Tens.K;i<K;i+=2)extra(h,r,z,i,Tens.WINDOWS[i/16%8]);
    }
    void extra(int[] h,int r,int z,int idx,int window){
        int k=idx/128,m=idx/2%8,n=Math.min(r-1,window),start=r-n;
        int a=z/10,b=z%10,gap=Tens.LAG[m];
        Arrays.fill(t,0);
        double v=1,decay=Math.exp(-(m%4)*1./n);
        for(int j=r-1;j>=start;j--,v*=decay){
            int d=h[j],u=Tens.tens[j],e=Tens.end[j];
            switch(k){
                case 16 -> {
                    int cost=Tens.dist(a,u)+Tens.dist(b,e);
                    t[d]+=v/(m<4?1+cost:(1+cost)*(1+cost));
                }
                case 17 -> {if(Tens.dist(a,u)<=m%4)t[d]+=m<4?1:1./(r-j);}
                case 18 -> t[(10+d+(m<4?a-u:u-a))%10]+=v;
                case 19 -> t[(20+d+u-a+(m<4?e-b:b-e))%10]+=v;
                case 20 -> {
                    int key=d==u?0:d==e?1:2;
                    for(int x=0;x<10;x++)if((x==a?0:x==b?1:2)==key)t[x]+=v*(m<4?1:(u==e)==(a==b)?1:0);
                }
                case 21 -> {
                    if(j>1&&Fixed.six[j]==(m<4?1:0)){
                        int x=switch(m%4){case 1->(10+d+a-u)%10;case 2->(10+d+b-e)%10;default->d;};
                        t[x]+=m%4==3?1./(r-j):1;
                    }
                }
                case 22 -> {
                    if(j-gap>=start){
                        int x=(10+h[r-gap]+d-h[j-gap])%10;
                        int cost=Tens.dist((10+u-Tens.tens[j-gap])%10,(10+a-Tens.tens[r-gap])%10)
                            +Tens.dist((10+e-Tens.end[j-gap])%10,(10+b-Tens.end[r-gap])%10);
                        t[x]+=1./(1+cost);
                    }
                }
                case 23 -> {
                    if(j>start){
                        int cost=Tens.dist(h[j-1],h[r-1])+Tens.dist(Tens.tens[j-1],Tens.tens[r-1])+Tens.dist(Tens.end[j-1],Tens.end[r-1])
                            +(m%4)*(Tens.dist(u,a)+Tens.dist(e,b));
                        t[d]+=m<4?1./(1+cost):1./((1+cost)*(1+cost));
                    }
                }
            }
        }
        double mean=0,peak=0;
        for(double x:t)mean+=x;mean/=10;
        for(double x:t)peak=Math.max(peak,Math.abs(x-mean));
        for(int x=0;x<10;x++){
            int a1=peak<1e-10?0:(int)Math.round((t[x]-mean)*1024/peak);
            s[idx][x]=a1;s[idx+1][x]=-a1;
        }
    }
    int mask(int id){
        if(id<CUT)return 1023;
        int[] v=s[p(id)];int keep=0;
        for(int i=0;i<size(id);i++){
            int best=-1,peak=Integer.MIN_VALUE;
            for(int x=0;x<10;x++)if((keep>>x&1)==0){
                int z=v[x]*16+order[x];if(z>peak){peak=z;best=x;}
            }
            keep|=1<<best;
        }
        return keep;
    }
    int choose(int id,int keep){
        int[] u=s[p(id)],v=s[q(id)];int mode=(id-BASE)%STEP-1;
        int a=id>=CUT?0:mode<0?1:A[mode%4],b=id>=CUT?1:mode<0?0:B[mode%4];
        int best=-1,peak=Integer.MIN_VALUE;
        for(int x=0;x<10;x++)if((keep>>x&1)!=0){
            int z=(u[x]*a+v[x]*b)*16+order[x];if(z>peak){peak=z;best=x;}
        }
        return best;
    }
    int pick(int id){return choose(id,mask(id));}
}
