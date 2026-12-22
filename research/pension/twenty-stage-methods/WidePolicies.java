package com.habittracker.ui.lotto;

import java.util.ArrayDeque;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.Comparator;
import java.util.List;
import java.util.SplittableRandom;

/** Experimental stages for one target round. The caller supplies draws strictly before the target, oldest first. */
final class WidePolicies {
    private static final int SEATS = 50;
    private static final int WINDOW = 156;
    private static final int[] SUM_MULTIPLICITY = new int[28];
    static {
        for (int n = 0; n < 1000; n++) SUM_MULTIPLICITY[sum(n)]++;
    }

    private static int suffix(String n) {
        return (n.charAt(3) - '0') * 100 + (n.charAt(4) - '0') * 10 + n.charAt(5) - '0';
    }

    private static int suffix(PensionLotteryGeneratedNumber n) {
        return suffix(n.getWinningNumber());
    }

    private static int digit(int n, int position) {
        return switch (position) {
            case 0 -> n / 100;
            case 1 -> n / 10 % 10;
            default -> n % 10;
        };
    }

    private static int sum(int n) {
        return n / 100 + n / 10 % 10 + n % 10;
    }

    private static int distance(int a, int b) {
        return (a / 100 != b / 100 ? 1 : 0) + (a / 10 % 10 != b / 10 % 10 ? 1 : 0) + (a % 10 != b % 10 ? 1 : 0);
    }

    // SplitMix64's permutation provides a stable randomized ordering, including across overlapping candidate lists.
    private static long tieKey(long seed, PensionLotteryGeneratedNumber n) {
        long value = seed + 0x9E3779B97F4A7C15L * Integer.parseInt(n.getWinningNumber());
        value = (value ^ (value >>> 30)) * 0xBF58476D1CE4E5B9L;
        value = (value ^ (value >>> 27)) * 0x94D049BB133111EBL;
        return value ^ (value >>> 31);
    }

    private static List<PensionLotteryGeneratedNumber> tieOrder(List<PensionLotteryGeneratedNumber> items, long seed) {
        List<PensionLotteryGeneratedNumber> result = new ArrayList<>(items);
        result.sort(Comparator.comparingLong(n -> tieKey(seed, n)));
        return result;
    }

    private static int[] window(List<String> history) {
        int start = Math.max(0, history.size() - WINDOW);
        int[] values = new int[history.size() - start];
        for (int i = 0; i < values.length; i++) values[i] = suffix(history.get(start + i));
        if (values.length == 0) throw new IllegalArgumentException("과거 당첨 이력이 없습니다.");
        return values;
    }

    private static double[][] positionCounts(int[] history, boolean recency) {
        double[][] counts = new double[3][10];
        for (var row : counts) Arrays.fill(row, 1.0);
        for (int i = 0; i < history.length; i++) {
            double weight = recency ? Math.pow(0.5, (history.length - 1 - i) / 16.0) : 1.0;
            for (int p = 0; p < 3; p++) counts[p][digit(history[i], p)] += weight;
        }
        return counts;
    }

    private static double[] products(double[][] counts) {
        double[] scores = new double[1000];
        for (int n = 0; n < 1000; n++) scores[n] = counts[0][n / 100] * counts[1][n / 10 % 10] * counts[2][n % 10];
        return scores;
    }

    private static List<PensionLotteryGeneratedNumber> hamming(List<PensionLotteryGeneratedNumber> sorted) {
        int size = sorted.size();
        int[] suffixes = sorted.stream().mapToInt(WidePolicies::suffix).toArray();
        int[] minimum = new int[size];
        Arrays.fill(minimum, 4);
        int[] total = new int[size];
        boolean[] used = new boolean[size];
        List<PensionLotteryGeneratedNumber> result = new ArrayList<>(SEATS);
        for (int seat = 0; seat < SEATS; seat++) {
            int best = -1;
            for (int i = 0; i < size; i++) {
                if (!used[i] && (best < 0 || minimum[i] > minimum[best]
                        || (minimum[i] == minimum[best] && total[i] > total[best]))) best = i;
            }
            used[best] = true;
            result.add(sorted.get(best));
            for (int i = 0; i < size; i++) {
                int d = distance(suffixes[best], suffixes[i]);
                minimum[i] = Math.min(minimum[i], d);
                total[i] += d;
            }
        }
        return result;
    }

    private static List<PensionLotteryGeneratedNumber> strata(List<PensionLotteryGeneratedNumber> sorted, long seed) {
        List<ArrayDeque<PensionLotteryGeneratedNumber>> buckets = new ArrayList<>(20);
        for (int i = 0; i < 20; i++) buckets.add(new ArrayDeque<>());
        for (var n : sorted) {
            int s = suffix(n);
            buckets.get(2 * (s / 100) + (s / 10 % 2)).add(n);
        }
        var rng = new SplittableRandom(seed ^ 0x69CF8923404ACDA2L);
        for (int i = buckets.size() - 1; i > 0; i--) java.util.Collections.swap(buckets, i, rng.nextInt(i + 1));
        List<PensionLotteryGeneratedNumber> result = new ArrayList<>(SEATS);
        while (result.size() < SEATS) {
            for (var bucket : buckets) {
                if (!bucket.isEmpty()) result.add(bucket.removeFirst());
                if (result.size() == SEATS) break;
            }
        }
        return result;
    }

    private static List<PensionLotteryGeneratedNumber> rare(List<PensionLotteryGeneratedNumber> sorted) {
        int[] count = new int[1000];
        for (var n : sorted) count[suffix(n)]++;
        sorted.sort(Comparator.comparingInt(n -> count[suffix(n)]));
        boolean[] represented = new boolean[1000];
        List<PensionLotteryGeneratedNumber> result = new ArrayList<>(SEATS);
        List<PensionLotteryGeneratedNumber> remaining = new ArrayList<>();
        for (var n : sorted) {
            int s = suffix(n);
            if (represented[s]) remaining.add(n);
            else {
                represented[s] = true;
                result.add(n);
                if (result.size() == SEATS) return result;
            }
        }
        result.addAll(remaining.subList(0, SEATS - result.size()));
        return result;
    }

