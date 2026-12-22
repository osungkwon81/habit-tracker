import java.util.*;

final class Digits {
    static final int F=48, K=F*128, BLEND=270000001, STEP=4*F+1, N=K*STEP, CUT=280000001, WIDTHS=6;
    static final long TIE=180723005000L,SIM=2026121850000L;
    static final int[] weightsA={3,1,1,1},weightsB={1,1,3,-1};
    static int p(int id){return id>=CUT?(id-CUT)/WIDTHS/K:(id-BLEND)/STEP;}
    static int q(int id){
        if(id>=CUT)return (id-CUT)/WIDTHS%K;
        int x=p(id),j=(id-BLEND)%STEP-1;
        if(j<0)return x;
        j/=4;
        return ((x/128+j+1)%F)*128+((x/16+1+j%7)%8)*16+((x/2+3*j+1)%8)*2+((x%2)^(j/(F/2)));
    }
    static int width(int id){return id>=CUT?2+(id-CUT)%WIDTHS:10;}
    static int u(int id){int a=(id-BLEND)%STEP-1;return id>=CUT?0:a<0?1:weightsA[a%4];}
    static int v(int id){int a=(id-BLEND)%STEP-1;return id>=CUT?1:a<0?0:weightsB[a%4];}
    static String spec(int id){return id+","+Features.spec(p(id))+","+Features.spec(q(id))+","+width(id)+","+u(id)+","+v(id);}
    static int cutId(int p,int q,int k){return CUT+(p*K+q)*WIDTHS+k;}
    final Signals old=new Signals();
    final int[] keys=old.keys,h=old.h;
    final double[] t=new double[10];
    final int[][] s=new int[K][10];
    Digits(){System.arraycopy(old.scores,0,s,0,Signals.K);}
    void prefix(int[] y,int r){old.prefix(y,r);}
    void tie(int r,int suffix,long seed){old.core.tie(r,suffix,seed);}
    void prepare(int r,int suffix){
        old.prepare(r,suffix%1000);
        tie(r,suffix,TIE);
        for(int j=Signals.K;j<K;j+=2){
            calc(r,suffix,j,0,s[j]);
            for(int x=0;x<10;x++)s[j+1][x]=-s[j][x];
        }
    }
    int[] shift(int r,int z,int p,int offset){
        if(p<Signals.K)return old.shift(r,z%1000,p,offset);
        int[] a=new int[10];calc(r,z,p,offset,a);return a;
    }
    static int rank(int[] h,int last,int lo,int x){
        int seen=0;
        for(int i=last;i>=lo&&h[i]!=x;i--)seen|=1<<h[i];
        return Integer.bitCount(seen);
    }
    static int ring(int a,int b){int d=Math.abs(a-b);return Math.min(d,10-d);}
    static int dir(int a,int b){return Integer.signum(a-b);}
    static int piece(int z,int k){return switch(k%4){case 0->z/1000;case 1->z/100%10;case 2->z/10%10;default->z%10;};}
    static int tag(int x,int a,int b,int c,int d){return x==a?1:x==b?2:x==c?3:x==d?4:0;}
    void calc(int r,int z,int p,int offset,int[] out){
        int n=Math.min(r-1,Tens.WINDOWS[p/16%8]+offset),start=r-n;
        int a=z/1000,b=z/100%10,c=z/10%10,d=z%10;
        int m=p/2%8,lag=Tens.LAG[m],kind=p/128;
        int[] seen=Four.truth;
        double weight=1,decay=Math.exp(-(m%4)*1./n);
        Arrays.fill(t,0);
        for(int j=r-1;j>=start;j--,weight*=decay){
            int y=h[j],e=Three.digits[j],f=Fixed.real[j],g=Tens.tens[j],i=Tens.end[j];
            int dist=ring(a,e)+ring(b,f)+ring(c,g)+ring(d,i);
            switch(kind){
                case 32 -> t[y]+=weight/(m<4?1+dist:(1+dist)*(1+dist));
                case 33 -> {if(ring(e,a)<=m%4)t[y]+=m<4?1:1./(r-j);}
                case 34 -> t[(10+y+(m<4?a-e:e-a))%10]+=weight;
                case 35 -> t[(40+y+e-a+f-b+(m<4?g-c+i-d:c-g+d-i))%10]+=weight;
                case 36 -> {
                    int prev=tag(y,e,f,g,i);
                    for(int x=0;x<10;x++)if(tag(x,a,b,c,d)==prev)t[x]+=weight/(m<4?1:1+dist);
                }
                case 37 -> {
                    if(j>start){
                        int from=piece(seen[j-1],m),now=piece(seen[r-1],m);
                        if(m<4)t[y]+=weight/(1+ring(from,now));
                        else t[(10+y+now-from)%10]+=weight;
                    }
                }
                case 38 -> {
                    if(j>=start+lag){
                        int cost=0;
                        for(int k=0;k<4;k++)cost+=ring((10+piece(z,k)-piece(seen[r-lag],k))%10,
                            (10+piece(seen[j],k)-piece(seen[j-lag],k))%10);
                        t[(10+y+h[r-lag]-h[j-lag])%10]+=1./(1+cost);
                    }
                }
                case 39 -> {
                    if(j>1&&(Four.b[j]==4)==(m<4)){
                        int diff=switch(m%4){case 1->a-e;case 2->b-f;case 3->d-i;default->0;};
                        t[(10+y+diff)%10]+=weight;
                    }
                }
                case 40 -> {
                    if(j>=start+2*lag){
                        int v1=(10+h[r-lag]-h[r-2*lag])%10,v2=(10+h[j-lag]-h[j-2*lag])%10;
                        t[(10+y+h[r-lag]-h[j-lag])%10]+=1./(1+ring(v1,v2));
                    }
                }
                case 41 -> {
                    if(j>=start+lag){
                        int k=m%4,x=piece(seen[j-lag],k),q=piece(seen[r-lag],k);
                        t[(10+y+(m<4?q-x:x-q))%10]+=1./(1+dist);
                    }
                }
                case 42 -> {
                    if(j>=start+lag+1){
                        int delta=(10+h[j-1]-piece(seen[j-1-lag],m))%10;
                        int recent=(10+h[r-1]-piece(seen[r-1-lag],m))%10;
                        t[(10+y+piece(seen[r-lag],m)-piece(seen[j-lag],m))%10]+=1./(1+ring(delta,recent));
                    }
                }
                case 43 -> {
                    int depth=2+m%4;
                    if(j>=start+depth+1){
                        int cost=0;
                        for(int t1=1;t1<=depth;t1++)if(dir(h[r-t1],h[r-t1-1])!=dir(h[j-t1],h[j-t1-1]))cost+=depth-t1+1;
                        t[y]+=1./(1+cost+(m>=4?dist:0));
                    }
                }
                case 44 -> {
                    if(j>=start+lag){
                        int x=piece(seen[j],m),q=piece(z,m);
                        if(m<4)t[h[j-lag]]+=weight/(1+ring(x,q));
                        else t[y]+=weight/(1+ring(Three.digits[j-lag],Three.digits[r-lag]));
                    }
                }
                case 45 -> {
                    int sum=(m<4?Math.abs(a+b+c+d-e-f-g-i):ring((a+b+c+d)%10,(e+f+g+i)%10));
                    t[y]+=weight/(1+sum*sum);
                }
                case 46 -> {if(j>1&&Four.b[j]>=m%4+1)t[y]+=m<4?1:1./(r-j);}
                case 47 -> {
                    if(j>=start+2){
                        int prior=rank(h,j-2,start,h[j-1]),now=rank(h,r-2,start,h[r-1]);
                        int pos=rank(h,j-1,start,y);
                        for(int x=0;x<10;x++)if(rank(h,r-1,start,x)==pos)t[x]+=weight/(1+Math.abs(prior-now)*(m<4?1:3));
                    }
                }
            }
        }
        double mean=0,max=0;
        for(double x:t)mean+=x;mean/=10;
        for(double x:t)max=Math.max(max,Math.abs(x-mean));
        for(int j=0;j<10;j++)out[j]=(p%2==0?1:-1)*(max<1e-10?0:(int)Math.round((t[j]-mean)*1024/max));
    }
    int shortlist(int id){return old.shortlist(s[p(id)],width(id));}
    int choose(int id,int mask){return old.pick(s[p(id)],s[q(id)],u(id),v(id),mask);}
    int pick(int id){return choose(id,shortlist(id));}
}
