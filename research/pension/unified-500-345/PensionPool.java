import java.math.BigInteger;
import java.util.*;

/** Candidate construction from strictly earlier draws. All values include leading zeroes implicitly. */
final class PensionPool {
    static final long RAW = 0x3D64A790237175EAL;
    static final long SHORT = 0x10AF14B51D7180B3L;
    static final long ISSUE = 0x6229D44E034A208FL;
    static final int RAW_METHODS = 12, SHORT_METHODS = 12;
    static final int[] SHAPE = new int[1_000_000];
    static final int[] seen = new int[1_000_000];
    static int epoch;
    static {
        int[] counts = new int[10];
        for (int n = 0; n < SHAPE.length; n++) {
            Arrays.fill(counts, 0);
            int x = n;
            for (int j = 0; j < 6; j++, x /= 10) counts[x % 10]++;
            int pairs = 0;
            for (int c : counts) {
                if (c >= 3) { pairs = 3; break; }
                if (c == 2) pairs++;
            }
            SHAPE[n] = pairs;
        }
    }

    static final class History {
        final BitSet past = new BitSet(1_000_000);
        final int[] shape = {24, 24, 24, 24};
        final int[] last = new int[10], end26 = new int[10], end78 = new int[10], end156 = new int[10];
        final int[] tail26 = new int[100], tail78 = new int[100], tail156 = new int[100];
        final int[] triples78 = new int[1000], tens = new int[10], gap = new int[100];
        final int[] following = new int[10], afterTen = new int[10], front = new int[100];
        final int[][] positions = new int[6][10], position16 = new int[6][10];
        final int[][] digitWeights = new int[12][10], suffixWeights = new int[12][100];
        final int previous;
        History(int[] prior) {
            previous = prior[prior.length - 1];
            Arrays.fill(last, 40);
            Arrays.fill(gap, 156);
            for (int n : prior) past.set(n);
            for (int age = 0; age < 156; age++) {
                int i = prior.length - 1 - age;
                int n = prior[i], d = n % 10, t = n % 100;
                last[d] = Math.min(last[d], 22 + age / 2);
                gap[t] = Math.min(gap[t], age);
                shape[SHAPE[n]] += age < 13 ? 5 : 4;
                tail156[t]++;
                end156[d]++;
                front[n / 10000]++;
                if (i > 0 && prior[i - 1] % 10 == previous % 10) {
                    following[d]++;
                    afterTen[t / 10]++;
                }
                if (age < 78) {
                    tail78[t]++;
                    end78[d]++;
                    tens[t / 10]++;
                    triples78[n % 1000]++;
                }
                if (age < 26) { tail26[t]++; end26[d]++; }
                for (int j = 0; j < 6; j++, n /= 10) {
                    positions[j][n % 10]++;
                    if (age < 16) position16[j][n % 10]++;
                }
            }
            for (int d = 0; d < 10; d++) {
                int[] w = {10, last[d], 4 + end156[d], 3 + 3 * end26[d], 150 / (3 + end26[d]),
                    Math.max(4, 18 + 3 * (3 * end26[d] - end78[d])), 2 + 3 * following[d],
                    2 + (last[d] - 21) * 3, 80 - last[d], 9 + 3 * position16[0][d],
                    100 / (2 + following[d]), 7 + end78[d] + last[d] / 4};
                for (int m = 0; m < w.length; m++) digitWeights[m][d] = w[m];
            }
            for (int t = 0; t < 100; t++) {
                int[] w = {10, 12 + 10 * tail78[t], 6 + 7 * tail156[t], 8 + 18 * tail26[t],
                    Math.max(8, 24 + 5 * (3 * tail26[t] - tail78[t])), 4 + 60 / (1 + tail78[t]),
                    10 + gap[t] / 3, 3 + 3 * tens[t / 10], 3 + 5 * afterTen[t / 10],
                    3 + position16[1][t / 10] * 5, 8 + 3 * tail156[t] + 8 * tail26[t],
                    4 + 50 / (1 + Math.abs(tail156[t] - 2))};
                for (int m = 0; m < w.length; m++) suffixWeights[m][t] = w[m];
            }
        }
        int[] quota(int length) {
            int sum = Arrays.stream(shape).sum(), acc = 0, assigned = 0;
            int[] quota = new int[4];
            for (int j = 0; j < 4; j++) {
                acc += shape[j];
                int boundary = length * acc / sum;
                quota[j] = boundary - assigned;
                assigned = boundary;
            }
            return quota;
        }
        int positionScore(int n, boolean recent) {
            int total = 0;
            for (int j = 0; j < 6; j++, n /= 10)
                total += recent ? position16[j][n % 10] : positions[j][n % 10];
            return total;
        }
        int unseen(int n) {
            int count = 0;
            for (int j = 0; j < 6; j++, n /= 10) if (position16[j][n % 10] == 0) count++;
            return count;
        }
    }

