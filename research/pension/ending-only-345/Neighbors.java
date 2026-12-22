import java.util.*;
import java.nio.file.*;

// Fixed sensitivity grid. No changes to the selected strategies, and no re-election.
// Use original tie order. Recalculate each signal on its window plus -4..4 draws.
public final class Neighbors {
    static final int[] IDS={20092801,41889307,51091392,54063597,54457066};
    static int[] score(EndingSignals f,int feature,int n,int offset){
        int size=Math.min(n,EndingSignals.WINDOWS[EndingSignals.win(feature)]+offset);
        for(int x=0;x<10;x++)f.age[x]=Math.min(size,f.ages[0][x]);
        Arrays.fill(f.temp,0);Arrays.fill(f.denom,0);
        f.compute(feature/128,EndingSignals.mode(feature),size);
        double mean=0,peak=0;
        for(double v:f.temp)mean+=v;
        mean/=10;
        for(double v:f.temp)peak=Math.max(peak,Math.abs(v-mean));
        int[] s=new int[10];
        for(int x=0;x<10;x++){
            int z=peak>1e-10?(int)Math.round((f.temp[x]-mean)*1024/peak):0;
            s[x]=feature%2==0?z:-z;
        }
        return s;
    }
    static int asTrend(int id){
        if(id>=Trend.BASE)return id-Trend.BASE;
        int raw=id-EndingLab.BASE,p=raw/128,q=EndingSignals.secondary(p,raw/16%8);
        if(raw/2%8!=0)throw new IllegalArgumentException("Requires two stages");
        return Trend.index(p,q,2+raw%2);
    }
    public static void main(String[] args)throws Exception{
        int[] draws=EndingLab.read(345),past=new int[345];
        Arrays.fill(past,-1);past[0]=draws[0];
        var f=new EndingSignals();
        int[][][][] stats=new int[IDS.length][9][9][10];
        var paths=new HashMap<Integer,int[]>();
        for(String file:List.of("paths.csv","trend-paths.csv")){
            try(var src=Files.newBufferedReader(Path.of(file))){
                src.readLine();
                for(String row;(row=src.readLine())!=null;){
                    String[] v=row.split(",");
                    int id=Integer.parseInt(v[0]);
                    for(int k:IDS)if(k==id){
                        int code=0;
                        for(int j=0;j<6;j++)code|=(v[4].charAt(j)-'0')<<(4*j);
                        paths.computeIfAbsent(id,ignore->new int[346])[Integer.parseInt(v[1])]=code;
                    }
                }
            }
        }
        for(int r=2;r<=345;r++){
            f.prepare(past,r);
            for(int j=0;j<IDS.length;j++){
                int k=asTrend(IDS[j]),p=Trend.first(k),q=Trend.second(k);
                if(p==q)throw new IllegalStateException("Ambiguous signals");
                int[][] x=new int[9][],y=new int[9][];
                for(int a=0;a<9;a++){
                    x[a]=score(f,p,r-1,a-4);
                    y[a]=score(f,q,r-1,a-4);
                }
                int[] orig=f.score[p],other=f.score[q];
                for(int a=0;a<9;a++)for(int b=0;b<9;b++){
                    f.score[p]=x[a];f.score[q]=y[b];
                    int z=TrendReplay.path(f,k);
                    if(a==4&&b==4&&z!=paths.get(IDS[j])[r])throw new IllegalStateException("Bad center "+IDS[j]+" "+r);
                    if(EndingLab.survived(z,draws[r-1])==6){
                        if(r>=18)TrendReplay.increment(stats[j][a][b],r);
                        stats[j][a][b][9]++;
                    }
                }
                f.score[p]=orig;f.score[q]=other;
            }
            past[r-1]=draws[r-1];
        }
        try(var out=EndingLab.create("neighbors.csv")){
            out.write("id,shiftA,shiftB,all,later,b1,b2,b3,b4,t1,t2,t3,from2\n");
            for(int j=0;j<IDS.length;j++)for(int a=0;a<9;a++)for(int b=0;b<9;b++){
                out.write(IDS[j]+","+(a-4)+","+(b-4));
                for(int v:stats[j][a][b])out.write(","+v);
                out.write("\n");
            }
        }
        System.out.println("Five centers exactly reproduced; 80 neighboring window settings each.");
    }
}