    static List<PensionLotteryGeneratedNumber> shortlist(int arm, List<PensionLotteryGeneratedNumber> raw,
            List<PensionLotteryGeneratedNumber> appShort, List<String> pastChronological, long seed) {
        int policy = arm == 19 ? 7 : arm == 20 ? 10 : arm;
        if (policy < 6 || policy > 11) return appShort;
        if (raw.size() < SEATS) throw new IllegalArgumentException("원본 후보가 압축 정원에 미달합니다.");
        var sorted = tieOrder(raw, seed);
        switch (policy) {
            case 6: break;
            case 7: return hamming(sorted);
            case 8: return strata(sorted, seed);
            case 9: return rare(sorted);
            case 10: {
                double[] scores = products(positionCounts(window(pastChronological), false));
                sorted.sort(Comparator.comparingDouble((PensionLotteryGeneratedNumber n) -> scores[suffix(n)]).reversed());
                break;
            }
            case 11: {
                var previous = window(pastChronological);
                int[] last = new int[100];
                Arrays.fill(last, -1);
                for (int i = 0; i < previous.length; i++) last[previous[i] % 100] = i;
                sorted.sort(Comparator.comparingInt(n -> last[suffix(n) % 100]));
                break;
            }
            default: throw new AssertionError();
        }
        return List.copyOf(sorted.subList(0, SEATS));
    }

    private static double[] transition(int[] history) {
        double[][] counts = new double[3][10];
        for (var c : counts) Arrays.fill(c, 1.0);
        int last = history[history.length - 1];
        for (int i = 0; i + 1 < history.length; i++) {
            for (int p = 0; p < 3; p++) {
                if (digit(history[i], p) == digit(last, p)) counts[p][digit(history[i+1], p)]++;
            }
        }
        return products(counts);
    }

    private static double[] sumScores(int[] history) {
        int[] counts = new int[28];
        Arrays.fill(counts, 1);
        for (int n : history) counts[sum(n)]++;
        double[] scores = new double[1000];
        for (int n = 0; n < 1000; n++) scores[n] = (double) counts[sum(n)] / SUM_MULTIPLICITY[sum(n)];
        return scores;
    }

    private static double[] analogous(int[] history) {
        int last = history[history.length - 1], nearest = 4;
        for (int i = 0; i + 1 < history.length; i++) nearest = Math.min(nearest, distance(last, history[i]));
        int[][] counts = new int[3][10];
        int[] votes = new int[1000];
        for (int i = 0; i + 1 < history.length; i++) {
            if (distance(last, history[i]) != nearest) continue;
            int next = history[i+1];
            votes[next]++;
            for (int p = 0; p < 3; p++) counts[p][digit(next, p)]++;
        }
        double[] scores = new double[1000];
        for (int n = 0; n < 1000; n++) {
            scores[n] = votes[n] * (3 * history.length + 1);
            for (int p = 0; p < 3; p++) scores[n] += counts[p][digit(n, p)];
        }
        return scores;
    }

    private static double[] projectionScores(List<PensionLotteryGeneratedNumber> issued) {
        int[][] counts = new int[3][100];
        for (var ticket : issued) {
            int n = suffix(ticket);
            counts[0][n/10]++;
            counts[1][n/100*10 + n%10]++;
            counts[2][n%100]++;
        }
        double[] scores = new double[1000];
        for (int n = 0; n < 1000; n++) {
            int ht = counts[0][n/10], hu = counts[1][n/100*10 + n%10], tu = counts[2][n%100];
            int novel = (ht == 0 ? 1 : 0) + (hu == 0 ? 1 : 0) + (tu == 0 ? 1 : 0);
            scores[n] = novel * (3 * issued.size() + 1) - (ht + hu + tu);
        }
        return scores;
    }

    private static double[] thompson(int[] history, long seed) {
        double[][] shapes = positionCounts(history, false);
        var rng = new SplittableRandom(seed ^ 0x3E738ABF29D77161L);
        for (var row : shapes) {
            for (int d = 0; d < row.length; d++) {
                int k = (int) row[d];
                double sample = 0;
                for (int j = 0; j < k; j++) sample -= Math.log1p(-rng.nextDouble());
                row[d] = sample;
            }
        }
        // Normalization within each independent Dirichlet row is constant across all candidate scores.
        return products(shapes);
    }

    static PensionLotteryGeneratedNumber pick(int arm, List<PensionLotteryGeneratedNumber> eligible,
            List<PensionLotteryGeneratedNumber> issued, List<String> pastChronological, long seed) {
        if (eligible.isEmpty()) return null;
        int policy = arm == 19 ? 17 : arm == 20 ? 13 : arm;
        var candidates = tieOrder(eligible, seed);
        if (policy == 12) return candidates.get(0);
        double[] scores = switch (policy) {
            case 13 -> transition(window(pastChronological));
            case 14 -> sumScores(window(pastChronological));
            case 15 -> products(positionCounts(window(pastChronological), true));
            case 16 -> analogous(window(pastChronological));
            case 17 -> projectionScores(issued);
            case 18 -> thompson(window(pastChronological), seed);
            default -> throw new IllegalArgumentException("최종 선택 실험 번호 오류 " + arm);
        };
        var best = candidates.get(0);
        for (var n : candidates) if (scores[suffix(n)] > scores[suffix(best)]) best = n;
        return best;
    }
}