    static boolean compatible(int a, int b) {
        int count = 0;
        for (int k = 0; k < 6; k++, a /= 10, b /= 10)
            if (a % 10 != b % 10 && ++count == 3) return true;
        return false;
    }
    static void shuffle(int[] a, Random rng) {
        for (int i = a.length; i > 1; i--) {
            int j = rng.nextInt(i), temp = a[i - 1];
            a[i - 1] = a[j];
            a[j] = temp;
        }
    }
    static int[] deck(int size, long seed) {
        int[] a = new int[size];
        for (int i = 0; i < size; i++) a[i] = i;
        shuffle(a, new Random(seed ^ SHORT));
        return a;
    }
    static int[] raw(History h, int method, long seed, int size, int comparison) {
        SplittableRandom rng = new SplittableRandom(seed ^ RAW);
        int phase = rng.nextInt(10000);
        int[] quota = method == 0 ? h.quota(size) : null;
        int[] tails = method == 2 || method == 8 || method == 9 ? deck(100, seed) : null;
        int[] raw = new int[size];
        int filled = 0;
        if (++epoch == 0) { Arrays.fill(seen, 0); epoch++; }
        for (int attempt = 0; filled < size; attempt++) {
            if (attempt == 20000) throw new IllegalStateException("Raw generation exhausted " + method);
            int n = rng.nextInt(1_000_000);
            switch (method) {
                case 2 -> n = (n / 100) * 100 + tails[filled % 100];
                case 3 -> n = n / 10 * 10 + (filled + phase) % 10;
                case 4 -> n = (filled % 100) * 10000 + n % 10000;
                case 5 -> {
                    int preference = h.unseen(n);
                    if (rng.nextInt(10) >= (preference == 0 ? 9 : preference == 1 ? 6 : 3)) continue;
                }
                case 6 -> {
                    if (rng.nextInt(10) >= Math.min(9, 2 + 3 * h.unseen(n))) continue;
                }
                case 7 -> {
                    if (rng.nextInt(12) >= Math.min(12, 3 + 2 * h.tail156[n % 100])) continue;
                }
                case 8 -> n = ((phase + 3571 * attempt) % 10000) * 100 + tails[filled % 100];
                case 9 -> n = (n / 1000 * 10 + (filled / 100 * 2 + phase + filled % 100) % 10) * 100 + tails[filled % 100];
                case 10 -> {
                    if (rng.nextInt(10) >= Math.max(2, 9 - 2 * h.tail78[n % 100])) continue;
                }
                case 11 -> {
                    if (rng.nextInt(16) >= Math.min(16, 4 + 2 * h.following[n % 10] + h.afterTen[n / 10 % 10])) continue;
                }
            }
            if (seen[n] == epoch || method >= 0 && h.past.get(n)) continue;
            if (comparison >= 0 && (n % 10 == comparison % 10 || !compatible(n, comparison))) continue;
            if (quota != null) {
                if (quota[SHAPE[n]] == 0) continue;
                quota[SHAPE[n]]--;
            }
            seen[n] = epoch;
            raw[filled++] = n;
        }
        return raw;
    }

