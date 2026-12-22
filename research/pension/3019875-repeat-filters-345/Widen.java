import java.io.*;
import java.nio.file.*;
import java.util.*;

// Extra retrospective diagnostic of the 288 finalists. Does not alter either locked list.
// Compare on the first 8192 panel A seeds. Complete A and B for candidates meeting both
// conditions either there or on the 1024-seed selection panel. Reuse Isolate's results.
final class Widen {
    static final int SCREEN=8192;
    static final long start=System.nanoTime();
    static final Map<Integer,long[][]> cuts=new LinkedHashMap<>();
    static final Set<Integer> selected=new LinkedHashSet<>();
    static final Set<Integer> saved=new HashSet<>();
    static double elapsed(){return (System.nanoTime()-start)/1e9;}
    static boolean meets(long[][] bins,long[][] ref){
        for(int q=0;q<2;q++){
            long[] b=bins[q],z=ref[q];
            if(b[0]>=b[1]||b[1]>=b[2]||b[0]+b[1]+b[2]<=z[0]+z[1]+z[2])return false;
        }
        return true;
    }
    static void run(BufferedWriter out,Alternatives a,int panel,int from,int until)throws Exception{
        long[][] bins=cuts.computeIfAbsent(a==null?0:a.id,k->new long[2][3]);
        for(int r=157;r<=345;r++){
            if(a!=null)a.prepare(r);
            long[] d=new long[6];
            for(int i=from;i<until;i++){
                int offset=panel==0?1600000000+i*3011:1830000000+i*3307;
                long seed=Compare.seed(r,offset);
                int[] p=a==null?RepeatFilters.player.predict(Directions.frames[r],seed,true):a.generate(seed);
                Campaign.check(p,true,a==null?0:a.id,r);
                if(p[1]%10!=p[2]%10)throw new IllegalStateException("Bad pair");
                Compare.tally(p,Directions.targets[r],d);
            }
            if(d[0]+d[1]!=d[3]+d[4]||d[5]!=until-from)throw new IllegalStateException("Bad counts");
            if(from==0&&panel==0){
                bins[0][(r-157)/63]+=d[4];bins[1][(r-157)/63]+=d[0]+d[1];
            }
            out.write((a==null?0:a.id)+","+panel+","+r+","+(until-from)+","+Compare.join(d).replace(' ',',')+"\n");
        }
    }
    public static void main(String[] args)throws Exception{
        var all=new LinkedHashMap<Integer,Alternatives>();
        long[][] base=null;
        for(String line:Files.readAllLines(Path.of("retrospective-selection.txt"))){
            var s=line.split(" ");
            int id=Integer.parseInt(s[0]);
            long[][] b=new long[2][3];
            for(int j=0;j<6;j++)b[j/3][j%3]=Long.parseLong(s[j+2]);
            if(id==3019875){base=b;continue;}
            if(all.put(id,new Alternatives(id))!=null)throw new IllegalStateException("Duplicate");
            if(meets(b,base))selected.add(id);
        }
        if(all.size()!=288||selected.size()!=9)throw new IllegalStateException("Bad selection");
        for(String line:Files.readAllLines(Path.of("isolate.csv")).subList(1,4*328*2+1)){
            String[] s=line.split(",");
            saved.add(Integer.parseInt(s[0]));
        }
        RepeatFilters.classify();Campaign.load(345);
        try(var out=Files.newBufferedWriter(Path.of("widen.csv"),StandardOpenOption.CREATE_NEW);
            var names=Files.newBufferedWriter(Path.of("widen-list.txt"),StandardOpenOption.CREATE_NEW)){
            out.write("id,panel,round,n,seventh,sixth,first,multi,any,pairs\n");
            run(out,null,0,0,SCREEN);
            int more=0;
            for(var a:all.values()){
                if(saved.contains(a.id))continue;
                run(out,a,0,0,SCREEN);
                if(meets(cuts.get(a.id),cuts.get(0)))selected.add(a.id);
                if(++more%72==0)System.out.printf(Locale.ROOT,"Screen %d, %.1fs, pool %d%n",more,elapsed(),selected.size());
            }
            System.out.printf(Locale.ROOT,"Screen %d plus %d reused. Complete %d on A+B at %.1fs.%n",more,288-more,selected.size(),elapsed());
            for(int id:selected){
                var a=all.get(id);
                names.write(a.settings()+" "+(saved.contains(id)?"reuse":meets(cuts.get(id),cuts.get(0))?"screen":"selection")+"\n");
            }
            names.flush();
            int count=0;
            for(int id:selected){
                if(saved.contains(id))continue;
                var a=all.get(id);
                run(out,a,0,SCREEN,RepeatFilters.N[0]);run(out,a,1,0,RepeatFilters.N[1]);
                if(++count%10==0)System.out.printf(Locale.ROOT,"Completed %d, %.1fs%n",count,elapsed());
            }
            System.out.printf(Locale.ROOT,"Done, %.1fs%n",elapsed());
        }
    }
}
