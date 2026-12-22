import java.nio.file.*;
import java.time.*;
import java.util.*;

public final class Calibrate {
    public static void main(String[] args)throws Exception{
        for(String line:Files.readAllLines(Path.of("selection.sha256"))){
            String[] s=line.split("  ",2);
            if(!EndingLab.digest(s[1]).equals(s[0]))throw new IllegalStateException("Changed input "+s[1]);
        }
        var budget=Instant.parse(args[0]);
        long start=System.nanoTime(),next=start+60000000000L;
        var engine=new EndingLab();
        int[] history=new int[345],early=new int[EndingLab.N];
        int k=0;
        System.out.println("Random histories start "+Instant.now()+", stopping around "+budget);
        try(var out=EndingLab.create("null.csv")){
            out.write("trial,training,chosenLater,chosenTotal,bestLater32,bestFull,bestForced,bestFree,bothAbove,chosenDelta9,previousDifferent,seconds\n");
            while(Instant.now().isBefore(budget)){
                long before=System.nanoTime();
                var random=new SplittableRandom(202612170000L+k);
                for(int j=0;j<345;j++)history[j]=random.nextInt(10);
                engine.start(history);
                engine.through(history,18,156,false);
                System.arraycopy(engine.total,0,early,0,early.length);
                int[] finalists=EndingLab.leaders(early);
                int winner=EndingLab.best(early,finalists);
                engine.through(history,157,345,false);
                int high=0,exclude=0,free=0,both=0;
                for(int i:finalists)high=Math.max(high,(engine.total[i]-early[i])/10000);
                for(int i=0;i<early.length;i++){
                    int t=engine.total[i]/10000;
                    if((i&1)==0)exclude=Math.max(exclude,t);else free=Math.max(free,t);
                    if(early[i]/10000>=70&&(engine.total[i]-early[i])/10000>=95)both=1;
                }
                int fresh=(engine.total[winner]-early[winner])/10000;
                int diff=0;
                for(int j=156;j<345;j++)if(history[j]!=history[j-1])diff++;
                double duration=(System.nanoTime()-before)/1e9;
                out.write(k+","+early[winner]/10000+","+fresh+","+engine.total[winner]/10000+","+high+","+
                    Math.max(exclude,free)+","+exclude+","+free+","+both+","+(9*fresh-4*diff)+","+diff+","+duration+"\n");
                out.flush();k++;
                long now=System.nanoTime();
                if(k==1||now>=next){
                    System.out.printf(Locale.ROOT,"%d histories; %.1fs elapsed; %.2fs last%n",k,(now-start)/1e9,duration);
                    if(k!=1)next=now+240000000000L;
                }
            }
        }
        System.out.println("Completed "+k+" random histories at "+Instant.now());
    }
}
