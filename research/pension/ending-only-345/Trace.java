import java.util.*;
import java.nio.file.*;

// Locate all 50% cases inside the only three main groups whose maxima passed the cutoff.
// Read the existing stage counts, then retain only successful candidate paths not already stored.
final class Trace {
    public static void main(String[] args)throws Exception{
        var groups=new HashSet<Integer>();
        var stored=new HashSet<Integer>();
        for(String filename:List.of("locked.csv","retrospective.csv")){
            for(String row:Files.readAllLines(Path.of(filename)).subList(1,33)){
                var u=row.split(",");
                int i=Integer.parseInt(u[0])-EndingLab.BASE;
                stored.add(i);
                if(filename.startsWith("retrospective")&&Integer.parseInt(u[11])>164)groups.add(EndingLab.group(i));
            }
        }
        int[] values=EndingLab.read(345);
        var e=new EndingLab();
        var ids=new ArrayList<Integer>();
        for(int i=0;i<EndingLab.N;i++)if(groups.contains(EndingLab.group(i)))ids.add(i);
        e.start(values);
        for(int r=18;r<=345;r++){
            e.signals.prepare(e.past,r);
            for(int i:ids)e.account(i,e.one(i),values[r-1],true);
            e.past[r-1]=values[r-1];
        }
        var fingerprints=new HashSet<String>();var extra=new ArrayList<Integer>();
        try(var out=EndingLab.create("above.csv")){
            out.write(Real.FORMAT+",four,sum5to9,hash1,hash2\n");
            for(int i:ids)if(e.total[i]/10000>164&&fingerprints.add(e.h1[i]+":"+e.h2[i])){
                if(!stored.contains(i))extra.add(i);
                out.write(EndingSignals.describe(i)+","+e.total[i]/10000+","+e.total[i]%10000+","+
                    Long.toHexString(e.h1[i])+","+Long.toHexString(e.h2[i])+"\n");
            }
        }
        var z=Files.readString(Path.of("retrospective-counts.txt")).split(" ");
        if(fingerprints.size()!=Integer.parseInt(z[6])+Integer.parseInt(z[7]))throw new IllegalStateException("Missing paths");
        var temp=new int[345];Arrays.fill(temp,-1);temp[0]=values[0];
        try(var out=EndingLab.create("extra-paths.csv")){
            out.write("id,round,previous,actual,removed,final4,alive\n");
            for(int r=2;r<=345;r++){
                e.signals.prepare(temp,r);
                for(int i:extra){
                    int code=e.one(i),mask=1023;
                    String removed="",keep="";
                    for(int a=0;a<6;a++){
                        int x=(code>>(a*4))&15;
                        mask^=1<<x;removed+=x;
                    }
                    for(int x=0;x<10;x++)if((mask&(1<<x))!=0)keep+=x;
                    out.write((i+EndingLab.BASE)+","+r+","+temp[r-2]+","+values[r-1]+","+removed+","+keep+","+
                        EndingLab.survived(code,values[r-1])+"\n");
                }
                temp[r-1]=values[r-1];
            }
        }
        System.out.println("Additional paths "+extra.size()+" of "+fingerprints.size());
    }
}
