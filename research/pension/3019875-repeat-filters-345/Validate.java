import java.io.*;
import java.time.Instant;
import java.nio.file.*;
import java.security.MessageDigest;
import java.util.*;

final class Validate {
    static final int FIRST=157, LAST=345, BATCH=64;
    static final List<Integer> ids=new ArrayList<>(List.of(0,1,2,3,4));
    static final List<Alternatives> methods=new ArrayList<>();
    static long[][][][] stats;
    static long[] hashes;
    static final StringBuilder events=new StringBuilder("method,round,offset,slot\n");
    static String digest(String file) throws Exception {
        return HexFormat.of().formatHex(MessageDigest.getInstance("SHA-256").digest(Files.readAllBytes(Path.of(file))));
    }
    static void lock()throws Exception{
        var proof=new StringBuilder();
        for(String label:List.of("prior","retrospective")){
            List<String> lines=Files.readAllLines(Path.of(label+"-locked.txt"));
            if(lines.size()!=Alternatives.F)throw new IllegalStateException("Not all families locked");
            for(int f=0;f<lines.size();f++){
                String line=lines.get(f);
                int id=Integer.parseInt(line.split(" ")[0]);
                var a=new Alternatives(id);
                if(a.family!=f || !line.startsWith(a.settings()+" "))throw new IllegalStateException("Config mismatch");
                if(!ids.contains(id)){ids.add(id);methods.add(a);}
            }
        }
        for(String file:List.of("search-plan.json","prior-locked.txt","retrospective-locked.txt","RepeatFilters.java",
            "Explore.java","Alternatives.java","Validate.java","../eight-directions-345/Directions.java",
            "../eight-directions-345/Campaign.java","../unified-500-345/Compare.java","../unified-500-345/PensionPool.java",
            "../unified-500-345/history.txt")){
            proof.append(digest(file)).append("  ").append(file).append('\n');
        }
        Files.writeString(Path.of("validation-lock.sha256"),proof,StandardOpenOption.CREATE_NEW);
        hashes=new long[ids.size()];
        stats=new long[ids.size()][2][LAST+1][13];
    }
    static void record(int m,int r,int offset,int half,int[] p,boolean refAny,boolean refFirst){
        Campaign.check(p,true,ids.get(m),r);
        if(p[1]%10!=p[2]%10)throw new IllegalStateException("Bad pair");
        int target=Directions.targets[r];
        var row=stats[m][half][r];
        Compare.tally(p,target,row);
        boolean hit=false;
        for(int j=0;j<4;j++){
            int n=p[j];
            if(n%10==target%10)hit=true;
            if(n==target){
                if(refFirst)row[6]++;
                events.append(ids.get(m)).append(',').append(r).append(',').append(offset).append(',').append(j+1).append('\n');
            }
            if(n%1000==target%1000)row[9]++;
            if(n%10000==target%10000)row[10]++;
            if(n%100000==target%100000)row[11]++;
            hashes[m]=(hashes[m]^n)*0x100000001b3L;
        }
        if(hit&&!refAny)row[7]++;
        if(!hit&&refAny)row[8]++;
        if(Arrays.equals(p,RepeatFilters.issued[0]))row[12]++;
    }
    static void block(int from) {
        for(int r=FIRST;r<=LAST;r++){
            for(var a:methods)a.prepare(r);
            for(int s=from;s<from+BATCH;s++){
                int offset=Math.toIntExact(350000000L+433L*s);
                long seed=Compare.seed(r,offset);
                var frame=Directions.frames[r];
                var ref=RepeatFilters.player.predict(frame,seed,true);
                RepeatFilters.issued[0]=ref;
                int target=Directions.targets[r];
                boolean any=PensionPool.used(ref,4,target,10);
                boolean exact=PensionPool.used(ref,4,target,1000000);
                record(0,r,offset,s%2,ref,any,exact);
                for(int m=1;m<5;m++){
                    boolean reuse=m<4;
                    if(reuse)for(int n:RepeatFilters.issued[m-1])if(!RepeatFilters.allowed(m,n)){reuse=false;break;}
                    if(reuse)System.arraycopy(RepeatFilters.issued[m-1],0,RepeatFilters.issued[m],0,4);
                    else RepeatFilters.issue(r,m,seed);
                    record(m,r,offset,s%2,RepeatFilters.issued[m],any,exact);
                }
                for(int m=5;m<ids.size();m++)
                    record(m,r,offset,s%2,methods.get(m-5).generate(seed),any,exact);
            }
        }
    }
    static void finish(int n,double seconds)throws Exception{
        if(Arrays.stream(hashes).distinct().count()!=hashes.length)throw new IllegalStateException("Duplicate output");
        try(var out=Files.newBufferedWriter(Path.of("validation.csv"),StandardOpenOption.CREATE_NEW)){
            out.write("method,half,round,n,seventh,sixth,first,multi,any,pairs,kept,gained,lost,three,four,five,same\n");
            for(int j=0;j<ids.size();j++)for(int h=0;h<2;h++)for(int r=FIRST;r<=LAST;r++){
                long[] d=stats[j][h][r],b=stats[0][h][r];
                if(d[0]+d[1]!=d[3]+d[4] || d[5]!=n/2 || d[4]-b[4]!=d[7]-d[8] || d[6]>b[2] ||
                   d[1]<d[9] || d[9]<d[10] || d[10]<d[11] || d[11]<d[2] || d[2]<d[6])
                    throw new IllegalStateException("Totals "+j+" "+r);
                out.write(ids.get(j)+","+h+","+r+","+(n/2)+","+Compare.join(d).replace(' ',',')+"\n");
            }
        }
        Files.writeString(Path.of("validation-first.csv"),events,StandardOpenOption.CREATE_NEW);
        Files.writeString(Path.of("validation-hashes.txt"),ids+"\n"+Arrays.toString(hashes)+"\n",StandardOpenOption.CREATE_NEW);
        Files.writeString(Path.of("validation-timing.txt"),n+" "+seconds+" "+Instant.now()+"\n",StandardOpenOption.CREATE_NEW);
    }
    public static void main(String[] args)throws Exception{
        lock();
        RepeatFilters.classify();
        Campaign.load(LAST);
        long duration=Long.parseLong(args[0])*1000000000L;
        long start=System.nanoTime(),next=start+60000000000L;
        System.out.println("Validation "+ids.size()+" models on "+Instant.now()+", budget "+args[0]+"s");
        int n=0;
        do{
            block(n);
            n+=BATCH;
            long now=System.nanoTime();
            if(now>=next){
                System.out.printf(Locale.ROOT,"%.1fs, %d seeds, %,d sets of four per method%n",(now-start)/1e9,n,n*189L);
                next=now+90000000000L;
            }
        }while(System.nanoTime()-start<duration);
        finish(n,(System.nanoTime()-start)/1e9);
        System.out.println("Finished "+n+" seeds, "+ids.size()+" arms");
    }
}
