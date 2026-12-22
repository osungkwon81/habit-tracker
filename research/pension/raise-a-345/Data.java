import java.io.*;
import java.nio.file.*;
import java.time.*;
import java.util.*;

final class Data {
    static final int N=346,P=5,S=4,E=192;
    static final int[] pow={1,10,100,1000,10000,100000,1000000};
    static final int[] real=new int[N],group=new int[N],slot=new int[N],dates=new int[E],level=new int[N];
    static final int[][] base=new int[N][S];
    static final int[][][] digit=new int[N][S][6];
    static int match(int x,int y){
        int n=0;
        for(int j=1;j<=6&&x%pow[j]==y%pow[j];j++)n++;
        return n;
    }
    static void load()throws Exception{
        var src=Files.readAllLines(Path.of("baseline.csv"));
        if(src.size()!=N)throw new IOException("Incomplete baseline");
        int n=0;
        for(int r=1;r<N;r++){
            String[] v=src.get(r).split(",",-1);
            if(Integer.parseInt(v[0])!=r)throw new IOException("Round "+r);
            real[r]=Integer.parseInt(v[2]);group[r]=Integer.parseInt(v[1]);
            if(r==1)continue;
            int used=0,high=0;
            for(int k=0;k<4;k++){
                int x=base[r][k]=Integer.parseInt(v[k+3]);used|=1<<(x%10);
                for(int p=0;p<6;p++)digit[r][k][p]=x/pow[p]%10;
                high=Math.max(high,match(x,real[r]));
                if((k==1||k==3)&&high!=Integer.parseInt(v[k==1?7:8]))throw new IOException("Grade "+r);
            }
            if(Integer.bitCount(used)!=4)throw new IOException("Duplicated endings");
            slot[r]=Integer.parseInt(v[9])-1;level[r]=high;
            if(high>0){
                if(match(base[r][slot[r]],real[r])!=high)throw new IOException("Wrong slot");
                dates[n++]=r;
            }
        }
        if(n!=E)throw new IOException("Missing eligible events");
    }
    static int[] synthetic(int seed){
        var rng=new SplittableRandom(20261218650000L+seed);
        int[] b=new int[N];
        for(int r=1;r<N;r++){
            int m=level[r];
            if(m==6){b[r]=real[r];continue;}
            if(m==0){b[r]=rng.nextInt(100000)*10+real[r]%10;continue;}
            int x=base[r][slot[r]],a=x/pow[m]%10,d=(a+1+rng.nextInt(9))%10;
            b[r]=x%pow[m]+pow[m]*d+pow[m+1]*rng.nextInt(pow[5-m]);
            if(match(x,b[r])!=m)throw new IllegalStateException("Null baseline mismatch");
        }
        return b;
    }
    static Instant stop()throws Exception{return Instant.parse(Files.readAllLines(Path.of("times.txt")).get(1));}
    static BufferedWriter create(String name)throws Exception{return Files.newBufferedWriter(Path.of(name),StandardOpenOption.CREATE_NEW);}
    static String join(int... a){
        var j=new StringJoiner(",");for(int v:a)j.add(Integer.toString(v));return j.toString();
    }
}
final class Signals {
    static final int[] WINDOW={8,16,32,52,90,156},LAGS={1,2,5,13};
    static final int M=24*48;
    static int mod(int x){return Math.floorMod(x,10);}
    static int ring(int x,int y){int d=Math.abs(x-y);return Math.min(d,10-d);}
    final int[][] h=new int[Data.N][6],sum=new int[Data.N][7],used=new int[Data.N][7];
    final int[] key=new int[10],hereSum=new int[7],hereMask=new int[7],score=new int[10];
    final double[] t=new double[10];
    int r,p,k,b;
    int[] a;
    void history(int[] truth,int limit){
        for(int j=1;j<=limit;j++){
            int x=truth[j];
            for(int q=0;q<6;q++){
                int d=h[j][q]=x%10;x/=10;
                sum[j][q+1]=sum[j][q]+d;used[j][q+1]=used[j][q]|1<<d;
            }
        }
    }
    void bind(int round,int set,int place,long seed){
        r=round;p=place;k=set;a=Data.digit[r][k];b=a[p];
        for(int i=0;i<6;i++){
            hereSum[i+1]=hereSum[i]+a[i];
            hereMask[i+1]=hereMask[i]|1<<a[i];
        }
        var rng=new SplittableRandom(seed+r*1000003L+(k+1)*37L+p*13L);
        for(int i=0;i<10;i++)key[i]=i;
        for(int i=9;i>0;i--){int j=rng.nextInt(i+1),tmp=key[j];key[j]=key[i];key[i]=tmp;}
    }
    static final long TIE=65425947030636L;
    void compute(int s,int shift){
        int family=s/48,m=s/2%4,lag=LAGS[m],n=Math.min(r-1,WINDOW[s/8%6]+shift),lo=r-n;
        double factor=Math.exp(-m*1.0/n),w=1;
        Arrays.fill(t,0);
        if(family==1){
            for(int d=0;d<10;d++){
                int end=r-1;
                while(end>=lo&&h[end][p]!=d)end--;
                int prev=end-1;
                while(prev>=lo&&h[prev][p]!=d)prev--;
                int gap=r-end;
                t[d]=m==0?gap:m==1?-Math.abs(gap-10):m==2?-Math.abs(gap-(end-prev)):-Math.abs(gap-5);
            }
        }else for(int j=r-1;j>=lo;j--,w*=factor){
            int d=h[j][p],old=Data.digit[j][k][p];
            switch(family){
                case 0-> t[d]+=w;
                case 2->{int cut=Math.max(1,n*(m+1)/6);t[d]+=j>=r-cut?n-cut:-cut;}
                case 3->{if((r-j)%lag==0)t[d]+=1./(r-j);}
                case 4->{if(j>=lo+lag)t[d]+=1./(1+ring(h[r-lag][p],h[j-lag][p]));}
                case 5->{if(j>=lo+lag)t[mod(d+h[r-lag][p]-h[j-lag][p])]+=w;}
                case 6->{
                    if(j>=lo+m+2){
                        int dist=0;for(int q=1;q<=m+2;q++)dist+=ring(h[j-q][p],h[r-q][p]);
                        t[d]+=1./(1+dist);
                    }
                }
                case 7->{
                    if(j>=lo+m+3){
                        int diff=0;
                        for(int q=1;q<=m+2;q++)if(Integer.signum(h[j-q][p]-h[j-q-1][p])!=Integer.signum(h[r-q][p]-h[r-q-1][p]))diff++;
                        t[d]+=1./(1+diff);
                    }
                }
                case 8->{if(ring(a[0],h[j][0])<=m)t[d]+=w;}
                case 9-> t[mod(d+(m<2?1:-1)*(a[p-1]-h[j][p-1]))]+=w;
                case 10->{
                    int dist=0;
                    for(int q=0;q<p;q++)dist+=ring(a[q],h[j][q]);
                    t[d]+=w/(m<2?1+dist:(1+dist)*(1+dist));
                }
                case 11->t[mod(d+(m<2?1:-1)*(hereSum[p]-sum[j][p]))]+=w;
                case 12->{if(j>1)t[mod(b+d-old)]+=w;}
                case 13->{if(j>1&&ring(b,old)<=m)t[d]+=w;}
                case 14->{if(j>1)t[mod(b+d-old)]+=w/(1+ring(a[0],Data.digit[j][k][0]));}
                case 15->{
                    if(j>1&&Data.digit[j][k][0]==h[j][0]){
                        if(m<2)t[mod(b+d-old)]+=w;else t[d]+=w;
                    }
                }
                case 16->{
                    if(j>=lo+lag+1){
                        int past=mod(h[j-lag][p]-Data.digit[j-lag][k][p]);
                        int now=mod(h[r-lag][p]-Data.digit[r-lag][k][p]);
                        t[mod(b+d-old)]+=1./(1+ring(past,now));
                    }
                }
                case 17->{
                    int repeat=(used[j][p]>>d)&1;
                    for(int x=0;x<10;x++)if(((hereMask[p]>>x)&1)==repeat)t[x]+=w;
                }
                case 18->{
                    if(j>=lo+2*lag){
                        int prev=mod(h[j-lag][p]-h[j-2*lag][p]);
                        int next=mod(h[r-lag][p]-h[r-2*lag][p]);
                        t[mod(d+h[r-lag][p]-h[j-lag][p])]+=1./(1+ring(prev,next));
                    }
                }
                case 19->{
                    if(j>=lo+lag)t[d]+=1./(1+ring(h[r-lag][p-1],h[j-lag][p-1]));
                }
                case 20->{
                    int gap=Math.abs(hereSum[6]-b-sum[j][6]+d);
                    t[d]+=w/(1+gap);
                }
                case 21->{
                    if(j>=lo+lag){
                        int x=mod(h[j][p-1]-h[j-lag][p-1]);
                        int y=mod(a[p-1]-h[r-lag][p-1]);
                        t[mod(d+h[r-lag][p]-h[j-lag][p])]+=1./(1+ring(x,y));
                    }
                }
                case 22->{if(j>1)t[mod(b+(m<2?1:-1)*ring(d,old))]+=w;}
                case 23->{
                    int q=p==5?0:p+1;
                    t[mod(d+a[p-1]-h[j][p-1]+(m<2?1:-1)*(a[q]-h[j][q]))]+=w;
                }
            }
        }
        double mean=0,scale=0;
        for(double x:t)mean+=x;mean/=10;
        for(double x:t)scale=Math.max(scale,Math.abs(x-mean));
        for(int d=0;d<10;d++)score[d]=scale<1e-10?0:(int)Math.round((t[d]-mean)*1024/scale);
    }
    int code(int sign){
        int value=score[b]*sign*16+key[b],best=-1_000_000,first=-1,above=0;
        for(int d=0;d<10;d++){
            int v=score[d]*sign*16+key[d];
            if(v>best){best=v;first=d;}
            if(v>value)above++;
        }
        return 10*above+first;
    }
    int predict(int rule,int shift){
        if(rule==0)return b;
        int index=(rule-1)/10,n=(rule-1)%10+1;
        compute(index,shift);
        int v=code(index%2==0?1:-1);
        return v/10>=10-n?v%10:b;
    }
}
