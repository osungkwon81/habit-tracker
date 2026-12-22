import java.util.*;
import java.util.zip.GZIPOutputStream;
import java.io.*;
import java.nio.file.*;
import java.security.MessageDigest;
import java.time.Instant;

final class Campaign {
    static final Path source = Path.of("../unified-500-345/history.txt");
    static final int FIRST = 157, LAST = 345;
    static final String HISTORY = "f90e90deada800422683b48f0ed8438b9e4edb76736454834a6cfaff66717c73";
    static void load(int end) throws Exception {
        String hash = HexFormat.of().formatHex(MessageDigest.getInstance("SHA-256").digest(Files.readAllBytes(source)));
        if (!hash.equals(HISTORY)) throw new IOException("Draw history mismatch");
        var lines = Files.readAllLines(source);
        int[] past = new int[end];
        for (int r = 1; r <= end; r++) {
            if (r >= 65) Directions.frames[r] = new Directions.Frame(Arrays.copyOf(past, r-1));
            if (r >= FIRST) Compare.histories[r] = new PensionPool.History(Arrays.copyOf(past, r-1));
            String[] row = lines.get(r).split("\t");
            if (Integer.parseInt(row[0]) != r || !row[2].matches("[0-9]{6}")) throw new IOException("Draw error");
            Directions.targets[r] = past[r-1] = Integer.parseInt(row[2]);
        }
    }
    static boolean pair(int layout, int seedIndex) {
        return layout == 0 || layout == 1 && seedIndex % 2 == 0;
    }
    static void check(int[] path, boolean paired, int id, int r) {
        int repeats = 0;
        for (int j = 0; j < 4; j++) {
            int n = path[j];
            if (n < 0 || n >= 1000000 || PensionPool.used(path, j, n, 100) ||
                    j > 0 && !PensionPool.compatible(n, path[j - 1]) ||
                    id > 0 && Directions.frames[r].previous.get(n))
                throw new IllegalStateException("Invalid generation " + id + " " + r);
            if (PensionPool.used(path, j, n, 10)) repeats++;
        }
        if (repeats != (paired ? 1 : 0)) throw new IllegalStateException("Invalid repeat " + id + " " + r);
    }
    record Signature(long a, long b) {}
    record Score(Signature key, long[][] segments) {
        String line(int id) {
            StringBuilder row = new StringBuilder(Integer.toString(id));
            for (long[] block : segments) row.append(' ').append(Compare.join(block));
            return row.append(' ').append(Long.toHexString(key.a)).append('.').append(Long.toHexString(key.b)).append('\n').toString();
        }
    }
    static Score score(Directions.Spec config, int start, int count) {
        long a = 0x2409809A7109F282L, b = 0x502511978A6E201BL;
        long[][] segments = new long[3][6];
        int id = config.id();
        for (int i = 0; i < count; i++) {
            int offset = start == 97 ? 720000000 + 12203 * i : 780000000 + 8191 * i;
            var player = new Directions.Player(config);
            boolean paired = pair(config.layout(), i);
            for (int r = player.adaptive() ? 65 : start; r < start + 30; r++) {
                int[] path = player.predict(Directions.frames[r], Compare.seed(r, offset), paired);
                check(path, paired, id, r);
                int target = Directions.targets[r];
                if (r >= start) {
                    Compare.tally(path, target, segments[(r - start) / 10]);
                    for (int x : path) {
                        a = (a ^ x) * 0x100000001B3L;
                        b = Long.rotateLeft(b + x, 21) * 0x9E3779B97F4A7C15L;
                    }
                }
                player.update(path, target);
            }
        }
        return new Score(new Signature(a,b), segments);
    }
    static void search(int seconds) throws Exception {
        long started = System.nanoTime(), next = started;
        int[] order = PensionPool.deck(Directions.COUNT, 2026121640L);
        var signatures = new ArrayList<HashSet<Signature>>();
        for (int j = 0; j < 24; j++) signatures.add(new HashSet<>());
        int tried = 0, unique = 0;
        var stream = Files.newOutputStream(Path.of("design.log.gz"), StandardOpenOption.CREATE_NEW);
        try (var out = new BufferedWriter(new OutputStreamWriter(new GZIPOutputStream(stream,65536,true)))) {
            for (int variant : order) {
                for (int f = 1; f <= 8; f++) for (int policy = 0; policy < 3; policy++) {
                    var config = Directions.Spec.of(f, policy, variant);
                    var result = score(config, 97, 8);
                    tried++;
                    if (!signatures.get((f - 1) * 3 + policy).add(result.key)) continue;
                    out.write(result.line(config.id()));
                    unique++;
                }
                long now = System.nanoTime();
                if (now >= next) {
                    out.flush();
                    System.out.printf(Locale.ROOT, "design %.1fs, tried=%d unique=%d duplicated=%d%n",
                        (now-started)/1e9, tried, unique, tried-unique);
                    next = now + 55_000_000_000L;
                }
                if (now - started >= seconds * 1_000_000_000L) break;
            }
        }
        String stats = tried + " " + unique + " " + (System.nanoTime() - started)/1e9;
        Files.writeString(Path.of("design.txt"), stats + "\n", StandardOpenOption.CREATE_NEW);
        System.out.println("design completed " + stats);
    }
    static void select() throws Exception {
        var rows = Files.readAllLines(Path.of("screened.txt"));
        try (var out = Files.newBufferedWriter(Path.of("selection.txt"), StandardOpenOption.CREATE_NEW)) {
            for (String entry : rows) {
                int key = Integer.parseInt(entry);
                out.write(score(Directions.Spec.from(key), 127, 128).line(key));
            }
        }
        System.out.println("selection completed " + rows.size());
    }
    public static void main(String[] args) throws Exception {
        boolean design = args[0].equals("design");
        load(design ? 126 : 156);
        System.out.println("start " + args[0] + " " + Instant.now());
        if (design) search(Integer.parseInt(args[1]));
        else if (args[0].equals("select")) select();
        else throw new IllegalArgumentException();
    }
}
