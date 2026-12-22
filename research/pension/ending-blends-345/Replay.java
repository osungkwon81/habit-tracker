import java.util.*;
import java.nio.file.*;
import java.io.*;
import java.util.zip.GZIPInputStream;

final class Replay {
    record Expected(int[] stats,long h,long g){}
    static final Map<Integer,Blend> byId=new HashMap<>();
    static final TreeSet<Integer> ids=new TreeSet<>();
    static final TreeSet<Integer> checkTies=new TreeSet<>();
    static int best;
    static void select()throws Exception{
        for(String line:Files.readAllLines(Path.of("lock.sha256"))){
            String[] parts=line.split("  ");
            if(!EndingLab.digest(parts[1]).equals(parts[0]))throw new IllegalStateException("Selection lock changed");
        }
        for(Blend c:Blend.ALL)byId.put(c.id,c);
        best=Integer.parseInt(Files.readAllLines(Path.of("overall.csv")).get(1).split(",")[1]);
        var rows=Files.readAllLines(Path.of("roster.csv"));
        for(int k=1;k<rows.size();k++)ids.add(Integer.parseInt(rows.get(k).split(",")[0]));
        checkTies.addAll(ids);
        if(best!=77125197)throw new IllegalStateException("Unexpected ablation settings");
        // Same transforms, no recent weighting. Also keep recent weighting but no position change.
        ids.add(72005883);ids.add(75031245);
        for(int k=0;k<8;k++)ids.add(best+16*k);
        checkTies.addAll(ids);
        ids.add(Inputs.A);ids.add(Inputs.B);
        checkTies.add(Inputs.A);checkTies.add(Inputs.B);
    }
    static Map<Integer,Expected> existing()throws Exception{
        Map<Integer,Expected> result=new HashMap<>();
        Set<String> seen=new HashSet<>();
        try(var in=new BufferedReader(new InputStreamReader(new GZIPInputStream(Files.newInputStream(Path.of("scores.csv.gz")))))){
            String line=in.readLine();
            while((line=in.readLine())!=null){
                String[] fields=line.split(",");
                int id=Integer.parseInt(fields[0]);
                if(!ids.contains(id)&&Integer.parseInt(fields[1])<181)continue;
                int[] v=new int[13];for(int j=0;j<v.length;j++)v[j]=Integer.parseInt(fields[j+1]);
                if(Trial.target(v,false)&&seen.add(fields[14]+":"+fields[15])){
                    ids.add(id);checkTies.add(id);
                }
                if(ids.contains(id))result.put(id,new Expected(v,Long.parseUnsignedLong(fields[14],16),Long.parseUnsignedLong(fields[15],16)));
            }
        }
        if(seen.size()!=26)throw new IllegalStateException("Unexpected number of hits");
        return result;
    }
    static long path(int id,Inputs.Draw d){
        return id==Inputs.A?d.ref[0]:id==Inputs.B?d.ref[1]:byId.get(id).generate(d);
    }
    static long counterfactual(Blend c,Inputs.Draw d){
        int mask=1023^(1<<d.previous);
        long path=mask;
        for(int n=8;n>=4;n--){
            int w=n>=c.cut?c.wa:c.wb;
            int digit=Blend.arg(d.scores[c.formA],d.scores[8+c.formB],(9-n)*10,mask,w,0,0,d.ties,false);
            mask^=1<<digit;path=Inputs.pack(path,n,mask);
        }
        return path;
    }
    static void report()throws Exception{
        select();
        var expected=existing();
        var hist=new Inputs();
        int[] data=EndingLab.read(345);
        hist.fill(data,2,345,EndingSignals.TIE,Inputs.archived());
        try(var out=EndingLab.create("paths.csv");var specs=EndingLab.create("checked.csv")){
            out.write("id,round,prev,y,s9,s8,s7,s6,s5,s4,without,weightFirst,weightLast\n");
            specs.write(Blend.HEADER+","+Trial.SCORE+"\n");
            for(int k:ids){
                int[] v=new int[13];Blend c=byId.get(k);
                long h=0,g=0;
                for(int r=2;r<=345;r++){
                    Inputs.Draw d=hist.draws[r];
                    long p=path(k,d);
                    Trial.update(v,r,p,data[r-1]);
                    if(r>=18){h=(h^p)*0x100000001b3L;g=Long.rotateLeft(g+p+0x739b7fa3142b2e21L,19)*0x9e3779b97f4a7c15L;}
                    int f=-1,l=-1,without=-1;
                    if(c!=null){
                        Trial.verify(r,p,c,d);
                        if(c.family==4||c.family==6)without=Inputs.set(counterfactual(c,d),4);
                        if(c.gain>0){
                            f=Math.min(32,Math.max(0,c.wa+c.gain*d.gap[c.history][1]));
                            l=Math.min(32,Math.max(0,c.wb+c.gain*d.gap[c.history][5]));
                        }
                    }
                    out.write(k+","+r+","+d.previous+","+data[r-1]);
                    for(int n=9;n>=4;n--)out.write(","+Inputs.set(p,n));
                    out.write(","+without+","+f+","+l+"\n");
                }
                if(c!=null){
                    var e=expected.get(k);
                    if(e==null||h!=e.h||g!=e.g||!Arrays.equals(v,e.stats))throw new IllegalStateException("Path mismatch "+k);
                    specs.write(c.description()+","+Trial.joined(v)+"\n");
                }
            }
        }
        System.out.println("Verified all six stages for both reference strategies and "+expected.size()+" settings; "+
            checkTies.size()+" strategies for tie sensitivity");
        try(var out=EndingLab.create("tie-check.csv")){
            out.write("id,seed,"+Trial.SCORE+"\n");
            for(int i=0;i<256;i++){
                hist.fill(data,2,345,400000000L+1013L*i,null);
                for(int k:checkTies){
                    int[] v=new int[13];
                    for(int r=2;r<=345;r++)Trial.update(v,r,path(k,hist.draws[r]),data[r-1]);
                    out.write(k+","+i+","+Trial.joined(v)+"\n");
                }
            }
        }
        System.out.println("Completed 256 tie permutations");
    }
    public static void main(String[] args)throws Exception{report();}
}
