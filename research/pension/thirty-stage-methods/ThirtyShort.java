package com.habittracker.ui.lotto;

import java.util.ArrayList;
import java.util.Arrays;
import java.util.Collections;
import java.util.Comparator;
import java.util.HashSet;
import java.util.List;
import java.util.Random;

final class ThirtyShort {
    private static final int SEATS = 50;
    private static final int WINDOW = 156;
    private static final int[] SHAPE_SIZES = new int[27];
    static {
        for (int n = 0; n < 1000; n++) SHAPE_SIZES[shape(n)]++;
    }

    private static int suffix(String n) {
        return (n.charAt(3) - '0') * 100 + (n.charAt(4) - '0') * 10 + n.charAt(5) - '0';
    }

    private static int suffix(PensionLotteryGeneratedNumber n) {
        return suffix(n.getWinningNumber());
    }

    private static int sum(int n) {
        return n / 100 + n / 10 % 10 + n % 10;
    }

    private static int shape(int n) {
        int h = n / 100, t = n / 10 % 10, u = n % 10;
        return (Integer.compare(h, t) + 1) * 9 + (Integer.compare(h, u) + 1) * 3
                + Integer.compare(t, u) + 1;
    }

    private static int distance(int a, int b) {
        return (a / 100 != b / 100 ? 1 : 0) + (a / 10 % 10 != b / 10 % 10 ? 1 : 0)
                + (a % 10 != b % 10 ? 1 : 0);
    }

    private static List<PensionLotteryGeneratedNumber> outsiders(List<PensionLotteryGeneratedNumber> shuffled,
                                                                 List<PensionLotteryGeneratedNumber> app) {
        var incumbent = new HashSet<String>();
        for (var c : app) incumbent.add(c.getWinningNumber());
        var outside = shuffled.stream().filter(c -> !incumbent.contains(c.getWinningNumber())).toList();
        int size = outside.size();
        int[] ends = outside.stream().mapToInt(ThirtyShort::suffix).toArray();
        int[] minimum = new int[size], total = new int[size];
        Arrays.fill(minimum, 4);
        for (var c : app.subList(0, SEATS / 2)) {
            int n = suffix(c);
            for (int i = 0; i < size; i++) {
                int d = distance(n, ends[i]);
                minimum[i] = Math.min(minimum[i], d);
                total[i] += d;
            }
        }
        boolean[] chosen = new boolean[size];
        var result = new ArrayList<PensionLotteryGeneratedNumber>(SEATS);
        for (int k = 0; k < SEATS / 2; k++) {
            int best = -1;
            for (int i = 0; i < size; i++) {
                if (!chosen[i] && (best < 0 || minimum[i] > minimum[best]
                        || minimum[i] == minimum[best] && total[i] > total[best])) best = i;
            }
            chosen[best] = true;
            result.add(app.get(k));
            result.add(outside.get(best));
            for (int i = 0; i < size; i++) {
                int d = distance(ends[best], ends[i]);
                minimum[i] = Math.min(minimum[i], d);
                total[i] += d;
            }
        }
        return result;
    }

    private static List<PensionLotteryGeneratedNumber> proportional(List<PensionLotteryGeneratedNumber> shuffled,
                                                                    Random rng) {
        int[] counts = new int[28], seats = new int[28];
        for (var c : shuffled) counts[sum(suffix(c))]++;
        List<Integer> buckets = new ArrayList<>();
        int assigned = 0;
        for (int b = 0; b < counts.length; b++) {
            seats[b] = counts[b] * SEATS / shuffled.size();
            assigned += seats[b];
            if (counts[b] > seats[b]) buckets.add(b);
        }
        Collections.shuffle(buckets, rng);
        buckets.sort(Comparator.comparingInt((Integer b) -> counts[b] * SEATS % shuffled.size()).reversed());
        for (int i = 0; i < SEATS - assigned; i++) seats[buckets.get(i)]++;
        var result = new ArrayList<PensionLotteryGeneratedNumber>(SEATS);
        for (var c : shuffled) {
            int b = sum(suffix(c));
            if (seats[b] > 0) {
                result.add(c);
                seats[b]--;
            }
        }
        return result;
    }

