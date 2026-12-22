import java.time.Instant;
import java.util.*;
import java.nio.file.*;

// Extra selection-bias diagnostic, in its own JVM. Keep the first-stage signal families
// of A and B fixed, but screen the parent strategies again inside each random history.
final class Reselect {
    record Candidate(int id,int hits,int rise,boolean pass) {
        boolean beats(Candidate other){
            if(other==null)return true;
            if(pass!=other.pass)return pass;
            if(hits!=other.hits)return hits>other.hits;
            if(rise!=other.rise)return rise>other.rise;
            return id<other.id;
        }
    }
    static final int[] groups={10,22}; // first signal families 5, 11; prior digit always excluded.
    static int margin(int[] v){
        return Math.min(Math.min(v[1]-v[0],Math.min(v[2]-v[1],v[3]-v[2])),Math.min(v[5]-v[4],v[6]-v[5]));
    }
    static void compare(Candidate[] best,Candidate option){
        int group=Trend.group(option.id-Trend.BASE);
        for(int j=0;j<2;j++)if(group==groups[j]&&option.beats(best[j]))best[j]=option;
    }
    static void matchParents()throws Exception{
        String src=Inputs.OLD+"trend-roster.csv";
        var best=new Candidate[2];
        var list=Files.readAllLines(Path.of(src));
        for(int line=1;line<list.size();line++){
            var s=list.get(line).split(",");
            if(s[12].equals("0")&&s[13].equals("0"))continue;
            int[] parts=new int[7];
            for(int j=0;j<7;j++)parts[j]=Integer.parseInt(s[16+j]);
            compare(best,new Candidate(Integer.parseInt(s[0]),Integer.parseInt(s[14]),margin(parts),s[13].equals("1")));
        }
        for(int m=0;m<2;m++)if(best[m].id!=Inputs.IDS[m])throw new IllegalStateException("Parent mismatch");
    }
    static Candidate[] parents(Trend prior,int[] data){
        prior.lock(data);prior.finish(data,true);
        Candidate[] best=new Candidate[2];
        for(int j=0;j<2;j++){
            int idx=prior.winnerIds[groups[j]];
            best[j]=new Candidate(Trend.BASE+idx,prior.sumId(idx,18,345),0,false);
        }
        for(int idx:prior.passing){
            int[] parts=new int[7];
            for(int j=0;j<7;j++)parts[j]=prior.sumId(idx,Trend.L[j],Trend.L[j]+(j<4?81:62));
            compare(best,new Candidate(Trend.BASE+idx,prior.sumId(idx,18,345),margin(parts),true));
        }
        return best;
    }
    public static void main(String[] args)throws Exception{
        matchParents();
        Instant end=Instant.parse(args[0]);
        var prior=new Trend();var model=new Trial();
        int[] data=new int[345];
        System.out.println("Original two parent IDs reproduced. Random reselection starts "+Instant.now());
        long next=System.nanoTime()+180000000000L;
        try(var out=EndingLab.create("reselected.csv")){
            out.write("trial,parentA,parentB,hitsA,hitsB,passedA,passedB,peak,peakRising,peakAll,seconds\n");
            int i=0;
            while(Instant.now().isBefore(end)){
                long start=System.nanoTime();
                var rng=new SplittableRandom(2026121710000L+i);
                for(int r=0;r<345;r++)data[r]=rng.nextInt(10);
                Candidate[] chosen=parents(prior,data);
                for(int j=0;j<2;j++)Inputs.IDS[j]=chosen[j].id;
                model.lock(data,false,null);model.finish(data,false,null);
                long now=System.nanoTime();
                out.write(i+","+chosen[0].id+","+chosen[1].id+","+chosen[0].hits+","+chosen[1].hits+","+
                    (chosen[0].pass?1:0)+","+(chosen[1].pass?1:0)+","+model.counts[10]+","+model.counts[11]+","+
                    (Trial.all(model.stats[model.topAll])?model.stats[model.topAll][0]:0)+","+(now-start)/1e9+"\n");
                out.flush();i++;
                if(i==1||now>=next){
                    System.out.printf(Locale.ROOT,"Reselected parents on %d histories. Last %.1fs%n",i,(now-start)/1e9);
                    if(i!=1)next=now+240000000000L;
                }
            }
            System.out.println("Finished "+i+" histories with parent reselection at "+Instant.now());
        }
    }
}