    static int[] compress(History h, int[] pool, int method, long seed) {
        int[] order = pool.clone();
        shuffle(order, new Random(seed ^ SHORT));
        int wanted = pool.length / 5;
        if (method == 1) return Arrays.copyOf(order, wanted);
        boolean[] covered = new boolean[1000];
        int[] perDigit = new int[10], digitRank = new int[10];
        int[] deferred = new int[10];
        Arrays.fill(digitRank, -1);
        int next = 0;
        long[] keys = new long[order.length];
        for (int i = 0; i < order.length; i++) {
            int n = order[i], d = n % 10, t = n % 100;
            if (digitRank[d] < 0) digitRank[d] = next++;
            int priority;
            if (method == 0 || method == 2 || method == 3 || method == 9) {
                int group = switch (method) {
                    case 2 -> t;
                    case 3 -> n % 1000;
                    case 9 -> n / 10000;
                    default -> d * 100 + n / 10000;
                };
                boolean first = !covered[group];
                covered[group] = true;
                int position = first ? perDigit[d]++ : deferred[d]++;
                priority = (first ? 0 : 10000) + position * 10 + digitRank[d];
                if (method == 0 && !first) priority = 10000 + deferred[d] * 10 + digitRank[d];
            } else {
                priority = switch (method) {
                    case 4 -> -h.tail156[t];
                    case 5 -> h.tail78[t];
                    case 6 -> h.tail78[t] - 3 * h.tail26[t];
                    case 7 -> Math.abs(h.unseen(n) - 1) * 10 + h.front[n / 10000];
                    case 8 -> -h.positionScore(n, false) - 2 * h.positionScore(n, true);
                    case 10 -> h.triples78[n % 1000] * 10 + h.front[n / 10000];
                    case 11 -> -h.following[d] - h.afterTen[t / 10];
                    default -> throw new IllegalArgumentException();
                };
                boolean first = !covered[t];
                covered[t] = true;
                priority = priority * 3 + (first ? 0 : 1);
            }
            keys[i] = ((long)priority << 32) | i;
        }
        if (method == 0) {
            Arrays.fill(deferred, 0);
            for (int i = 0; i < order.length; i++) if ((keys[i] >> 32) >= 10000) {
                int d = order[i] % 10;
                int position = perDigit[d] + deferred[d]++;
                keys[i] = ((long)(position * 10 + digitRank[d]) << 32) | i;
            }
        }
        Arrays.sort(keys);
        int[] shortList = new int[wanted];
        for (int i = 0; i < wanted; i++) shortList[i] = order[(int)keys[i]];
        return shortList;
    }

    static final class Board {
        final History h;
        final long seed;
        final int[] a, b;
        final int[] rawA, rawB;
        Board(History h, long seed, int[] rawA, int[] a, int[] rawB, int[] b) {
            this.h = h;
            this.seed = seed;
            this.rawA = rawA;
            this.rawB = rawB;
            this.a = a;
            this.b = b;
        }
        int[] at(int slot) { return slot % 2 == 0 ? a : b; }
    }

