import java.util.*;
import java.nio.file.*;
import java.io.*;

final class Tens {
    static final int[] WINDOWS={8,12,16,24,32,52,90,156},LAG={1,2,3,4,5,7,9,13},CYCLE={2,3,4,5,7,9,13,26};
    static final int K=2048, N=K*65,BASE=80000001;
    static final long TIE=78073164000L;
    static final String SOURCE="../ending-blends-345/extra-paths.csv";
    static final int[] mask=new int[346],end=new int[346],tens=new int[346];
    static final int[][] endings=new int[346][4];
    static void inputs()throws Exception{
        if(!EndingLab.digest(SOURCE).equals("93af815a64c5d37f381bd71b2a6f9ca74fd1be490f2394873433123485740834"))throw new IOException("Reference changed");
        var last=EndingLab.read(345);
        var past=new Inputs();past.fill(last,2,345,EndingSignals.TIE,Inputs.archived());
        Fine.enroll();
        var rule=Fine.rules[78073164-Fine.BASE];
        for(String line:Files.readAllLines(Path.of(SOURCE)))if(line.startsWith("78073164,")){
            String[] v=line.split(",");int r=Integer.parseInt(v[1]);
            if(mask[r]!=0)throw new IOException("Duplicate");
            long path=new Fine.Round(past.draws[r]).predict(rule);
            for(int j=0;j<=5;j++)if(Inputs.set(path,9-j)!=Integer.parseInt(v[4+j]))throw new IOException("Mismatched "+r);
            mask[r]=Inputs.set(path,4);
        }
        var rows=Files.readAllLines(Path.of(EndingLab.HISTORY));
        Arrays.fill(tens,-1);
        for(int r=1;r<=345;r++){
            end[r]=last[r-1];String number=rows.get(r).split("\\s+")[2];
            tens[r]=number.charAt(4)-'0';
            if(r==1)continue;
            if(Integer.bitCount(mask[r])!=4)throw new IOException("Missing "+r);
            int j=0;
            for(int x=0;x<10;x++)if((mask[r]&(1<<x))!=0)endings[r][j++]=x;
        }
        if(seven(2,345)!=192||seven(18,345)!=186||seven(157,345)!=113)throw new IllegalStateException("Baseline drift");
        System.out.println("Verified 344 paths, 7+ 192/344, 186/328, 113/189");
    }
    static int seven(int lo,int hi){
        int n=0;for(int i=lo;i<=hi;i++)n+=mask[i]>>end[i]&1;return n;
    }
    static final int[] P=new int[N],Q=new int[N],U=new int[N],V=new int[N];
    static {
        for(int i=0;i<N;i++){
            int p=P[i]=i/65,s=i%65-1;
            if(s<0){Q[i]=p;U[i]=1;V[i]=0;continue;}
            int j=s/4,m=s%4;
            Q[i]=((p/128+j+1)%16)*128+((p/16+1+j%6)%8)*16+((p/2+j*3+1)%8)*2+((p%2)^(j/8));
            U[i]=new int[]{3,1,1,1}[m];V[i]=new int[]{1,1,3,-1}[m];
        }
    }
    static String info(int i){
        int p=P[i],q=Q[i];
        return (BASE+i)+","+p/128+","+WINDOWS[p/16%8]+","+p/2%8+","+p%2+","+q/128+","+WINDOWS[q/16%8]+","+q/2%8+","+q%2+","+U[i]+","+V[i];
    }
    static int dist(int a,int b){int z=Math.abs(a-b);return Math.min(z,10-z);}
    static final class Frame{
        final int[][] score=new int[K][10];
        final double[] t=new double[10],base=new double[10];
        final int[] age=new int[10],order=new int[10],permutation=new int[10];
        void tie(long seed,int r,int x){
            var rnd=new SplittableRandom(seed+1009L*r+37L*x);
            for(int j=0;j<10;j++)permutation[j]=j;
            for(int j=9;j>0;j--){int k=rnd.nextInt(j+1),z=permutation[j];permutation[j]=permutation[k];permutation[k]=z;}
            for(int j=0;j<10;j++)order[permutation[j]]=j;
        }
        int pick(int i){
            int[] a=score[P[i]],b=score[Q[i]];int u=U[i],v=V[i];
            int best=Integer.MIN_VALUE,y=-1;
            for(int j=0;j<10;j++){
                int z=((a[j]*u+b[j]*v)<<4)+order[j];
                if(z>best){best=z;y=j;}
            }
            return y;
        }
        void prepare(int[] h,int r,int x){
            if(h[r]!=-1||h[r-1]<0)throw new IllegalStateException("Not a prefix");
            tie(TIE,r,x);
            for(int w=0;w<8;w++){
                int len=Math.min(r-1,WINDOWS[w]);
                Arrays.fill(age,len);
                for(int a=len;a>0;a--)age[h[r-a]]=a-1;
                for(int family=0;family<16;family++)for(int m=0;m<8;m++){
                    Arrays.fill(t,0);Arrays.fill(base,0);
                    signal(h,r,x,len,family,m);
                    double mean=0,peak=0;
                    for(double a:t)mean+=a;
                    mean/=10;
                    for(double a:t)peak=Math.max(peak,Math.abs(a-mean));
                    int idx=family*128+w*16+m*2;
                    for(int j=0;j<10;j++){
                        int z=peak<1e-10?0:(int)Math.round((t[j]-mean)*1024/peak);
                        score[idx][j]=z;score[idx+1][j]=-z;
                    }
                }
            }
        }
        void signal(int[] h,int r,int x,int n,int f,int m){
            int step=LAG[m],start=r-n,prev=end[r-1];
            switch(f){
                case 0 -> {
                    double decay=Math.exp(-m/(double)n),v=1;
                    for(int j=r-1;j>=start;j--,v*=decay)t[h[j]]+=v;
                }
                case 1 -> {
                    for(int d=0;d<10;d++){
                        int before=r-1-age[d],hits=0,atRisk=0;
                        for(int j=before-1;j>=start;j--)if(h[j]==d){
                            int g=before-j-1;
                            if(Math.abs(g-age[d])<=m%4)hits++;
                            if(g>=age[d]-m%4)atRisk++;
                            before=j;
                        }
                        t[d]=m<4?(hits+.5)/(atRisk+3):(1+Math.min(18,age[d]))/(1.0+hits);
                    }
                }
                case 2 -> {
                    for(int j=start+step;j<r;j++)if(h[j-step]==h[r-step])t[h[j]]++;
                }
                case 3 -> {
                    int depth=2+m%4;
                    for(int j=start+depth;j<r;j++){
                        int cost=0;
                        for(int b=1;b<=depth;b++)cost+=(depth+1-b)*(dist(h[j-b],h[r-b])+(m<4?0:dist(end[j-b],end[r-b])));
                        t[h[j]]+=1./((1+cost)*(1+cost));
                    }
                }
                case 4 -> {
                    for(int j=start;j<r;j++)if(dist(end[j],x)<=m%4)t[h[j]]+=m<4?1:1./(r-j);
                }
                case 5,6 -> {
                    double a=1,fall=Math.exp(-m/(double)n);
                    for(int j=r-1;j>=start;j--,a*=fall){
                        int d=(10+h[j]+(f==5?x-end[j]:end[j]-x))%10;
                        t[d]+=a;
                    }
                }
                case 7 -> {
                    for(int j=r-CYCLE[m];j>=start;j-=CYCLE[m])t[h[j]]++;
                }
                case 8 -> {
                    for(int j=start+step;j<r;j++)t[(10+h[r-step]+h[j]-h[j-step])%10]+=1./(r-j+1);
                }
                case 9 -> {
                    int sub=Math.max(1,n*(m+1)/10);
                    for(int j=start;j<r;j++)t[h[j]]+=j>=r-sub?n-sub:-sub;
                }
                case 10 -> {
                    for(int j=start+step;j<r;j++){
                        int delta=(10+end[j]-end[j-step])%10;
                        if(delta==(10+x-end[r-step])%10)t[h[j]]+=1./(1+(r-j)*1.0/n);
                    }
                }
                case 11 -> {
                    for(int j=start+1;j<r;j++){
                        int c=dist(h[j-1],h[r-1])+dist(end[j-1],prev)+(m%4)*dist(end[j],x);
                        t[h[j]]+=m<4?1./(1+c):1./((1+c)*(1+c));
                    }
                }
                case 12 -> {
                    int seen=0;
                    for(int j=start;j<r;j++){
                        seen=0;
                        for(int i=j-1;i>=start&&h[i]!=h[j];i--)seen|=1<<h[i];
                        base[Integer.bitCount(seen)]+=Math.exp(-(r-1-j)*(1.0+m)/n);
                    }
                    for(int d=0;d<10;d++){
                        int pos=0;for(int b=0;b<10;b++)if(age[b]<age[d])pos++;
                        t[d]=base[pos];
                    }
                }
                case 13 -> {
                    for(int j=Math.max(start,2);j<r;j++){
                        boolean ok=(mask[j]&(1<<end[j]))!=0;
                        if(ok==(m<4)){
                            int d=switch(m%4){case 0->h[j];case 1->(10+h[j]+x-end[j])%10;case 2->(10+h[j]-x+end[j])%10;default->h[j];};
                            t[d]+=m%4==3?1./(r-j):1;
                        }
                    }
                }
                case 14 -> {
                    for(int j=start+step;j<r;j++){
                        if(end[j-step]==x)t[h[j]]+=2;
                        if(h[j-step]==x)t[end[j]]++;
                        if(end[j]==x)t[h[j-step]]++;
                    }
                }
                case 15 -> {
                    for(int d=0;d<10;d++){
                        int gap=n;
                        for(int j=r-1;j>=start;j--)if(h[j]==d&&dist(end[j],x)<=m%4){gap=r-1-j;break;}
                        t[d]=m<4?gap:Math.abs(gap-age[d]-1);
                    }
                }
            }
        }
    }
}
