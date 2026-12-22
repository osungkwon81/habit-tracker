import java.io.*;
import java.nio.file.*;
import java.security.MessageDigest;
import java.util.*;
import java.util.zip.GZIPOutputStream;

final class Compare {
    static final int[] winners = new int[345];
    static final PensionPool.History[] histories = new PensionPool.History[346];
    static final int[] searchSeeds = {0,104729,32452843,43559,217157,15485863};
    static final int[] auditSeeds = {59699,771013,3204059,18045301,136593661,419348143};
    static final int FIRST = 157, CUT = 282, LAST = 345;
    static long seed(int r, int offset) { return (0x145B2L + r * 1_000_003L + offset) * 32; }
    static void load() throws IOException {
        var lines = Files.readAllLines(Path.of("history.txt"));
        if (lines.size() != 346) throw new IOException("Incomplete draw history");
        for (int i = 1; i <= LAST; i++) {
            String[] row = lines.get(i).split("\t");
            if (Integer.parseInt(row[0]) != i || !row[2].matches("[0-9]{6}")) throw new IOException("Invalid draw " + i);
            if (i >= FIRST) histories[i] = new PensionPool.History(Arrays.copyOf(winners, i - 1));
            winners[i - 1] = Integer.parseInt(row[2]);
        }
    }
    static void hash(MessageDigest digest, int[] values) {
        for (int v : values) for (int shift = 24; shift >= 0; shift -= 8) digest.update((byte)(v >>> shift));
    }
    static void audit() throws Exception {
        for (int[] offsets : List.of(Arrays.copyOf(searchSeeds, 3), auditSeeds)) {
            var rawHash = MessageDigest.getInstance("SHA-256");
            var issueHash = MessageDigest.getInstance("SHA-256");
            for (int r = FIRST; r <= LAST; r++) for (int offset : offsets) {
                var board = PensionPool.baseline(histories[r], seed(r, offset));
                for (int[] row : List.of(board.rawA, board.a, board.rawB, board.b)) hash(rawHash, row);
                int[] path = PensionPool.reference(board);
                validate(board, path);
                hash(issueHash, path);
            }
            System.out.println(HexFormat.of().formatHex(rawHash.digest()) + " " + HexFormat.of().formatHex(issueHash.digest()));
        }
    }
    static void validate(PensionPool.Board board, int[] path) {
        if (path == null || path.length != 4) throw new IllegalStateException("Partial issue");
        int repeats = 0;
        for (int i = 0; i < 4; i++) {
            int n = path[i];
            if (PensionPool.used(path, i, n, 10)) repeats++;
            if (n < 0 || n >= 1000000 || PensionPool.used(path, i, n, 100) || repeats > 1 ||
                    (i > 0 && !PensionPool.compatible(n, path[i - 1])) ||
                    !PensionPool.used(board.at(i), board.at(i).length, n, 1000000))
                throw new IllegalStateException("Invalid issue " + Arrays.toString(path));
        }
    }
    // The first four ids represent the app, a direct unification, a balanced design and the random control.
    static final int VARIANTS = 12 * 12 * 8 * 8 * 3;
    record Recipe(int id, int raw, int compression, int ending, int tail, int pairing, int inside, int schedule) {
        static Recipe of(int id) {
            if (id == -1) return new Recipe(id, -2, 0, 1, 1, -1, 0, 0);
            if (id == -2) return new Recipe(id, 0, 0, 1, 1, -1, 0, 0);
            if (id == -3) return new Recipe(id, 2, 2, 0, 0, 2, 0, 0);
            if (id == -4) return new Recipe(id, -1, 1, 0, 0, 7, 0, 0);
            int v = id - 1;
            return new Recipe(id, v / VARIANTS / 12, v / VARIANTS % 12, v % 12, v / 12 % 12,
                    v / 144 % 8, v / 1152 % 8, v / 9216 % 3);
        }
        PensionPool.Board board(int r, int offset) {
            return id == -1 ? PensionPool.baseline(histories[r], seed(r, offset)) :
                    PensionPool.unified(histories[r], seed(r, offset), raw, compression);
        }
        int[] issue(PensionPool.Board board) {
            if (pairing == -1) return PensionPool.reference(board);
            int[] result = new int[4];
            int[] totals = new int[10], eligibility = new int[100];
            int[] numbers = board.a;
            long base = board.seed;
            var h = board.h;
            var choose = new SplittableRandom(base ^ PensionPool.ISSUE);
            int pairSlot = switch (pairing) {
                case 1 -> 1;
                case 2 -> 2;
                case 3, 4 -> 3;
                case 5 -> choose.nextBoolean() ? 2 : -1;
                case 6 -> choose.nextInt(4) == 0 ? -1 : 3;
                default -> -1;
            };
            int usedEnds = 0, usedTens = 0, usedShapes = 0;
            boolean paired = false;
            for (int slot = 0; slot < 4; slot++) {
                boolean wantRepeat = pairSlot == slot;
                boolean unrestricted = pairing == 7 && !paired;
                int endMethod = schedule == 1 && slot % 2 == 1 ? 0 : ending;
                int tailMethod = schedule == 2 && slot < 2 ? 1 : tail;
                int total = 0;
                for (int pass = 0; pass < 2; pass++) {
                    Arrays.fill(totals, 0);
                    Arrays.fill(eligibility, 0);
                    int seenEndMask = 0;
                    for (int j = 0; j < numbers.length; j++) {
                        int n = numbers[j], d = n % 10;
                        boolean repeated = (usedEnds & (1 << d)) != 0;
                        if (!unrestricted && repeated != wantRepeat) continue;
                        if (PensionPool.used(result, slot, n, 100) || slot > 0 && !PensionPool.compatible(n, result[slot - 1])) continue;
                        int weight = h.suffixWeights[tailMethod][n % 100];
                        weight *= switch (inside) {
                            case 1 -> (usedTens & (1 << (n / 10 % 10))) == 0 ? 5 : 1;
                            case 2 -> h.triples78[n % 1000] == 0 ? 4 : 1;
                            case 3 -> (usedShapes & (1 << PensionPool.SHAPE[n])) == 0 ? 4 : 1;
                            case 4 -> h.front[n / 10000] + 1;
                            case 5 -> 1 + h.unseen(n);
                            case 6 -> 1 + h.positionScore(n, true);
                            case 7 -> slot == 0 || result[slot - 1] / 100000 != n / 100000 ? 5 : 1;
                            default -> 1;
                        };
                        eligibility[j] = weight;
                        totals[d] += weight;
                        seenEndMask |= 1 << d;
                    }
                    for (int d = 0; d < 10; d++) if ((seenEndMask & (1 << d)) != 0)
                        total += digitMass(h, totals, d, endMethod, wantRepeat);
                    if (total > 0 || !wantRepeat) break;
                    wantRepeat = false;
                }
                if (total == 0) return null;
                int ticket = choose.nextInt(total), end = 0;
                for (; end < 10; end++) if (totals[end] > 0 &&
                        (ticket -= digitMass(h, totals, end, endMethod, wantRepeat)) < 0) break;
                int within = choose.nextInt(totals[end]);
                for (int j = 0; j < numbers.length; j++) {
                    if (numbers[j] % 10 == end && (within -= eligibility[j]) < 0) {
                        result[slot] = numbers[j];
                        break;
                    }
                }
                paired |= (usedEnds & (1 << end)) != 0;
                usedEnds |= 1 << end;
                usedTens |= 1 << (result[slot] / 10 % 10);
                usedShapes |= 1 << PensionPool.SHAPE[result[slot]];
            }
            return result;
        }
        int digitMass(PensionPool.History h, int[] totals, int d, int method, boolean repeat) {
            if (id == -4) return totals[d];
            if (pairing == 4 && repeat) return h.last[d] >= 27 ? 5 : 1;
            return h.digitWeights[method][d];
        }
    }

