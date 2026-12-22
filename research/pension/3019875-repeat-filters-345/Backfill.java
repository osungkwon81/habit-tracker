import java.util.*;
import java.nio.file.*;

// Complete the 18..156 diagnostic for extra finalists only. No changes to the frozen roster.
final class Backfill {
    public static void main(String[] args)throws Exception{
        Set<Integer> done=new HashSet<>();
        for(String row:Files.readAllLines(Path.of("retrospective-locked.txt")))done.add(Integer.parseInt(row.split(" ")[0]));
        var extra=new ArrayList<Alternatives>();
        for(String row:Files.readAllLines(Path.of("widen-list.txt"))){
            int id=Integer.parseInt(row.split(" ")[0]);
            if(done.contains(id))continue;
            var a=new Alternatives(id);
            if(!row.startsWith(a.settings()+" "))throw new IllegalStateException("Missing setting");
            extra.add(a);
        }
        long start=System.nanoTime();
        RepeatFilters.classify();Campaign.load(156);
        for(int r=6;r<65;r++)Directions.frames[r]=new Directions.Frame(Arrays.copyOfRange(Directions.targets,1,r));
        try(var out=Files.newBufferedWriter(Path.of("backfill.csv"),StandardOpenOption.CREATE_NEW)){
            out.write("method,panel,round,n,seventh,sixth,first,multi,any,pairs\n");
            for(var a:extra){
                for(int r=18;r<=156;r++){
                    if(a.family==10 && r-8-3*(a.mode%4)<6)
                        throw new IllegalStateException("Insufficient history, cannot extend model "+a.id);
                    a.prepare(r);
                    for(int h=0;h<2;h++){
                        int n=RepeatFilters.N[h];
                        long[] d=new long[6];
                        for(int i=0;i<n;i++){
                            int offset=h==0?1600000000+i*3011:1830000000+i*3307;
                            int[] p=a.generate(Compare.seed(r,offset));
                            Campaign.check(p,true,a.id,r);
                            Compare.tally(p,Directions.targets[r],d);
                        }
                        if(d[0]+d[1]!=d[3]+d[4]||d[5]!=n)throw new IllegalStateException("Bad counts");
                        out.write(a.id+","+h+","+r+","+n+","+Compare.join(d).replace(' ',',')+"\n");
                    }
                }
            }
        }
        System.out.printf(Locale.ROOT,"%d extra methods backfilled. %.1fs%n",extra.size(),(System.nanoTime()-start)/1e9);
    }
}
