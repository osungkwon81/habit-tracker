import java.util.*;
import java.io.*;
import java.nio.file.*;

// Descriptive breakdown of the highest-scoring retrospective choice. Never feeds back into Validate.
final class Isolate {
    public static void main(String[] args) throws Exception {
        int winner=17047272;
        String top=Files.readAllLines(Path.of("retrospective-locked.txt")).stream()
            .max(Comparator.comparingInt(s->Integer.parseInt(s.split(" ")[7]))).orElseThrow();
        var fixed=new Alternatives(winner);
        if(!top.startsWith(fixed.settings()+" ") || fixed.filter!=1)throw new IllegalStateException("Expected leading rule");
        var all=new Alternatives[4];
        for(int i=0;i<4;i++) {
            var rule=all[i]=new Alternatives(winner+(i-1)*2048*Alternatives.F);
            if(rule.filter!=i || rule.family!=fixed.family || rule.mode!=fixed.mode || rule.weight!=fixed.weight ||
                 rule.window!=fixed.window || rule.mix!=fixed.mix)throw new IllegalStateException("Unmatched");
            System.out.println(rule.settings());
        }
        RepeatFilters.classify();
        Campaign.load(345);
        for(int r=18;r<65;r++)Directions.frames[r]=new Directions.Frame(Arrays.copyOfRange(Directions.targets,1,r));
        long start=System.nanoTime();
        try(var out=Files.newBufferedWriter(Path.of("isolate.csv"),StandardOpenOption.CREATE_NEW);
            var events=Files.newBufferedWriter(Path.of("isolate-first.csv"),StandardOpenOption.CREATE_NEW)){
            out.write("id,filter,panel,round,n,seventh,sixth,first,multi,any,pairs\n");
            events.write("id,round,offset,slot\n");
            for(int r=18;r<=345;r++){
                for(var obj:all){
                    obj.prepare(r);
                    for(int h=0;h<2;h++){
                        int n=RepeatFilters.N[h];
                        long[] row=new long[6];
                        for(int i=0;i<n;i++){
                            int offset=h==0?1600000000+i*3011:1830000000+i*3307;
                            int[] path=obj.generate(Compare.seed(r,offset));
                            Campaign.check(path,true,obj.id,r);
                            if(path[1]%10!=path[2]%10)throw new IllegalStateException("Pair mismatch");
                            int y=Directions.targets[r];
                            for(int j=0;j<4;j++){
                                if(!RepeatFilters.allowed(obj.filter,path[j]))throw new IllegalStateException("Filter mismatch");
                                if(path[j]==y)events.write(obj.id+","+r+","+offset+","+(j+1)+"\n");
                            }
                            Compare.tally(path,y,row);
                        }
                        if(row[0]+row[1]!=row[3]+row[4]||row[5]!=n)throw new IllegalStateException();
                        out.write(obj.id+","+obj.filter+","+h+","+r+","+n+","+Compare.join(row).replace(' ',',')+"\n");
                    }
                }
                if(r==156||r==345)System.out.printf(Locale.ROOT,"%d %.1fs%n",r,(System.nanoTime()-start)/1e9);
            }
        }
    }
}
