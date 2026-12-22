import java.nio.file.*;
import java.util.*;

// Diagnostic only: apply already locked retrospective settings to a disjoint, earlier period.
// These old draws are not prospectively held out and must not be used to select a replacement.
final class Earlier {
    public static void main(String[] args)throws Exception{
        if(!Files.isRegularFile(Path.of("validation-lock.sha256"))) throw new IllegalStateException("Missing lock");
        long started=System.nanoTime();
        RepeatFilters.classify();
        Campaign.load(156);
        for(int r=6;r<65;r++)Directions.frames[r]=new Directions.Frame(Arrays.copyOfRange(Directions.targets,1,r));
        var selected=new ArrayList<Alternatives>();
        for(String line:Files.readAllLines(Path.of("retrospective-locked.txt"))){
            var a=new Alternatives(Integer.parseInt(line.split(" ")[0]));
            if(!line.startsWith(a.settings()+" "))throw new IllegalStateException("Parameters changed");
            selected.add(a);
        }
        if(selected.size()!=12)throw new IllegalStateException("Expected twelve retrospective strategies");
        try(var out=Files.newBufferedWriter(Path.of("earlier.csv"),StandardOpenOption.CREATE_NEW)){
            out.write("method,panel,round,n,seventh,sixth,first,multi,any,pairs\n");
            for(int r=18;r<=156;r++){
                for(var a:selected){
                    a.prepare(r);
                    for(int h=0;h<=1;h++){
                        long[] row=new long[6];
                        int n=RepeatFilters.N[h];
                        for(int j=0;j<n;j++){
                            int offset=h==0?1600000000+j*3011:1830000000+j*3307;
                            int[] path=a.generate(Compare.seed(r,offset));
                            Campaign.check(path,true,a.id,r);
                            if(path[1]%10!=path[2]%10)throw new IllegalStateException("Bad pair");
                            Compare.tally(path,Directions.targets[r],row);
                        }
                        if(row[0]+row[1]!=row[3]+row[4] || row[5]!=n)throw new IllegalStateException("Bad totals");
                        out.write(a.id+","+h+","+r+","+n+","+Compare.join(row).replace(' ',',')+"\n");
                    }
                }
                if(r%40==0 || r==156)System.out.printf(Locale.ROOT,"Earlier through %d, %.1fs%n",r,(System.nanoTime()-started)/1e9);
            }
        }
    }
}
