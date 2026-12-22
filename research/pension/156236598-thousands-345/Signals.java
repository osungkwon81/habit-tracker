import java.util.*;

final class Signals {
    static final int K=4096, BASE=175000001, STEP=129, N=K*STEP, CUT=180000001;
    static final long SEED=156236598000L, NULL=2026121740000L;
    final Replay old=new Replay();
    final Features core=old.standard;
    final int[] h=old.h,keys=core.order;
    final int[][] scores=new int[K][10];
    final double[] t=new double[10];
    Signals(){System.arraycopy(core.s,0,scores,0,Features.K);Arrays.fill(h,-1);}
    static int p(int id){return id>=CUT?(id-CUT)/5/K:(id-BASE)/STEP;}
    static int q(int id){
        if(id>=CUT)return (id-CUT)/5%K;
        int x=p(id),j=(id-BASE)%STEP-1;
        if(j<0)return x;
        j/=4;
        return ((x/128+j+1)%32)*128+((x/16+1+j%7)%8)*16+((x/2+3*j+1)%8)*2+((x%2)^(j/16));
    }
    static int width(int id){return id>=CUT?2+(id-CUT)%5:10;}
    static int u(int id){int a=(id-BASE)%STEP-1;return id>=CUT?0:a<0?1:Features.A[a%4];}
    static int v(int id){int a=(id-BASE)%STEP-1;return id>=CUT?1:a<0?0:Features.B[a%4];}
    static String spec(int id){return id+","+Features.spec(p(id))+","+Features.spec(q(id))+","+width(id)+","+u(id)+","+v(id);}
    void prefix(int[] y,int r){
        Arrays.fill(h,-1);
        System.arraycopy(y,1,h,1,r-1);
    }
    void prepare(int r,int z){
        core.prepare(h,r,z%100);
        core.tie(r,z,SEED);
        for(int j=Features.K;j<K;j+=2){
            calc(r,z,j,0,scores[j]);
            for(int x=0;x<10;x++)scores[j+1][x]=-scores[j][x];
        }
    }
    int[] shift(int r,int z,int p,int amount){
        if(p<Features.K)return old.shifted(p,r,z%100,amount);
        int[] out=new int[10];calc(r,z,p,amount,out);return out;
    }
    void calc(int r,int z,int p,int offset,int[] out){
        int n=Math.min(r-1,Tens.WINDOWS[p/16%8]+offset),start=r-n;
        int a=z/100,b=z/10%10,c=z%10,m=p/2%8,lag=Tens.LAG[m];
        double decay=Math.exp(-(m%4)*1./n),w=1;
        Arrays.fill(t,0);
        for(int j=r-1;j>=start;j--,w*=decay){
            int d=h[j],e=Fixed.real[j],f=Tens.tens[j],g=Tens.end[j];
            int dist=Tens.dist(e,a)+Tens.dist(f,b)+Tens.dist(g,c);
            switch(p/128){
                case 24 -> t[d]+=w/(m<4?1+dist:(1+dist)*(1+dist));
                case 25 -> {if(m<4||Tens.dist(f,b)<=m%4)t[(10+d+a-e)%10]+=w;}
                case 26 -> {if(m<4||Tens.dist(g,c)<=m%4)t[(10+d+e-a)%10]+=w;}
                case 27 -> t[(30+d+e-a+(m<4?f-b+g-c:b-f+c-g))%10]+=w;
                case 28 -> {
                    if(j>1&&Three.five[j]==(m<4?1:0)){
                        int delta=switch(m%4){case 0->0;case 1->a-e;case 2->b-f;default->c-g;};
                        t[(10+d+delta)%10]+=w;
                    }
                }
                case 29 -> {
                    if(j-lag>=start){
                        int cost=Tens.dist((a+10-Fixed.real[r-lag])%10,(e+10-Fixed.real[j-lag])%10)
                            +Tens.dist((b+10-Tens.tens[r-lag])%10,(f+10-Tens.tens[j-lag])%10)
                            +Tens.dist((c+10-Tens.end[r-lag])%10,(g+10-Tens.end[j-lag])%10);
                        t[(10+d+h[r-lag]-h[j-lag])%10]+=1./(1+cost);
                    }
                }
                case 30 -> {
                    int tag=d==e?1:d==f?2:d==g?3:0;
                    for(int x=0;x<10;x++)if(tag==(x==a?1:x==b?2:x==c?3:0))t[x]+=w/(m<4?1:1+dist);
                }
                case 31 -> {
                    if(j>start){
                        int cost=Tens.dist(h[r-1],h[j-1])+Tens.dist(Fixed.real[r-1],Fixed.real[j-1])
                          +Tens.dist(Tens.tens[r-1],Tens.tens[j-1])+Tens.dist(Tens.end[r-1],Tens.end[j-1])+dist*(m%4);
                        t[d]+=1./(m<4?(1+cost):(1+cost)*(1+cost));
                    }
                }
            }
        }
        double mean=0,max=0;
        for(double x:t)mean+=x;mean/=10;
        for(double x:t)max=Math.max(max,Math.abs(x-mean));
        for(int j=0;j<10;j++)out[j]=(p%2==0?1:-1)*(max<1e-10?0:(int)Math.round((t[j]-mean)*1024/max));
    }
    int shortlist(int[] a,int width){
        if(width==10)return 1023;
        int mask=0;
        for(int i=0;i<width;i++){
            int best=-1,val=Integer.MIN_VALUE;
            for(int d=0;d<10;d++)if((mask>>d&1)==0&&16*a[d]+keys[d]>val){best=d;val=16*a[d]+keys[d];}
            mask|=1<<best;
        }
        return mask;
    }
    int pick(int[] a,int[] b,int u,int v,int keep){
        int best=-1,val=Integer.MIN_VALUE;
        for(int j=0;j<10;j++)if((keep>>j&1)!=0){
            int x=(a[j]*u+b[j]*v)*16+keys[j];
            if(x>val){val=x;best=j;}
        }
        return best;
    }
    int pick(int id){
        int[] a=scores[p(id)];
        return pick(a,scores[q(id)],u(id),v(id),shortlist(a,width(id)));
    }
}
