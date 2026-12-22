import java.util.*;

final class Alternatives {
    static final int F=12, V=16384, START=17000000;
    static final int[] windows={0,1,2,3,5,7,9,11};
    static final int[] lag={1,2,3,4,5,7,9,13};
    static final int[] blend={25,50,75,100};
    static final int[] trust={35,50,60,70,80,90,95,100};
    static final int[] shifts={0,1,2,3,4,5,7,9};
    static final int[] pow=Directions.power;

    // All transforms use the observations in a frame in descending age order.
    final int id,family,window,mode,weight,mix,filter,depth;
    final int[][] cdf=new int[12][10];
    final int[] path=new int[4];
    final double[] signal=new double[10], moving=new double[10];
    final double[][] committee=new double[3][10];
    final double[] confidence=new double[3];
    final int[] shapes=new int[5];
    final int[] order=new int[105];
    int maxShape;
    Directions.Frame frame;
    Directions.Model ref, prefix;
    Alternatives(int id) {
        this.id=id;
        int v=(id-START-1)/F;
        family=(id-START-1)%F;
        window=windows[v%8]; mode=v/8%8; weight=trust[v/64%8]; mix=blend[v/512%4];filter=v/2048;
        depth=2+mode%4;
        if(family<0||filter<0||filter>=8)throw new IllegalArgumentException();
    }
    String settings(){
        return id+" "+(family+1)+" "+Directions.WINDOWS[window]+" "+mode+" "+weight+" "+mix+" "+filter;
    }
    static void distribution(Directions.Model m,int pos,double[] out) {
        int i=10*pos;
        for(int j=0;j<10;j++)out[j]=(double)(m.cumulative[i+j]-(j==0?0:m.cumulative[i+j-1]))/m.cumulative[i+9];
    }
    static void table(double[] values,int[] dst) {
        double sum=0;
        for(double x:values)sum+=x;
        int total=0;
        for(int j=0;j<10;j++){
            total+=Math.max(1,(int)Math.round(100000*values[j]/sum));
            dst[j]=total;
        }
    }
    static int lookup(int[] c,SplittableRandom rng){
        int x=rng.nextInt(c[9]),j=0;
        while(c[j]<=x)j++;
        return j;
    }
    static int value(int[] d){
        int n=0;
        for(int j=0;j<6;j++)n+=d[j]*pow[j];
        return n;
    }
    static int gap(int x,int y){int a=Math.abs(x-y);return Math.min(a,10-a);}
    void prepare(int round){
        frame=Directions.frames[round];
        int[][] d=frame.digits;
        int size=Math.min(d.length,Directions.WINDOWS[window]), last=d[0][0];
        int k=lag[mode];
        ref=frame.model(2,3,0);
        prefix=frame.model(window,3,mode);
        Arrays.fill(signal,1.0);
        Arrays.fill(moving,1.0);
        if(filter==6 || family==8){
            Arrays.fill(shapes,1);
            for(int i=0;i<size;i++)shapes[RepeatFilters.shape[value(d[i])]]++;
            maxShape=Arrays.stream(shapes).max().orElseThrow();
        }
        switch(family){
            case 0 -> distribution(prefix,0,signal);
            case 1 -> {
                for(int a=0;a<size-depth;a++){
                    int cost=0;
                    for(int t=0;t<depth;t++)for(int j=0;j<6;j++){
                        int s=d[t][j], h=d[a+1+t][j];
                        cost+=(j<2?4:1)*(depth-t)*(mode<4?(s==h?0:1):gap(s,h));
                    }
                    order[a]=(cost*4+80*a/size)*128+a;
                }
                Arrays.sort(order,0,size-depth);
                int n=Math.min(3+size/12,size-depth);
                for(int j=0;j<n;j++){
                    int a=order[j]%128;
                    signal[d[a][0]]+=n-j;
                    moving[d[a][1]]+=n-j;
                }
            }
            case 2 -> {
                int lag=Math.min(size/2,k);
                for(int a=0;a+lag<size;a++){
                    int x=d[a+lag][0], y=d[a][0], source=d[lag-1][0];
                    signal[y]+=x==source?7:gap(x,source)==1?1:0;
                    moving[d[a][1]]+=d[a+lag][1]==d[lag-1][1]?5:0;
                }
            }
            case 3 -> {
                for(int x=0;x<10;x++){
                    int age=0;
                    while(age<size && d[age][0]!=x)age++;
                    int prev=age,similar=0;
                    for(int a=age+1;a<size;a++)if(d[a][0]==x){
                        if(Math.abs((a-prev-1)-age)<=mode%4)similar++;
                        prev=a;
                    }
                    signal[x]=mode<4?1+3*similar:1+Math.min(18,age)/(1.0+similar);
                }
            }
            case 4 -> {
                int n=Math.min(size/2,3+2*(mode%4));
                for(int i=0;i<size;i++){
                    if(i<n)signal[d[i][0]]++;else moving[d[i][0]]++;
                }
                for(int x=0;x<10;x++){
                    double ratio=signal[x]*(size-n+10)/(moving[x]*(n+10));
                    signal[x]=mode<4?ratio:1./ratio;
                }
            }
            case 5 -> {
                int cycle=new int[]{2,3,4,5,7,9,13,26}[mode];
                for(int i=0;i<size;i++){
                    double v=(i+1)%cycle==0?7:0.1;
                    signal[d[i][0]]+=v;moving[d[i][1]]+=v;
                }
            }
            case 6,10 -> {
                Arrays.fill(confidence,1);
                for(int j=0;j<3;j++){
                    int w=(window+4*j)%12, kind=family==6?3:j+1, m=(mode+j)%8;
                    distribution(frame.model(w,kind,m),0,committee[j]);
                    if(family==10){
                        int n=8+3*(mode%4);
                        double loss=0;
                        for(int a=1;a<=n;a++){
                            var earlier=Directions.frames[round-a].model(w,kind,m);
                            distribution(earlier,0,moving);
                            for(int x=0;x<10;x++){
                                double diff=moving[x]-(x==d[a-1][0]?1:0);
                                loss+=diff*diff;
                            }
                        }
                        confidence[j]=Math.exp(-2*loss/n*5);
                    }
                }
                for(int x=0;x<10;x++){
                    double s=0;
                    for(int j=0;j<3;j++)s+=confidence[j]*Math.log(committee[j][x]);
                    signal[x]=Math.exp(s*(mode>=4?2:1)/(confidence[0]+confidence[1]+confidence[2]));
                }
            }
            case 7 -> {
                for(int end=0;end<10;end++){
                    Arrays.fill(moving,1);
                    for(int i=0;i<size;i++){
                        int a=d[i][0], b=d[i][1];
                        if(a==end)moving[b]+=2+mode;
                        if(b==end)moving[a]+=mode>=4?3:0;
                        if(i+1<size && d[i+1][1]==d[0][1])signal[a]+=3;
                        if(end==0)signal[a]+=0.8;
                    }
                    table(moving,cdf[2+end]);
                }
            }
            case 8 -> {
                int prior=RepeatFilters.shape[value(d[0])];
                for(int i=0;i+1<size;i++){
                    int s=RepeatFilters.shape[value(d[i])];
                    int prev=RepeatFilters.shape[value(d[i+1])];
                    double v=s==(mode%4)?4:1;
                    if(mode>=4)v*=prev==prior?5:0.5;
                    signal[d[i][0]]+=v;moving[d[i][1]]+=v;
                }
            }
            case 9 -> {
                int step=Math.min(size/2,k);
                for(int a=0;a+step<size;a++){
                    int delta=d[a][0]-d[a+step][0];
                    int x=Math.floorMod(d[step-1][0]+(mode<4?delta:-delta),10);
                    signal[x]+=1+((a<size/3)?2:0);
                    moving[Math.floorMod(last+delta,10)]++;
                }
            }
            case 11 -> {
                distribution(prefix,0,signal);
                for(int i=0;i<size;i++)moving[d[i][0]]+=i<size/4?3:1;
                if(mode>=4)for(int j=0;j<10;j++)moving[j]=1./moving[j];
            }
            default -> throw new IllegalStateException();
        }
        table(signal,cdf[0]);
        if(family==4 || family==6 || family==10 || family==9 || family==3 || family==0)
            distribution(prefix,1,moving);
        table(moving,cdf[1]);
    }
    boolean permit(int n,SplittableRandom rng){
        int x=RepeatFilters.shape[n];
        return switch(filter){
            case 0 -> true;
            case 1 -> x<4;
            case 2 -> x<3;
            case 3,7 -> x==1 || x==2;
            case 4 -> x<4 || rng.nextInt(100)>=weight;
            case 5 -> x==1 || x==2 || rng.nextInt(100)>=weight;
            case 6 -> rng.nextInt(maxShape)<shapes[x];
            default -> throw new IllegalStateException();
        };
    }
    int[] generate(long seed) {
        var rng=new SplittableRandom(seed ^ Directions.DRAW_SALT);
        for(int slot=0;slot<4;slot++){
            int suffix=-1, forced=slot==2?path[1]%10:-1;
            for(int tries=1;;tries++){
                if(tries>4096)throw new IllegalStateException("Exhausted "+id+" seed="+seed+" slot="+slot);
                int n=suffix;
                if(suffix<0){
                    boolean alt=rng.nextInt(100)<mix;
                    int end=forced>=0?forced:alt&&rng.nextInt(100)<weight?
                        lookup(cdf[family==11&&slot==1?1:0],rng):ref.sample(0,0,0,90,rng);
                    int ten=alt&&rng.nextInt(100)<weight && family!=11?
                        lookup(cdf[family==7?2+end:1],rng):ref.sample(1,end,end,90,rng);
                    n=10*ten+end;
                    if(forced<0 && PensionPool.used(path,slot,n,10) || PensionPool.used(path,slot,n,100))continue;
                    if(filter==7)suffix=n;
                }
                for(int j=2;j<6;j++){
                    var pool=mode%2==0?ref:prefix;
                    n+=pool.sample(j,0,0,45,rng)*pow[j];
                }
                if(!permit(n,rng) || frame.previous.get(n) || slot>0&&!PensionPool.compatible(n,path[slot-1]))continue;
                path[slot]=n;
                break;
            }
        }
        return path;
    }
}