    // Counts 0..5: exactly 7th, 6th or higher, 1st, two winners, any winner, pair present.
    static void tally(int[] result, int winner, long[] counts) {
        int hits = 0;
        for (int n : result) if (n % 10 == winner % 10) {
            hits++;
            if (n % 100 == winner % 100) counts[1]++;
            else counts[0]++;
            if (n == winner) counts[2]++;
        }
        if (hits == 2) counts[3]++;
        if (hits > 0) counts[4]++;
        if (PensionPool.pair(result)) counts[5]++;
    }
    static String join(long[] totals) {
        StringJoiner list = new StringJoiner(" ");
        for (long x : totals) list.add(String.valueOf(x));
        return list.toString();
    }
    static long[] runPeriod(Recipe recipe, int first, int last, int[] seeds) {
        long[] counts = new long[7];
        for (int r = first; r <= last; r++) for (int offset : seeds) {
            var board = recipe.board(r, offset);
            int[] path = recipe.issue(board);
            if (path == null) { counts[6]++; continue; }
            validate(board, path);
            tally(path, winners[r - 1], counts);
        }
        return counts;
    }
    record Key(long a, long b) {}
    static void search(long seconds) throws Exception {
        long start = System.nanoTime(), until = start + seconds * 1_000_000_000L;
        var keys = new HashSet<Key>();
        int attempted = 0, failures = 0, duplicate = 0;
        int[] groups = PensionPool.deck(144, 20261216L);
        int[] recipes = PensionPool.deck(VARIANTS, 345500100L);
        int size = (CUT - FIRST + 1) * searchSeeds.length;
        var boards = new PensionPool.Board[size];
        int[] target = new int[size];
        var file = Files.newOutputStream(Path.of("search.log.gz"), StandardOpenOption.CREATE_NEW);
        long nextReport = start;
        try (var out = new BufferedWriter(new OutputStreamWriter(new GZIPOutputStream(file, 65536, true)))) {
            for (int id = -1; id >= -4; id--) {
                long[] base = runPeriod(Recipe.of(id), FIRST, CUT, searchSeeds);
                out.write(id + " " + join(base) + " reference\n");
                System.out.println("reference " + id + " " + join(base));
            }
            int block = 96;
            outer: for (int pass = 0; pass < VARIANTS; pass += block) {
                for (int group : groups) {
                    int index = 0;
                    for (int r = FIRST; r <= CUT; r++) for (int s : searchSeeds) {
                        boards[index] = PensionPool.unified(histories[r], seed(r, s), group / 12, group % 12);
                        target[index++] = winners[r - 1];
                    }
                    for (int k = pass; k < Math.min(pass + block, VARIANTS); k++) {
                        if (System.nanoTime() >= until) break outer;
                        int id = group * VARIANTS + recipes[k] + 1;
                        var spec = Recipe.of(id);
                        long[] counts = new long[7];
                        long a = 0x24FC3EE63A750215L, b = 0x1494C4A71A32B431L;
                        for (int j = 0; j < size; j++) {
                            int[] path = spec.issue(boards[j]);
                            if (path == null) { counts[6]++; continue; }
                            validate(boards[j], path);
                            for (int n : path) {
                                a = (a ^ n) * 0x100000001B3L;
                                b = Long.rotateLeft(b + n, 23) * 0x9E3779B97F4A7C15L;
                            }
                            tally(path, target[j], counts);
                        }
                        attempted++;
                        if (counts[6] > 0) failures++;
                        else if (!keys.add(new Key(a, b))) { duplicate++; continue; }
                        out.write(id + " " + join(counts) + " " + Long.toHexString(a) + "." + Long.toHexString(b) + "\n");
                    }
                    long now = System.nanoTime();
                    if (now >= nextReport) {
                        out.flush();
                        System.out.printf(Locale.ROOT, "search %.1fs tried=%d unique=%d failures=%d duplicated=%d pass=%d group=%d%n",
                                (now - start)/1e9, attempted, keys.size(), failures, duplicate, pass/block, group);
                        nextReport = now + 55_000_000_000L;
                    }
                }
            }
        }
        String summary = attempted + " " + keys.size() + " " + failures + " " + duplicate + " " + (System.nanoTime()-start)/1e9;
        Files.writeString(Path.of("discovery.txt"), summary + "\n", StandardOpenOption.CREATE_NEW);
        System.out.println("search completed " + summary);
    }
    static void select() throws Exception {
        int[] selectionSeeds = new int[32];
        for (int i = 0; i < selectionSeeds.length; i++) selectionSeeds[i] = 500000000 + 7919 * i;
        var ids = Files.readAllLines(Path.of("candidates.txt"));
        try (var out = Files.newBufferedWriter(Path.of("selection.txt"), StandardOpenOption.CREATE_NEW)) {
            for (String value : ids) {
                int id = Integer.parseInt(value);
                long[] counts = runPeriod(Recipe.of(id), CUT + 1, LAST, selectionSeeds);
                out.write(id + " " + join(counts) + "\n");
            }
        }
    }
    public static void main(String[] args) throws Exception {
        load();
        switch (args[0]) {
            case "audit" -> audit();
            case "search" -> search(Long.parseLong(args[1]));
            case "select" -> select();
            default -> throw new IllegalArgumentException(args[0]);
        }
    }
}