    static Board baseline(History h, long seed) {
        int[] rawA = raw(h, 0, seed + 1, 250, -1);
        int[] a = compress(h, rawA, 0, seed + 1);
        Board first = new Board(h, seed, rawA, a, null, null);
        int fixed = referencePick(first, new int[4], 0);
        int[] rawB = raw(h, 0, seed + 2, 250, fixed);
        return new Board(h, seed, rawA, a, rawB, compress(h, rawB, 0, seed + 2));
    }
    static Board unified(History h, long seed, int rawMethod, int shortMethod) {
        int[] pool = raw(h, rawMethod, seed + 1, 500, -1);
        int[] shortlist = compress(h, pool, shortMethod, seed + 1);
        return new Board(h, seed, pool, shortlist, null, shortlist);
    }
    static boolean used(int[] path, int length, int n, int modulus) {
        for (int i = 0; i < length; i++) if (path[i] % modulus == n % modulus) return true;
        return false;
    }
    static boolean pair(int[] path) {
        for (int i = 1; i < 4; i++) if (used(path, i, path[i], 10)) return true;
        return false;
    }
    static int referencePick(Board board, int[] path, int slot) {
        History h = board.h;
        Random random = new Random((board.seed + 17 + slot) ^ ISSUE);
        int[] masses = new int[10], endings = new int[10];
        int[] row = board.at(slot);
        int total = 0;
        for (int n : row) {
            int d = n % 10;
            if (used(path, slot, n, 100) || slot > 0 && !compatible(n, path[slot - 1])) continue;
            boolean seenEnd = used(path, slot, n, 10);
            if (seenEnd && (slot != 3 || h.last[d] < 27)) continue;
            if (endings[d] == 0) {
                endings[d] = seenEnd ? (h.last[d] * 220 + 50) / 100 : h.last[d];
                total += endings[d];
            }
            masses[d] += h.suffixWeights[slot == 3 ? 4 : 1][n % 100];
        }
        if (total == 0) return -1;
        int v = random.nextInt(total), end = 0;
        while ((v -= endings[end]) >= 0) end++;
        int ticket = random.nextInt(masses[end]);
        for (int n : row) if (n % 10 == end && !used(path, slot, n, 100) &&
                (slot == 0 || compatible(n, path[slot - 1]))) {
            ticket -= h.suffixWeights[slot == 3 ? 4 : 1][n % 100];
            if (ticket < 0) return n;
        }
        throw new IllegalStateException();
    }
    static int score(History h, int n, boolean previous) {
        return previous ? 30 / (1 + h.triples78[n % 1000]) + 2 * h.tail78[n % 100] :
                h.end156[n % 10] + 3 * h.tail156[n % 100];
    }
    static int index(BigInteger entropy, int shift, int size) {
        return entropy.shiftRight(shift).mod(BigInteger.valueOf(size)).intValue();
    }
    static void swap(Board board, int[] path, boolean previous) {
        long seed = board.seed;
        BigInteger entropy = BigInteger.valueOf(seed ^ (previous ? 0x7A638347L : 0x59A671FD9L))
                .multiply(BigInteger.valueOf(previous ? 0xE120FC1L : 0xE21A7C71L));
        if (previous && index(entropy, 17, 100) >= 10) return;
        int width = previous ? 5 : 2;
        int[] ranks = new int[width], numbers = new int[width], slots = new int[width];
        int size = 0;
        for (int slot = previous ? 2 : 1; slot <= (previous ? 3 : 1); slot++) {
            int original = path[slot];
            long sum = (long)path[0] + path[1] + path[2] + path[3] - original;
            for (int n : board.at(slot)) {
                if (n % 10 == original % 10 || !used(path, 4, n, 10) || used(path, 4, n, 100)) continue;
                if (!compatible(n, path[slot - 1]) || slot < 3 && !compatible(n, path[slot + 1])) continue;
                int gain = score(board.h, n, previous) - score(board.h, original, previous);
                if (gain < (previous ? 10 : -15)) continue;
                int tie = (int)((previous ? (seed + n) / 67 : (seed + sum + n) / 57) % 65521);
                int rank = -gain * 65521 + tie;
                int p = 0;
                while (p < size && ranks[p] <= rank) p++;
                if (p == width) continue;
                if (size < width) size++;
                for (int k = size - 1; k > p; k--) {
                    ranks[k] = ranks[k - 1]; numbers[k] = numbers[k - 1]; slots[k] = slots[k - 1];
                }
                ranks[p] = rank; numbers[p] = n; slots[p] = slot;
            }
        }
        if (size > 0) {
            int i = index(entropy, previous ? 33 : 34, size);
            path[slots[i]] = numbers[i];
        }
    }
    static int[] reference(Board board) {
        int[] path = new int[4];
        for (int slot = 0; slot < 4; slot++) {
            path[slot] = referencePick(board, path, slot);
            if (path[slot] < 0) return null;
        }
        if (!pair(path)) swap(board, path, true);
        if (!pair(path)) swap(board, path, false);
        return path;
    }
}
