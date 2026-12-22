import java.util.*;
import java.time.*;
import java.nio.file.*;
import java.io.*;

final class Head {
    static final int N=346, F=32,K=F*128;
    static final int[] WINDOWS={8,12,16,24,32,52,90,156},LAG={1,2,3,4,5,7,9,13};
    static final long NORMAL=20261218060001L,ALT=20261218130000L,SIM=20261218590000L;
    static final int[][][] sets=new int[2][N][4],prior=new int[2][N][2];
    static final int[] y=new int[N],group=new int[N],suffix=new int[N],dates=new int[10],slot=new int[10],sum=new int[N],mask=new int[N];
    static final int[][] pos=new int[5][N];
    static final int[] eligible={0,0},pair={0,0},s82=new int[4],s86=new int[4],s63=new int[3];
    static final boolean[][] good=new boolean[2][1024],rise=new boolean[2][1024];
    static final int[][] hits=new int[2][1024];
    static int mod(int d){return Math.floorMod(d,10);}
    static int dist(int x,int y){int d=Math.abs(x-y);return Math.min(d,10-d);}
    static int rank(int[] h,int last,int lo,int x){
        int seen=0;
        for(int j=last;j>=lo&&h[j]!=x;j--)seen|=1<<h[j];
        return Integer.bitCount(seen);
    }
    static boolean asc(int bits,int[] seg,boolean strict){
        int prev=-1;
        for(int m:seg){int k=Integer.bitCount(bits&m);if(k<prev||k==prev&&strict)return false;prev=k;}
        return true;
    }
    static void init()throws Exception{
        var lines=Files.readAllLines(Path.of("locked.csv"));int ix=0;
        if(lines.size()!=N)throw new IOException("Incomplete history");
        for(int r=1;r<N;r++){
            String[] a=lines.get(r).split(",",-1);
            if(Integer.parseInt(a[0])!=r)throw new IOException("Missing round "+r);
            group[r]=Integer.parseInt(a[1]);int t=Integer.parseInt(a[2]);
            y[r]=t/100000;suffix[r]=t%100000;
            for(int i=0,m=1;i<5;i++,m*=10){
                int d=pos[i][r]=suffix[r]/m%10;sum[r]+=d;mask[r]|=1<<d;
            }
            if(r==1)continue;
            for(int arm=0;arm<2;arm++){
                int base=3+arm*6;
                for(int k=0;k<4;k++)sets[arm][r][k]=Integer.parseInt(a[base+k]);
                for(int k=0;k<2;k++)prior[arm][r][k]=Integer.parseInt(a[base+4+k]);
            }
            if(prior[0][r][1]<5&&prior[1][r][1]<5)continue;
            int bit=1<<ix;dates[ix]=r;slot[ix]=-1;
            for(int arm=0;arm<2;arm++)for(int k=0;k<4;k++)if(sets[arm][r][k]==suffix[r]){
                if(slot[ix]!=-1&&slot[ix]!=k)throw new IOException("Different set position");
                slot[ix]=k;eligible[arm]|=bit;
                if(k<2)pair[arm]|=bit;
            }
            s82[(r-18)/82]|=bit;s86[(r-2)/86]|=bit;
            if(r>=157)s63[(r-157)/63]|=bit;
            ix++;
        }
        if(ix!=10||eligible[0]!=1023||eligible[1]!=751||pair[0]!=139||pair[1]!=139)
            throw new IOException("Eligibility mismatch");
        for(int a=0;a<2;a++)for(int z=0;z<1024;z++){
            int h=z&eligible[a],p=z&pair[a];hits[a][z]=Integer.bitCount(h);
            rise[a][z]=asc(h,s82,true)&&asc(h,s86,true)&&asc(h,s63,true);
            good[a][z]=rise[a][z]&&p==pair[a]&&asc(p,s82,false)&&asc(p,s86,false)&&asc(p,s63,false);
        }
    }
    static int[] simulation(int i){
        var rng=new SplittableRandom(SIM+i);
        int[] x=new int[N];for(int j=1;j<N;j++)x[j]=rng.nextInt(10);
        return x;
    }
    static Instant end()throws Exception{return Instant.parse(Files.readAllLines(Path.of("times.txt")).get(1));}
    static BufferedWriter create(String name)throws Exception{return Files.newBufferedWriter(Path.of(name),StandardOpenOption.CREATE_NEW);}
    static String join(int... a){
        StringJoiner join=new StringJoiner(",");for(int i:a)join.add(Integer.toString(i));return join.toString();
    }
    static int[] tie(int r,int z,long seed){
        var rng=new SplittableRandom(seed+1000003L*r+37L*z);
        int[] keys={0,1,2,3,4,5,6,7,8,9};
        for(int j=9;j>0;j--){int i=rng.nextInt(j+1),v=keys[j];keys[j]=keys[i];keys[i]=v;}
        return keys;
    }
    final int[] h=new int[N],current=new int[5];
    final double[] t=new double[10];
    int total,seen,r,tail;
    void bind(int[] truth,int round,int z){
        r=round;tail=z;total=seen=0;
        Arrays.fill(h,-1);System.arraycopy(truth,1,h,1,r-1);
        for(int j=0;j<5;j++){int d=current[j]=z%10;z/=10;total+=d;seen|=1<<d;}
    }
    void eval(int p,int shift,int[] out){
        int g=p/128,n=Math.min(r-1,WINDOWS[p/16%8]+shift),lo=r-n,m=p/2%8,lag=LAG[m],idx=m%5;
        double decay=Math.exp(-(m%4)*1./n),w=1;
        Arrays.fill(t,0);
        if(g==1){
            for(int d=0;d<10;d++){
                int last=r-1;
                while(last>=lo&&h[last]!=d)last--;
                int earlier=last-1;
                while(earlier>=lo&&h[earlier]!=d)earlier--;
                int gap=r-last;
                t[d]=m<4?-Math.abs(gap-LAG[m+3]):-(double)Math.abs(gap-(last-earlier))/(1+Math.abs(gap-LAG[m]));
            }
        }else for(int j=r-1;j>=lo;j--,w*=decay){
            int d=h[j];
            if(g>=8&&g<=12){
                int delta=dist(current[g-8],pos[g-8][j]);
                if(delta<=m%4)t[d]+=m<4?w:1./(1+r-j);
            }else if(g>=13&&g<=17){
                int a=g-13,delta=current[a]-pos[a][j];
                t[mod(d+(m<4?delta:-delta))]+=w;
            }else if(g>=18&&g<=22){
                if(j<=lo+lag)continue;
                int a=g-18,delta=mod(h[j-1]-pos[a][j-1-lag]),cur=mod(h[r-1]-pos[a][r-1-lag]);
                t[mod(d+pos[a][r-lag]-pos[a][j-lag])]+=1./(1+dist(delta,cur));
            }else switch(g){
                case 0 -> t[d]+=m<4?w:1./(1+(r-j-1)*(m-3)*0.25);
                case 2 -> {if(j>=lo+lag)t[d]+=1./(1+dist(h[r-lag],h[j-lag]));}
                case 3 -> {
                    int depth=2+m%4;
                    if(j>=lo+depth){
                        int cost=0;
                        for(int k=1;k<=depth;k++)cost+=dist(h[j-k],h[r-k])*(m<4?1:depth-k+1);
                        t[d]+=1./(1+cost);
                    }
                }
                case 4 -> {if((r-j)%lag==0)t[d]+=1./(r-j);}
                case 5 -> {
                    int shortN=Math.max(1,n*(m+1)/10);
                    t[d]+=j>=r-shortN?n-shortN:-shortN;
                }
                case 6 -> {
                    if(j>=lo+2){
                        int before=rank(h,j-2,lo,h[j-1]),now=rank(h,r-2,lo,h[r-1]);
                        int at=rank(h,j-1,lo,d);
                        for(int x=0;x<10;x++)if(rank(h,r-1,lo,x)==at)t[x]+=w/(1+Math.abs(before-now)*(m<4?1:3));
                    }
                }
                case 7 -> {if(j>=lo+lag)t[mod(h[r-lag]+d-h[j-lag])]+=1./(1+r-j);}
                case 23 -> t[mod(d+(m<4?sum[j]-total:total-sum[j]))]+=w;
                case 24 -> {
                    int diff=0;
                    for(int k=0;k<5;k++)diff+=dist(pos[k][j],current[k]);
                    t[d]+=w/(m<4?1+diff:(1+diff)*(1+diff));
                }
                case 25 -> {
                    if(j<lo+lag)continue;
                    int diff=0;
                    for(int k=0;k<5;k++)diff+=dist(mod(pos[k][j]-pos[k][j-lag]),mod(current[k]-pos[k][r-lag]));
                    t[mod(d+h[r-lag]-h[j-lag])]+=1./(1+diff);
                }
                case 26 -> {
                    int prev=0;
                    for(int k=0;k<5;k++)if(pos[k][j]==d)prev|=1<<k;
                    for(int x=0;x<10;x++){
                        int cur=0;for(int k=0;k<5;k++)if(current[k]==x)cur|=1<<k;
                        if(m<4?cur==prev:Integer.bitCount(cur)==Integer.bitCount(prev))t[x]+=w;
                    }
                }
                case 27 -> {
                    int cnt=Integer.bitCount(mask[j]|(1<<d));
                    for(int x=0;x<10;x++)if(Integer.bitCount(seen|(1<<x))==cnt)t[x]+=m<4?w:w/(1+Math.abs(total-sum[j]));
                }
                case 28 -> {
                    int diff=Math.abs(sum[j]-total);
                    t[d]+=w/(m<4?1+diff:1+dist(mod(total),mod(sum[j])));
                }
                case 29 -> {
                    if(j>=lo+lag){
                        int x=mod(sum[j]-sum[j-lag]),y=mod(total-sum[r-lag]);
                        t[mod(d+x-y)]+=1./(1+dist(x,y));
                    }
                }
                case 30 -> {
                    int q=pos[idx][j];
                    if(j>=lo+lag)t[h[j-lag]]+=1./(1+dist(q,current[idx]));
                }
                case 31 -> {
                    if(j>=lo+lag){
                        int delta=mod(pos[0][j]-pos[0][j-lag]);
                        if(delta==mod(current[0]-pos[0][r-lag]))t[d]+=1./(1+(r-j)*1./n);
                    }
                }
            }
        }
        double mean=0,scale=0;
        for(double v:t)mean+=v;
        mean/=10;
        for(double v:t)scale=Math.max(scale,Math.abs(v-mean));
        for(int x=0;x<10;x++)out[x]=(p%2==0?1:-1)*(scale<1e-10?0:(int)Math.round((t[x]-mean)*1024/scale));
    }
    static int select(int[] v,int[] keys,int mask,int width){
        int kept=0;
        for(int i=0;i<width;i++){
            int best=Integer.MIN_VALUE,idx=-1;
            for(int m=mask;m!=0;m&=m-1){
                int d=Integer.numberOfTrailingZeros(m),x=v[d]*16+keys[d];
                if(x>best){best=x;idx=d;}
            }
            if(idx<0)throw new IllegalArgumentException("Insufficient candidates");
            mask^=1<<idx;kept|=1<<idx;
        }
        return kept;
    }
}
