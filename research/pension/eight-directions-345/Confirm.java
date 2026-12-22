import java.io.*;
import java.nio.file.*;
import java.time.Instant;
import java.util.*;

/** Holdout evaluation. The configuration list is locked before the replay opens rounds 157–345. */
final class Confirm {
    static final int FIRST = Campaign.FIRST, LAST = Campaign.LAST;
    static class Panel {
        final List<Integer> keys;
        final long[][][][] scores;
        final long[] fingerprints;
        final StringBuilder first = new StringBuilder();
        final int[] n = new int[2];
        int seeds;
        Panel(List<Integer> keys) {
            this.keys = keys;
            scores = new long[keys.size()][2][LAST+1][6];
            fingerprints = new long[keys.size()];
        }
        void record(int j, int half, int r, int[] path, int offset) {
            int target = Directions.targets[r];
            Compare.tally(path, target, scores[j][half][r]);
            for (int slot = 0; slot < 4; slot++) {
                fingerprints[j] = (fingerprints[j] ^ path[slot]) * 0x100000001B3L;
                if (path[slot] == target)
                    first.append(keys.get(j)).append(' ').append(r).append(' ').append(offset).append(' ')
                        .append(slot + 1).append('\n');
            }
        }
        void play(int offset) {
            // Block assignment keeps both pairing policies balanced within each half.
            int half = seeds / 2 % 2;
            for (int j = 0; j < keys.size(); j++) {
                int id = keys.get(j);
                if (id == 0) {
                    for (int r = FIRST; r <= LAST; r++) {
                        var board = PensionPool.baseline(Compare.histories[r], Compare.seed(r, offset));
                        int[] path = PensionPool.reference(board);
                        Compare.validate(board, path);
                        record(j,half,r,path,offset);
                    }
                    continue;
                }
                var spec = id < 0 ? Directions.Spec.of(0,-id-1,0) : Directions.Spec.from(id);
                var player = new Directions.Player(spec);
                boolean paired = Campaign.pair(spec.layout(),seeds);
                for (int r = player.adaptive() ? 65 : FIRST; r <= LAST; r++) {
                    long seed = Compare.seed(r, offset);
                    int[] path;
                    if (id < 0) {
                        path = player.best;
                        var rng = new SplittableRandom(seed ^ 0x434F4E54524F4C4CL);
                        player.fill(Directions.frames[r], null, rng, paired, path, true);
                    } else path = player.predict(Directions.frames[r], seed, paired);
                    Campaign.check(path, paired, id, r);
                    if (r >= FIRST) record(j,half,r,path,offset);
                    player.update(path,Directions.targets[r]);
                }
            }
            n[half]++;
            seeds++;
        }
        void save(String label) throws Exception {
            var hashes = new HashSet<Long>();
            try (var out = Files.newBufferedWriter(Path.of(label + ".txt"), StandardOpenOption.CREATE_NEW)) {
                for (int j = 0; j < keys.size(); j++) {
                    if (!hashes.add(fingerprints[j])) throw new IllegalStateException("Duplicate panel " + keys.get(j));
                    for (int half = 0; half < 2; half++) for (int r = FIRST; r <= LAST; r++) {
                        long[] row = scores[j][half][r];
                        if (row[0]+row[1] != row[3]+row[4] || row[3]>row[5] || row[2]>row[1] || row[4]>n[half])
                            throw new IllegalStateException("Inconsistent scores " + r);
                        out.write(keys.get(j) + " " + half + " " + r + " " + n[half] + " " + Compare.join(row) + "\n");
                    }
                }
            }
            Files.writeString(Path.of(label + "-first.txt"), first, StandardOpenOption.CREATE_NEW);
            Files.writeString(Path.of(label + "-hashes.txt"), Arrays.toString(fingerprints), StandardOpenOption.CREATE_NEW);
            System.out.printf("%s seeds=%d groups=%d draws/arm=%d%n",label,seeds,keys.size(),seeds*189L);
        }
    }
    public static void main(String[] args) throws Exception {
        if (!Files.isRegularFile(Path.of("locked.json"))) throw new IOException("Missing frozen specifications");
        List<Integer> ids = new ArrayList<>(List.of(0,-1,-2,-3));
        for (String s : Files.readAllLines(Path.of("finalists.txt"))) ids.add(Integer.parseInt(s));
        if (ids.size() != 28 || new HashSet<>(ids).size() != 28) throw new IOException("Finalist count");
        Campaign.load(345);
        var originals = new Panel(ids);
        for (int s : new int[]{0,104729,32452843}) originals.play(s);
        originals.save("original");
        var fresh = new Panel(ids);
        System.out.println("evaluation started " + Instant.now());
        long start = System.nanoTime(), next = start;
        long duration = Long.parseLong(args[0]) * 1_000_000_000L;
        do {
            for (int k = 0; k < 16; k++) fresh.play(Math.toIntExact(1370000000L + 2011L * fresh.seeds));
            long now = System.nanoTime();
            if (now >= next) {
                System.out.printf(Locale.ROOT, "fresh %.1fs, %d seeds, %d sets of four per method%n",
                        (now-start)/1e9, fresh.seeds, fresh.seeds * 189L);
                next = now + 55_000_000_000L;
            }
        } while (System.nanoTime()-start < duration);
        fresh.save("fresh");
        Files.writeString(Path.of("duration.txt"), fresh.seeds + " " + (System.nanoTime()-start)/1e9 + "\n",
                StandardOpenOption.CREATE_NEW);
    }
}
