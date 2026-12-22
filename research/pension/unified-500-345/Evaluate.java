import java.io.*;
import java.nio.file.*;
import java.util.*;

/** Evaluate a signed-off list of recipes without reporting performance until the seed budget ends. */
final class Evaluate {
    static final int WIDTH = 21;
    static final int FIRST = Compare.FIRST, LAST = Compare.LAST;
    static long start;
    static final class Panel {
        final List<Compare.Recipe> recipes;
        final long[][][] data;
        final StringBuilder traces = new StringBuilder();
        final List<Long> checksums = new ArrayList<>();
        int completed;
        Panel(List<Compare.Recipe> recipes) {
            this.recipes = recipes;
            data = new long[recipes.size()][LAST + 1][WIDTH];
            for (var recipe : recipes) checksums.add(0L);
        }
        void evaluate(int offset) {
            for (int r = FIRST; r <= LAST; r++) for (int j = 0; j < recipes.size(); j++) {
                var recipe = recipes.get(j);
                var board = recipe.board(r, offset);
                var path = recipe.issue(board);
                long[] counts = data[j][r];
                int winner = Compare.winners[r - 1];
                counts[6]++;
                int rawPosition = stage(board.rawA, board.rawB, winner, counts, 8);
                int shortPosition = stage(board.a, board.rawB == null ? null : board.b, winner, counts, 13);
                if (path == null) { counts[7]++; continue; }
                Compare.validate(board, path);
                Compare.tally(path, winner, counts);
                long digest = checksums.get(j);
                int index = -1;
                for (int k = 0; k < 4; k++) {
                    digest = (digest ^ path[k]) * 0x100000001B3L;
                    if (path[k] == winner) index = k;
                }
                checksums.set(j, digest);
                if (index >= 0) {
                    if (rawPosition <= 0 || shortPosition <= 0) throw new IllegalStateException("Missing first prize");
                    boolean second = board.rawB != null && index % 2 == 1;
                    int raw = find(second ? board.rawB : board.rawA, winner);
                    int reduced = find(board.at(index), winner);
                    if (raw == 0 || reduced == 0) throw new IllegalStateException("Stage mismatch");
                    traces.append(recipe.id()).append(' ').append(r).append(' ').append(offset).append(' ')
                        .append(second ? "B" : board.rawB == null ? "U" : "A").append(' ')
                        .append(raw).append(' ').append(reduced).append(' ').append(index + 1).append('\n');
                }
                int suffixHits = 0, singles = 0;
                for (int n : path) {
                    if (n % 1000 == winner % 1000) counts[18]++;
                    if (n % 100 == winner % 100) suffixHits++;
                    if (n % 10 == winner % 10 && n % 100 != winner % 100) singles++;
                }
                if (singles > 0) counts[19]++;
                if (suffixHits > 0) counts[20]++;
            }
            completed++;
        }
        static int find(int[] values, int number) {
            for (int k = 0; k < values.length; k++) if (values[k] == number) return k + 1;
            return 0;
        }
        // Each stage stores the number of 7th, 6th+, exact, distinct two-digit endings and exact-present batches.
        static int stage(int[] first, int[] second, int winner, long[] counts, int off) {
            long low = 0, high = 0;
            int found = 0;
            for (int group = 0; group < (second == null ? 1 : 2); group++) {
                int[] values = group == 0 ? first : second;
                for (int k = 0; k < values.length; k++) {
                    int n = values[k], tail = n % 100;
                    if (tail < 64) low |= 1L << tail;
                    else high |= 1L << (tail - 64);
                    if (n % 10 != winner % 10) continue;
                    if (tail == winner % 100) counts[off + 1]++;
                    else counts[off]++;
                    if (n == winner) {
                        counts[off + 2]++;
                        found = k + 1;
                    }
                }
            }
            counts[off + 3] += Long.bitCount(low) + Long.bitCount(high);
            if (found > 0) counts[off + 4]++;
            return found;
        }
        void write(String panel) throws IOException {
            try (var out = Files.newBufferedWriter(Path.of(panel + ".txt"), StandardOpenOption.CREATE_NEW)) {
                for (int j = 0; j < recipes.size(); j++) {
                    for (int r = FIRST; r <= LAST; r++) {
                        long[] row = data[j][r];
                        if (row[6] != completed || row[0] + row[1] != row[3] + row[4] ||
                            row[2] > row[1] || row[2] > row[17] || row[17] > row[12] || row[1] != row[20] ||
                            row[0] > row[13] || row[13] > row[8] || row[1] > row[14] || row[14] > row[9])
                            throw new IllegalStateException("Counts inconsistent " + r);
                        out.write(recipes.get(j).id() + " " + r + " " + Compare.join(row) + "\n");
                    }
                }
            }
            Files.writeString(Path.of(panel + "-first.txt"), traces, StandardOpenOption.CREATE_NEW);
            System.out.println(panel + " seeds=" + completed + " per recipe=" + completed * 189 + " checksums=" + checksums);
        }
    }
    static int offset(int i) { return Math.toIntExact(1000000000L + 10007L * i); }
    public static void main(String[] args) throws Exception {
        Compare.load();
        var recipes = Files.readAllLines(Path.of("finalists.txt")).stream().map(Integer::parseInt)
                .map(Compare.Recipe::of).toList();
        if (recipes.size() < 4 || new HashSet<>(recipes).size() != recipes.size()) throw new IllegalArgumentException();
        Panel previous = new Panel(recipes);
        for (int i = 0; i < 3; i++) previous.evaluate(Compare.searchSeeds[i]);
        previous.write("original");
        Panel priorSix = new Panel(recipes);
        for (int offset : Compare.auditSeeds) priorSix.evaluate(offset);
        priorSix.write("prior-six");
        start = System.nanoTime();
        long budget = Long.parseLong(args[0]) * 1_000_000_000L;
        long nextMessage = start;
        Panel fresh = new Panel(recipes);
        do {
            for (int j = 0; j < 16; j++) fresh.evaluate(offset(fresh.completed));
            long now = System.nanoTime();
            if (now >= nextMessage) {
                System.out.printf(Locale.ROOT, "independent seeds=%d rounds=%d methods=%d elapsed=%.1fs%n",
                        fresh.completed, fresh.completed * 189L, recipes.size(), (now - start) / 1e9);
                nextMessage = now + 55_000_000_000L;
            }
        } while (System.nanoTime() - start < budget && fresh.completed < 100000);
        fresh.write("fresh");
        double seconds = (System.nanoTime() - start) / 1e9;
        Files.writeString(Path.of("duration.txt"), fresh.completed + " " + seconds + "\n", StandardOpenOption.CREATE_NEW);
    }
}
