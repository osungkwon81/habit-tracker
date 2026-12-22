package com.habittracker.ui.lotto;

import java.util.ArrayList;
import java.util.Arrays;
import java.util.Collections;
import java.util.Comparator;
import java.util.List;
import java.util.Random;

final class HundredFactors {
    private static final int SEATS = 50;
    private static final int WINDOW = 156;
    private static final long TIE_SALT = 0x10B57593DF690E6BL;
    private static List<String> cachedHistory;
    private static History cachedSummary;

    private static int ending(String n) {
        return Integer.parseInt(n, 3, 6, 10);
    }

    private static int ending(PensionLotteryGeneratedNumber ticket) {
        return ending(ticket.getWinningNumber());
    }

    private static int mirrorMismatch(PensionLotteryGeneratedNumber ticket) {
        String n = ticket.getWinningNumber();
        int mismatches = 0;
        for (int p = 0; p < 3; p++) if (n.charAt(p) != n.charAt(5-p)) mismatches++;
        return mismatches;
    }

    private static int packed(String six) {
        int result = 0;
        for (int p = 0; p < 6; p++) result = result << 4 | (six.charAt(p)-'0');
        return result;
    }

    private static final class History {
        final int[] pairWeights = new int[HundredPairs.CATEGORIES];
        final int[] lastDigitWeights = new int[10];
        final int[][] median = new int[6][10];
        final int[][] slope = new int[6][10];
        final int[] historical = new int[WINDOW];
        final java.util.Map<Integer, Integer> densityCache = new java.util.HashMap<>();

        History(List<String> chron) {
            if (chron.size() < WINDOW) throw new IllegalArgumentException("156회 이력이 필요합니다.");
            int[][][] folds = new int[3][6][10];
            int[] pairKeys = new int[HundredPairs.COUNT];
            Arrays.fill(pairWeights, 1);
            Arrays.fill(lastDigitWeights, WINDOW);
            for (int i = 0; i < WINDOW; i++) {
                String number = chron.get(chron.size()-WINDOW+i);
                historical[i] = packed(number);
                HundredPairs.encode(number, pairKeys);
                for (int key : pairKeys) pairWeights[key]++;
                lastDigitWeights[number.charAt(5)-'0'] += 10;
                for (int p = 0; p < 6; p++) {
                    int d = number.charAt(p)-'0';
                    folds[i%3][p][d]++;
                    slope[p][d] += 2*(i/39)-3;
                }
            }
            for (int p = 0; p < 6; p++) {
                for (int d = 0; d < 10; d++) {
                    int a = folds[0][p][d], b = folds[1][p][d], c = folds[2][p][d];
                    median[p][d] = 1+a+b+c-Math.max(a,Math.max(b,c))-Math.min(a,Math.min(b,c));
                }
            }
        }

        long medianProduct(PensionLotteryGeneratedNumber ticket) {
            long product = 1;
            String number = ticket.getWinningNumber();
            for (int p = 0; p < 6; p++) product *= median[p][number.charAt(p)-'0'];
            return product;
        }

        int density(String number) {
            int key = packed(number);
            Integer hit = densityCache.get(key);
            if (hit != null) return hit;
            int value = 0;
            for (int previous : historical) {
                int x = previous ^ key;
                // Collapse each four-bit digit comparison to one difference flag.
                int mismatch = (x | (x >>> 1) | (x >>> 2) | (x >>> 3)) & 0x111111;
                value += 1 << (6-Integer.bitCount(mismatch));
            }
            densityCache.put(key, value);
            return value;
        }

        int momentum(String number) {
            int value = 0;
            for (int p = 0; p < 6; p++) value += slope[p][number.charAt(p)-'0'];
            return value;
        }
    }

    private static History history(List<String> chron) {
        // Each replay round shares one immutable list across its cases and seeds.
        if (chron != cachedHistory) {
            cachedSummary = new History(chron);
            cachedHistory = chron;
        }
        return cachedSummary;
    }

    private static List<PensionLotteryGeneratedNumber> mirrorStrata(List<PensionLotteryGeneratedNumber> candidates,
            Random rng) {
        candidates.sort(Comparator.comparingInt(HundredFactors::mirrorMismatch));
        int middle = candidates.size()/2;
        var lower = candidates.subList(0,middle);
        var upper = candidates.subList(middle,candidates.size());
        Collections.shuffle(lower, rng);
        Collections.shuffle(upper, rng);
        var selected = new ArrayList<PensionLotteryGeneratedNumber>(SEATS);
        for (int i = 0; i < SEATS/2; i++) {
            selected.add(lower.get(i));
            selected.add(upper.get(i));
        }
        return selected;
    }

