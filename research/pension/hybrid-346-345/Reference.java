import java.util.*;
import java.time.Instant;
import java.nio.file.*;

final class Reference {
    static final int N = 20480, BASE = 3019875;
    static int offset(int i) { return 1600000000 + 3011*i; }
    static final int[] ORIGINAL = {0,104729,32452843};
    public static void main(String[] args) throws Exception {
        long start = System.nanoTime();
        System.out.println("Reference replay " + Instant.now());
        Campaign.load(345);
        var ids = List.of(0,BASE,-1);
        var orig = new Confirm.Panel(ids);
        for (int offset : ORIGINAL) orig.play(offset);
        orig.save("reference-old");
        var panel = new Confirm.Panel(ids);
        for (int i=0;i<N;i++) {
            panel.play(offset(i));
            if ((i+1)%2048==0) System.out.printf("%d sets of seeds %.1fs%n",i+1,(System.nanoTime()-start)/1e9);
        }
        panel.save("reference");
        Files.writeString(Path.of("reference-time.txt"), (System.nanoTime()-start)/1e9+"\n", StandardOpenOption.CREATE_NEW);
    }
}
