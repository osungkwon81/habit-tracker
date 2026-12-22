import java.util.*;

// All inputs are ages in a prefix. d[0] is the immediately preceding draw.
final class EndingSignals {
    static final int[] WINDOWS={8,12,16,24,32,52,90,156}, LAGS={1,2,3,4,5,7,9,13}, PERIOD={2,3,4,5,7,9,13,26};
    static final int F=16, PER=128, FEATURES=F*PER, COUNT=FEATURES*8*8*2, FIRST=20000001;
    static final long TIE=345171219L;
    final int[][] score=new int[FEATURES][10];
    final int[] order=new int[10], perm=new int[10], d=new int[345], age=new int[10];
    final int[][] ages=new int[346][10];
    final double[] temp=new double[10], denom=new double[10];
    int last;
    static int distance(int a,int b){int n=Math.abs(a-b);return Math.min(n,10-n);}
    static int win(int p){return p/16%8;}
    static int mode(int p){return p/2%8;}
    static int secondary(int p,int j){
        int f=p/PER, w=win(p), m=mode(p), sign=p%2;
        int g=switch(j){
            case 0 -> (f+1)%16;
            case 1 -> (f+3)%16;
            case 2 -> (f+7)%16;
            case 3 -> (f+11)%16;
            case 4 -> f==2?9:2;
            case 5 -> f==4?12:4;
            case 6 -> f==5?10:5;
            default -> f;
        };
        return g*PER+((w+1+j%4)%8)*16+((m+3*j+1)%8)*2+(sign^(j/4));
    }
    static String describe(int idx){
        int p=idx/128,j=idx/16%8,q=secondary(p,j);
        return (FIRST+idx)+","+(p/PER)+","+WINDOWS[win(p)]+","+mode(p)+","+(p%2)+","+(q/PER)+","+
            WINDOWS[win(q)]+","+mode(q)+","+(q%2)+","+(idx/2%8)+","+(1-idx%2);
    }
    void tie(int round,long seed){
        var rng=new SplittableRandom(seed+1009L*round);
        for(int j=0;j<10;j++)perm[j]=j;
        for(int j=9;j>0;j--){
            int other=rng.nextInt(j+1),v=perm[other];perm[other]=perm[j];perm[j]=v;
        }
        for(int j=0;j<10;j++)order[perm[j]]=j;
    }
    void prepare(int[] past,int round){
        int n=round-1;
        if(n<=0||past[n-1]<0)throw new IllegalStateException("Missing history");
        for(int i=0;i<n;i++)d[i]=past[n-1-i];
        last=d[0];
        for(int x=0;x<10;x++)ages[n][x]=0;
        for(int a=n-1;a>=0;a--)for(int x=0;x<10;x++)
            ages[a][x]=d[a]==x?0:1+ages[a+1][x];
        tie(round,TIE);
        for(int w=0;w<8;w++){
            int size=Math.min(n,WINDOWS[w]);
            for(int x=0;x<10;x++)age[x]=Math.min(size,ages[0][x]);
            for(int f=0;f<F;f++)for(int m=0;m<8;m++){
                Arrays.fill(temp,0);Arrays.fill(denom,0);
                compute(f,m,size);
                int k=f*PER+w*16+m*2;
                double mean=0,peak=0;
                for(double v:temp)mean+=v;
                mean/=10;
                for(double v:temp)peak=Math.max(peak,Math.abs(v-mean));
                for(int x=0;x<10;x++){
                    int z=peak>1e-10?(int)Math.round((temp[x]-mean)*1024/peak):0;
                    score[k][x]=z;score[k+1][x]=-z;
                }
            }
        }
    }
    void compute(int f,int m,int size){
        double[] t=temp,b=denom;
        int step=LAGS[m];
        switch(f){
            case 0 -> {
                int left=Math.min(size-1,m*size/10);
                for(int a=left;a<size;a++)t[d[a]]++;
            }
            case 1 -> {
                double fall=Math.pow(0.5,(m+1.0)/size),v=1;
                for(int a=0;a<size;a++,v*=fall)t[d[a]]+=v;
            }
            case 2 -> {
                for(int x=0;x<10;x++){
                    int a=age[x];
                    t[x]=m==0?a:m==7?Math.min(a,9):-Math.abs(a-(m==6?size/2:step));
                }
            }
            case 3 -> {
                for(int x=0;x<10;x++){
                    int prev=age[x],tol=m%4;
                    for(int a=prev+1;a<size;a++)if(d[a]==x){
                        int gap=a-prev-1;
                        if(gap>=age[x]-tol)b[x]++;
                        if(Math.abs(gap-age[x])<=tol)t[x]++;
                        prev=a;
                    }
                    t[x]=m<4?(t[x]+0.5)/(b[x]+3):(1+Math.min(18,age[x]))/(1+t[x]);
                }
            }
            case 4 -> {
                for(int a=0;a+step<size;a++)if(d[a+step]==d[step-1])t[d[a]]++;
            }
            case 5 -> {
                int depth=2+m%4;
                for(int a=0;a+depth<size;a++){
                    int cost=0;
                    for(int j=0;j<depth;j++)cost+=(depth-j)*(m<4?(d[j]==d[a+1+j]?0:1):distance(d[j],d[a+1+j]));
                    t[d[a]]+=1.0/((1+cost)*(1+cost));
                }
            }
            case 6 -> {
                for(int a=0;a+step<size;a++){
                    int delta=d[a]-d[a+step];
                    t[(d[step-1]+10+delta)%10]+=1.0/(1+a*2.0/size);
                }
            }
            case 7 -> {
                for(int a=PERIOD[m]-1;a<size;a+=PERIOD[m])t[d[a]]++;
            }
            case 8 -> {
                int shortN=Math.max(1,size*(m+1)/10);
                for(int a=0;a<size;a++)t[d[a]]+=a<shortN?size-shortN:-shortN;
            }
            case 9 -> {
                int segment=step+1;
                for(int a=0;a<size;a+=segment){
                    int mask=0;
                    for(int i=a;i<Math.min(size,a+segment);i++)mask|=1<<d[i];
                    for(int x=0;x<10;x++)t[x]+=mask>>x&1;
                }
            }
            case 10 -> {
                for(int a=0;a<size;a++)for(int x=0;x<10;x++){
                    int y=d[a];
                    t[x]+=switch(m){
                        case 0,1,2,3,4 -> distance(x,y)==m+1?1:0;
                        case 5 -> (x%2==y%2?1:0);
                        case 6 -> (x/5==y/5?1:0);
                        default -> (x%3==y%3?1:0);
                    };
                }
            }
            case 11 -> {
                int[] ranks=new int[10];double[] counts=new double[10];
                for(int a=0;a+1<size;a++){
                    int r=0;
                    for(int j=0;j<10;j++)if(ages[a+1][j]<Math.min(size-a-1,ages[a+1][d[a]]))r++;
                    counts[r]+=Math.exp(-a*(m+1.0)/size);
                }
                for(int x=0;x<10;x++){
                    for(int j=0;j<10;j++)if(age[j]<age[x])ranks[x]++;
                    t[x]=counts[ranks[x]];
                }
            }
            case 12 -> {
                for(int a=0;a+1<size;a++){
                    int then=Math.min(size-a-2,ages[a+2][d[a+1]]),now=Math.min(size-1,ages[1][last]);
                    int delta=Math.abs(then-now);
                    if(delta<=m%4)t[d[a]]+=m<4?1:(d[a+1]==last?4:1);
                }
            }
            case 13 -> {
                for(int a=0;a+1<size;a++){
                    int found=0;
                    for(int j=a+1;j<Math.min(a+step+1,size);j++)if(d[j]==last)found++;
                    t[d[a]]+=found;b[d[a]]++;
                }
                for(int x=0;x<10;x++)t[x]=(t[x]+0.25)/(b[x]+2);
            }
            case 14 -> {
                int width=2+step;
                for(int a=0;a<size;a++)t[d[a]]+=((a/width)%2==0?1:-1)/(1.0+a/width);
            }
            case 15 -> {
                for(int a=0;a+step<size;a++){
                    int gap=distance(d[a],d[a+step]);
                    for(int x=0;x<10;x++)if(distance(x,d[step-1])==gap)t[x]++;
                }
            }
            default -> throw new IllegalStateException();
        }
    }
}