    private static List<PensionLotteryGeneratedNumber> coveredPairs(List<PensionLotteryGeneratedNumber> candidates,
            History hist) {
        var pairs = new HundredPairs(candidates);
        int n = candidates.size();
        int[] gains = new int[n];
        for (int i = 0; i < n; i++) {
            for (int key : pairs.keys[i]) gains[i] += hist.pairWeights[key];
        }
        boolean[] covered = new boolean[HundredPairs.CATEGORIES], taken = new boolean[n];
        var selected = new ArrayList<PensionLotteryGeneratedNumber>(SEATS);
        for (int seat = 0; seat < SEATS; seat++) {
            int chosen = -1, maximum = -1;
            for (int i = 0; i < n; i++) {
                if (!taken[i] && gains[i] > maximum) { maximum = gains[i]; chosen = i; }
            }
            taken[chosen] = true;
            for (int key : pairs.keys[chosen]) {
                if (covered[key]) continue;
                covered[key] = true;
                for (int i : pairs.members[key]) gains[i] -= hist.pairWeights[key];
            }
            selected.add(candidates.get(chosen));
        }
        return selected;
    }

    private static List<PensionLotteryGeneratedNumber> allocateUnits(List<PensionLotteryGeneratedNumber> candidates,
            History hist, Random rng) {
        var buckets = new ArrayList<ArrayList<PensionLotteryGeneratedNumber>>(10);
        var digitOrder = new ArrayList<Integer>(10);
        for (int d = 0; d < 10; d++) {
            buckets.add(new ArrayList<>());
            digitOrder.add(d);
        }
        Collections.shuffle(digitOrder, rng);
        for (var n : candidates) buckets.get(ending(n)%10).add(n);
        int[] allocated = new int[10], uses = new int[1000];
        var selected = new ArrayList<PensionLotteryGeneratedNumber>(SEATS);
        while (selected.size() < SEATS) {
            int d = -1;
            for (int x : digitOrder) {
                if (buckets.get(x).isEmpty()) continue;
                if (d < 0 || hist.lastDigitWeights[x]*(1+allocated[d]) > hist.lastDigitWeights[d]*(1+allocated[x])) d=x;
            }
            var bucket = buckets.get(d);
            int chosen = -1, least = Integer.MAX_VALUE;
            for (int i = 0; i < bucket.size(); i++) {
                int seen = uses[ending(bucket.get(i))];
                if (seen < least) { chosen = i; least = seen; }
                if (least == 0) break;
            }
            var ticket = bucket.remove(chosen);
            selected.add(ticket);
            allocated[d]++;
            uses[ending(ticket)]++;
        }
        return selected;
    }

    static List<PensionLotteryGeneratedNumber> shortlist(int s, List<PensionLotteryGeneratedNumber> raw,
            List<PensionLotteryGeneratedNumber> appShort, List<String> chron, long seed) {
        if (s == 0) return ThirtyShort.shortlist(8, raw, appShort, chron, seed);
        var candidates = new ArrayList<>(raw);
        var rng = new Random(seed ^ TIE_SALT);
        Collections.shuffle(candidates, rng);
        return switch (s) {
            case 1 -> mirrorStrata(candidates, rng);
            case 2 -> coveredPairs(candidates, history(chron));
            case 3 -> allocateUnits(candidates, history(chron), rng);
            case 4 -> {
                var hist = history(chron);
                candidates.sort(Comparator.comparingLong(hist::medianProduct).reversed());
                yield List.copyOf(candidates.subList(0, SEATS));
            }
            default -> throw new IllegalArgumentException("압축 규칙 오류 " + s);
        };
    }

    static PensionLotteryGeneratedNumber pick(int f, List<PensionLotteryGeneratedNumber> eligible,
            List<PensionLotteryGeneratedNumber> issued, List<String> chron, long seed) {
        if (f == 0) return WidePolicies.pick(17, eligible, issued, chron, seed);
        if (eligible.isEmpty()) return null;
        if (f < 1 || f > 3) throw new IllegalArgumentException("발급 규칙 오류 " + f);
        var rng = new Random(seed ^ TIE_SALT);
        if (f == 3 && rng.nextBoolean()) return eligible.get(rng.nextInt(eligible.size()));
        int[][] use = null;
        History hist = null;
        if (f == 1) {
            use = new int[6][10];
            for (var ticket : issued) {
                String n = ticket.getWinningNumber();
                for (int p = 0; p < 6; p++) use[p][n.charAt(p)-'0']++;
            }
        } else {
            hist = history(chron);
        }
        int maximum = Integer.MIN_VALUE, ties = 0;
        PensionLotteryGeneratedNumber best = null;
        for (var ticket : eligible) {
            String number = ticket.getWinningNumber();
            int value;
            if (f == 1) {
                int novel = 0, repeats = 0;
                for (int p = 0; p < 6; p++) {
                    int used = use[p][number.charAt(p)-'0'];
                    if (used == 0) novel++;
                    repeats += used;
                }
                value = (6*issued.size()+1)*novel-repeats;
            } else {
                value = f == 2 ? hist.density(number) : hist.momentum(number);
            }
            if (value > maximum) {
                maximum=value;
                ties=1;
                best=ticket;
            } else if (value == maximum && rng.nextInt(++ties) == 0) {
                best=ticket;
            }
        }
        return best;
    }
}
