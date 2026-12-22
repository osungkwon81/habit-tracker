import java.nio.file.*;
import java.time.Instant;
import java.util.*;

final class Repeat {
    // A second seed panel to assess simulation noise only. Never used to change the shortlist.
    static final int COUNT = 24576;
    static int offset(int i) { return 1830000000 + 3307*i; }
    public static void main(String[] args) throws Exception {
        long start=System.nanoTime();
        var ids=Replay.ids();
        Campaign.load(345);
        var ref=new Confirm.Panel(List.of(0,Reference.BASE,-1));
        var candidate=new Replay.Trial(ids);
        System.out.println("Replication start "+Instant.now());
        for(int i=0;i<COUNT;i++) {
            ref.play(offset(i));
            candidate.play(offset(i));
            if((i+1)%2048==0)System.out.printf("replication %d, %.1fs%n",i+1,(System.nanoTime()-start)/1e9);
        }
        ref.save("repeat-reference");
        candidate.save("repeat-mixed");
        Files.writeString(Path.of("repeat-time.txt"),(System.nanoTime()-start)/1e9+"\n",StandardOpenOption.CREATE_NEW);
    }
}
