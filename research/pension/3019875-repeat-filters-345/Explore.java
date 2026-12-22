import java.io.*;
import java.nio.file.*;
import java.time.Instant;
import java.util.*;
import java.util.zip.GZIPOutputStream;

final class Explore {
    static final int[] OFF={120000000,160000000,200000000,240000000};
    static final int[] INC={8147,8209,8263,8291};
    static final int[] N={48,384,32,1024};
    static final int[] FROM={97,127,157,157};
    static final int[] TO={126,156,345,345};
    static final int KEEP=24;
    record Score(int id,int score,Campaign.Signature hash,long[] row) {
        String line(){
            return id+" "+score+" "+Compare.join(row)+" "+Long.toHexString(hash.a())+"."+Long.toHexString(hash.b())+"\n";
        }
    }
    static final Comparator<Score> order=Comparator.comparingInt(Score::score).reversed().thenComparingInt(Score::id);
    static Score score(int id,int stage,long[] base){
        var a=id==RepeatFilters.BASE?null:new Alternatives(id);
        long[] row=new long[10];
        long left=0x15551223aaa72411L,right=0x13eacf13a113df8dL;
        int split=(TO[stage]+1-FROM[stage])/3;
        for(int r=FROM[stage];r<=TO[stage];r++){
            if(a!=null)a.prepare(r);
            int seg=(r-FROM[stage])/split;
            for(int i=0;i<N[stage];i++){
                long seed=Compare.seed(r,OFF[stage]+INC[stage]*i);
                int[] path=a==null?RepeatFilters.player.predict(Directions.frames[r],seed,true):a.generate(seed);
                Campaign.check(path,true,id,r);
                if(path[1]%10!=path[2]%10)throw new IllegalStateException("Pair mismatch");
                int target=Directions.targets[r],hits=0;
                for(int v:path){
                    left=(left^v)*0x100000001b3L;
                    right=Long.rotateLeft(right+v,21)*0x9e3779b97f4a7c15L;
                    if(v%10==target%10) {
                        hits++;
                        if(v%100==target%100)row[6]++;
                        if(v==target)row[7]++;
                    }
                }
                if(hits>0){row[seg]++;row[seg+3]+=hits;row[8]++;row[9]+=hits;}
            }
        }
        int h=(int)(row[8]-base[8]),t=(int)(row[9]-base[9]);
        int floor=Math.min(h,t);
        for(int j:new int[]{0,1,3,4})floor=Math.min(floor,3*(int)(row[j+1]-row[j]));
        int value=10*floor+2*(h+t)+(int)(row[6]-base[6]);
        return new Score(id,value,new Campaign.Signature(left,right),row);
    }
    static void phase(boolean after,long seconds)throws Exception{
        String label=after?"retrospective":"prior";
        int stage=after?2:0;
        Campaign.load(TO[stage]);
        int[] schedule=PensionPool.deck(Alternatives.V,0x5ac13019875L);
        var top=new ArrayList<TreeSet<Score>>();
        for(int j=0;j<Alternatives.F;j++)top.add(new TreeSet<>(order));
        var seen=new HashSet<Campaign.Signature>();
        var base=score(RepeatFilters.BASE,stage,new long[10]);
        int tested=0;
        long start=System.nanoTime(),next=start+60000000000L;
        System.out.println(label+" started "+Instant.now());
        try(var out=new BufferedWriter(new OutputStreamWriter(new GZIPOutputStream(Files.newOutputStream(
                Path.of(label+"-search.txt.gz"),StandardOpenOption.CREATE_NEW))))){
            out.write(base.line());
            seen.add(base.hash);
            for(int v:schedule){
                for(int f=0;f<Alternatives.F;f++){
                    int id=Alternatives.START+v*Alternatives.F+f+1;
                    var candidate=score(id,stage,base.row);
                    tested++;
                    if(!seen.add(candidate.hash))continue;
                    out.write(candidate.line());
                    var list=top.get(f);
                    if(list.size()<KEEP || order.compare(candidate,list.last())<0) {
                        list.add(candidate);if(list.size()>KEEP)list.pollLast();
                    }
                }
                long now=System.nanoTime();
                if(now>=next){
                    System.out.printf(Locale.ROOT,"%s %d, unique %d, %.1fs%n",label,tested,seen.size()-1,(now-start)/1e9);
                    next=now+60000000000L;
                }
                if(now-start>seconds*1000000000L)break;
            }
        }
        String info=tested+" "+(seen.size()-1)+" "+(System.nanoTime()-start)/1e9;
        System.out.println(label+" screened "+info);
        seen.clear();
        stage++;
        if(!after)Campaign.load(TO[stage]);
        base=score(RepeatFilters.BASE,stage,new long[10]);
        seen.add(base.hash);
        try(var out=Files.newBufferedWriter(Path.of(label+"-selection.txt"),StandardOpenOption.CREATE_NEW);
            var locked=Files.newBufferedWriter(Path.of(label+"-locked.txt"),StandardOpenOption.CREATE_NEW)){
            out.write(base.line());
            for(var list:top){
                if(list.size()!=KEEP)throw new IllegalStateException("Incomplete screen");
                var saved=new TreeSet<Score>(order);
                for(var first:list){
                    var c=score(first.id,stage,base.row);
                    out.write(c.line());
                    if(seen.add(c.hash))saved.add(c);
                }
                var winner=saved.first();
                locked.write(new Alternatives(winner.id).settings()+" "+winner.score+"\n");
            }
        }
        String lock=info+" "+(System.nanoTime()-start)/1e9+" "+Instant.now();
        Files.writeString(Path.of(label+"-timing.txt"),lock+"\n",StandardOpenOption.CREATE_NEW);
        System.out.println(label+" locked "+lock);
    }
    public static void main(String[] args)throws Exception{
        RepeatFilters.classify();
        phase(false,410);
        phase(true,1240);
    }
}
