import java.util.*;
import java.nio.file.*;

final class Inputs {
    static final int A=41889307, B=54063597, ALL=1023;
    static final int[] SPANS={8,12,16,24,32,40,52,78};
    static final int[] IDS={A,B};
    static final int SIZE=10;
    static int set(long path,int n){return (int)(path>>>(10*(9-n)))&ALL;}
    static long pack(long path,int n,int mask){return path|((long)mask<<(10*(9-n)));}
    static boolean kept(long path,int n,int x){return (set(path,n)&(1<<x))!=0;}
    static String digits(int mask){
        var out=new StringBuilder();
        for(int i=0;i<10;i++)if((mask&(1<<i))!=0)out.append(i);
        return out.toString();
    }
    static final class Draw {
        final int previous;
        final long[] ref=new long[2];
        final int[] ties;
        // Stage-major scores in [0, 2048] with an extra digit tie key held separately.
        final int[][] scores=new int[16][60];
        final int[][] gap=new int[32][6];
        final boolean[] allow=new boolean[32];
        final int both;
        Draw(EndingSignals f){
            previous=f.last;ties=f.order.clone();
            for(int m=0;m<2;m++){
                int idx=IDS[m]-Trend.BASE;
                int z=TrendReplay.path(f,idx),mask=ALL;
                for(int n=9;n>=4;n--){
                    int d=z&15;z>>>=4;
                    mask&=~(1<<d);
                    ref[m]=pack(ref[m],n,mask);
                    if(Integer.bitCount(mask)!=n)throw new IllegalStateException("Invalid reference");
                }
                for(int n=9;n>=4;n--){
                    int[] raw=f.score[n>=Trend.switchAt(idx)?Trend.first(idx):Trend.second(idx)];
                    int[] alt=f.score[n>=Trend.switchAt(idx)?Trend.second(idx):Trend.first(idx)];
                    for(int x=0;x<10;x++){
                        int at=(9-n)*10+x,k=0,rank=0;
                        for(int v=0;v<10;v++)if(raw[v]<raw[x]||raw[v]==raw[x]&&ties[v]<ties[x])rank++;
                        for(int r=9;r>=4;r--)if(kept(ref[m],r,x))k++;
                        int last=k==6?2048:0;
                        int ix=m*8;
                        scores[ix][at]=1024+raw[x];
                        scores[ix+1][at]=rank*2048/9;
                        scores[ix+2][at]=k*2048/6;
                        scores[ix+3][at]=last;
                        scores[ix+4][at]=kept(ref[m],n,x)?2048:0;
                        scores[ix+5][at]=(1024+raw[x]+last)/2;
                        scores[ix+6][at]=(2*last+rank*2048/9)/3;
                        scores[ix+7][at]=1024+(3*raw[x]+alt[x])/4;
                    }
                }
            }
            both=set(ref[0],4)&set(ref[1],4);
        }
    }
    static final String OLD="../ending-only-345/";
    static final String[] SOURCES={"EndingSignals.java","EndingLab.java","Trend.java","TrendReplay.java","trend-paths.csv"};
    static long[][] archived()throws Exception{
        var found=new HashSet<String>();
        for(String l:Files.readAllLines(Path.of(OLD+"manifest.sha256"))){
            var u=l.split("  ",2);
            for(String s:SOURCES)if(s.equals(u[1])){
                if(!EndingLab.digest(OLD+s).equals(u[0]))throw new IllegalStateException("Reference changed "+s);
                found.add(s);
            }
        }
        if(found.size()!=SOURCES.length)throw new IllegalStateException("Missing source hashes");
        long[][] result=new long[346][2];
        try(var in=Files.newBufferedReader(Path.of(OLD+"trend-paths.csv"))){
            in.readLine();
            for(String l;(l=in.readLine())!=null;){
                String[] v=l.split(",");
                int id=Integer.parseInt(v[0]),r=Integer.parseInt(v[1]);
                if(id!=A&&id!=B)continue;
                int mask=ALL,m=id==A?0:1;
                for(int n=9;n>=4;n--){
                    mask&=~(1<<(v[4].charAt(9-n)-'0'));
                    result[r][m]=pack(result[r][m],n,mask);
                }
                if(!digits(mask).equals(v[5]))throw new IllegalStateException("Bad archive");
            }
        }
        return result;
    }
    final Draw[] draws=new Draw[346];
    final int[] past=new int[345],repeats=new int[346];
    final int[][] cumulative=new int[346][6];
    final EndingSignals f=new EndingSignals();
    Inputs(){Arrays.fill(past,-1);}
    void fill(int[] values,int lo,int hi,long seed,long[][] archive){
        if(lo==2){
            Arrays.fill(past,-1);past[0]=values[0];
        }
        for(int r=lo;r<=hi;r++){
            if(past[r-1]!=-1||past[r-2]<0)throw new IllegalStateException("Prefix failure");
            f.prepare(past,r);
            if(seed!=EndingSignals.TIE)f.tie(r,seed);
            Draw d=draws[r]=new Draw(f);
            if(archive!=null&&!Arrays.equals(d.ref,archive[r]))throw new IllegalStateException("Reference mismatch "+r);
            for(int wi=0;wi<SPANS.length;wi++){
                int w=SPANS[wi],end=r-1,from=Math.max(1,end-w),length=end-from;
                int[] before=cumulative[from],now=cumulative[end];
                int delta=now[5]-before[5],margin=0;
                for(int j=1;j<6;j++)margin+=now[j]-before[j];
                int halfway=Math.max(from,end-w/2);
                int fresh=now[5]-cumulative[halfway][5];
                for(int j=0;j<6;j++){
                    int stage=now[j]-before[j];
                    d.gap[wi*4][j]=delta;
                    d.gap[wi*4+1][j]=stage;
                    d.gap[wi*4+2][j]=Math.round(margin/5f);
                    d.gap[wi*4+3][j]=Math.round((delta+fresh)*2f/3);
                }
                int repeat=repeats[end]-repeats[from];
                for(int limit=0;limit<4;limit++)d.allow[wi*4+limit]=length>0&&repeat*20>=length*(limit+1);
            }
            // Reveal only after both forecasts and the historical weights are frozen.
            int y=values[r-1];
            for(int j=0;j<6;j++)cumulative[r][j]=cumulative[r-1][j]+(kept(d.ref[0],9-j,y)?1:0)-(kept(d.ref[1],9-j,y)?1:0);
            repeats[r]=repeats[r-1]+(y==d.previous?1:0);past[r-1]=y;
        }
    }
}