    private static double[] scores(int arm, List<String> past, List<PensionLotteryGeneratedNumber> raw) {
        if (past.size() < WINDOW) throw new IllegalArgumentException("과거 156회 자료 필요");
        int[] shapeCounts = new int[27], lastTwo = new int[100], poolTwo = new int[100];
        int[][] pairs = new int[3][100], margins = new int[3][10];
        int[][][] blocks = new int[3][3][10];
        for (int i = 0; i < WINDOW; i++) {
            int n = suffix(past.get(past.size() - WINDOW + i));
            int[] digits = {n / 100, n / 10 % 10, n % 10};
            for (int pos = 0; pos < 3; pos++) {
                margins[pos][digits[pos]]++;
                blocks[i / 52][pos][digits[pos]]++;
            }
            pairs[0][n / 10]++;
            pairs[1][digits[0] * 10 + digits[2]]++;
            pairs[2][n % 100]++;
            shapeCounts[shape(n)]++;
            lastTwo[n % 100]++;
        }
        for (var c : raw) poolTwo[suffix(c) % 100]++;
        double[] result = new double[1000];
        for (int n = 0; n < 1000; n++) {
            int h = n / 100, t = n / 10 % 10, u = n % 10;
            switch (arm) {
                case 11 -> {
                    double hh = margins[0][h] + 1.0, tt = margins[1][t] + 1.0, uu = margins[2][u] + 1.0;
                    // Common normalization factors do not affect ranks.
                    result[n] = Math.log((pairs[0][n / 10] + .1) / (hh * tt))
                              + Math.log((pairs[1][h * 10 + u] + .1) / (hh * uu))
                              + Math.log((pairs[2][n % 100] + .1) / (tt * uu));
                }
                case 12 -> {
                    int s = shape(n);
                    result[n] = (shapeCounts[s] + 1.0) / SHAPE_SIZES[s];
                }
                case 13 -> {
                    double min = Double.POSITIVE_INFINITY;
                    for (var b : blocks)
                        min = Math.min(min, (b[0][h] + 1.0) * (b[1][t] + 1.0) * (b[2][u] + 1.0));
                    result[n] = min;
                }
                case 14 -> result[n] = poolTwo[n % 100] == 0 ? 0.0 : (lastTwo[n % 100] + 1.0) / poolTwo[n % 100];
                default -> throw new IllegalArgumentException("미지원 압축 방식 " + arm);
            }
        }
        return result;
    }

    private static List<PensionLotteryGeneratedNumber> tournament(List<PensionLotteryGeneratedNumber> raw,
                                                                  List<PensionLotteryGeneratedNumber> app, Random rng) {
        var appNumbers = new HashSet<String>();
        for (var c : app) appNumbers.add(c.getWinningNumber());
        var remaining = new ArrayList<>(app);
        for (var c : raw) if (!appNumbers.contains(c.getWinningNumber())) remaining.add(c);
        var result = new ArrayList<PensionLotteryGeneratedNumber>(SEATS);
        for (int i = 0; i < SEATS; i++) {
            int a = rng.nextInt(remaining.size()), b = rng.nextInt(remaining.size() - 1);
            if (b >= a) b++;
            result.add(remaining.remove(Math.min(a, b)));
        }
        return result;
    }

    static List<PensionLotteryGeneratedNumber> shortlist(int arm, List<PensionLotteryGeneratedNumber> raw,
            List<PensionLotteryGeneratedNumber> appShort, List<String> pastChronological, long seed) {
        if (raw.size() != 250 || appShort.size() != SEATS) throw new IllegalArgumentException("원본 또는 앱 압축 개수 오류");
        var rng = new Random(seed ^ 0x312c76bd193a2c59L);
        var shuffled = new ArrayList<>(raw);
        Collections.shuffle(shuffled, rng);
        switch (arm) {
            case 8: return outsiders(shuffled, appShort);
            case 9: {
                int offset = rng.nextInt(1000);
                shuffled.sort(Comparator.comparingInt(c -> Math.floorMod(suffix(c) - offset, 1000)));
                var result = new ArrayList<PensionLotteryGeneratedNumber>(SEATS);
                for (int i = 2; i < shuffled.size(); i += 5) result.add(shuffled.get(i));
                return result;
            }
            case 10: return proportional(shuffled, rng);
            case 11: case 12: case 13: case 14: {
                double[] values = scores(arm, pastChronological, raw);
                shuffled.sort(Comparator.comparingDouble((PensionLotteryGeneratedNumber c) -> values[suffix(c)]).reversed());
                return List.copyOf(shuffled.subList(0, SEATS));
            }
            case 15: return tournament(raw, appShort, rng);
            default: throw new IllegalArgumentException("미지원 압축 방식 " + arm);
        }
    }
}
