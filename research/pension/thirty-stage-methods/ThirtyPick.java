package com.habittracker.ui.lotto;

import java.util.ArrayList;
import java.util.Arrays;
import java.util.List;
import java.util.SplittableRandom;
import java.util.TreeMap;

/** Independent research-only issue policies. Inputs have already passed the app's eligibility checks. */
final class ThirtyPick {
    private static final int WINDOW = 156;
    private static final double DECAY = Math.pow(0.5, 1.0 / 16);
    private static final int[] SEASONAL_WEIGHT = {2, 1, 0, 1};
    private static final int[] ROTATION = {12, 14, 17};
    private static List<String> cachedHistory;
    private static double[][] cachedScores;

    private static int suffix(String number) {
        return Integer.parseInt(number.substring(3));
    }

    private static int digit(int n, int p) {
        return p == 0 ? n / 100 : p == 1 ? n / 10 % 10 : n % 10;
    }

    private static int parity(int n) {
        return 4 * (digit(n, 0) % 2) + 2 * (digit(n, 1) % 2) + (n % 2);
    }

    private static double probability(int n, double[][] counts, double total) {
        double p = 1.0;
        for (int pos = 0; pos < 3; pos++) p *= (1 + counts[pos][digit(n, pos)]) / (10 + total);
        return p;
    }

    private static double[][] historyScores(List<String> history) {
        if (history == cachedHistory) return cachedScores;
        int length = Math.min(history.size(), WINDOW);
        if (length == 0) throw new IllegalArgumentException("과거 연금 당첨 이력이 없습니다.");
        double[][] all = new double[3][10], hot = new double[3][10];
        int[][] recent = new int[3][10], seasonal = new int[3][10];
        int[][] ht = new int[10][10], tu = new int[10][10];
        int[] parities = new int[8];
        double[] logScore = new double[3];
        double hotWeight = 0;
        for (int i = 0; i < length; i++) {
            int n = suffix(history.get(history.size() - length + i));
            if (i >= 26) {
                // Score each historical draw strictly before updating either predictor with that draw.
                logScore[0] += Math.log(.001);
                logScore[1] += Math.log(probability(n, all, i));
                logScore[2] += Math.log(probability(n, hot, hotWeight));
            }
            hotWeight = DECAY * hotWeight + 1;
            for (int p = 0; p < 3; p++) {
                int d = digit(n, p);
                all[p][d]++;
                for (int j = 0; j < 10; j++) hot[p][j] *= DECAY;
                hot[p][d]++;
                if (length - i <= 26) recent[p][d]++;
                seasonal[p][d] += SEASONAL_WEIGHT[(length - i) % 4];
            }
            ht[digit(n, 0)][digit(n, 1)]++;
            tu[digit(n, 1)][digit(n, 2)]++;
            parities[parity(n)]++;
        }
        double topScore = Arrays.stream(logScore).max().orElseThrow();
        double[] weight = Arrays.stream(logScore).map(v -> Math.exp(v - topScore)).toArray();
        double weightsTotal = Arrays.stream(weight).sum();
        double[][] scores = new double[6][1000];
        for (int n = 0; n < 1000; n++) {
            int h = n / 100, t = n / 10 % 10, u = n % 10;
            double inverse = 1, trend = 1, season = 1;
            for (int p = 0; p < 3; p++) {
                int d = digit(n, p);
                inverse /= 1 + all[p][d];
                trend *= (1 + recent[p][d]) / (1 + all[p][d] - recent[p][d]);
                season *= 1 + seasonal[p][d];
            }
            scores[0][n] = inverse;
            scores[1][n] = (1.0 + parities[parity(n)]) / 125;
            scores[2][n] = trend;
            scores[3][n] = season;
            scores[4][n] = (1 + all[0][h]) / (10 + length)
                    * (1 + ht[h][t]) / (10 + all[0][h])
                    * (1 + tu[t][u]) / (10 + all[1][t]);
            scores[5][n] = (weight[0] * .001 + weight[1] * probability(n, all, length)
                    + weight[2] * probability(n, hot, hotWeight)) / weightsTotal;
        }
        cachedHistory = history;
        cachedScores = scores;
        return scores;
    }

    private static int step(int n, int p) {
        return Math.floorMod(digit(n, p + 1) - digit(n, p), 10);
    }

    private static int minCircularDistance(int n, List<PensionLotteryGeneratedNumber> issued) {
        int minimum = 500;
        for (var ticket : issued) {
            int distance = Math.abs(n - suffix(ticket.getWinningNumber()));
            minimum = Math.min(minimum, Math.min(distance, 1000 - distance));
        }
        return minimum;
    }

    private static int stepNovelty(int n, List<PensionLotteryGeneratedNumber> issued) {
        int matchJoint = 0, matchSingle = 0;
        for (var ticket : issued) {
            int previous = suffix(ticket.getWinningNumber());
            boolean sameFirst = step(n, 0) == step(previous, 0), sameSecond = step(n, 1) == step(previous, 1);
            if (sameFirst && sameSecond) matchJoint++;
            if (sameFirst) matchSingle++;
            if (sameSecond) matchSingle++;
        }
        return -(2 * issued.size() + 1) * matchJoint - matchSingle;
    }

    static PensionLotteryGeneratedNumber pick(int arm, List<PensionLotteryGeneratedNumber> eligible,
            List<PensionLotteryGeneratedNumber> issued, List<String> pastChronological, long seed) {
        if (eligible.isEmpty()) return null;
        if (arm < 16 || arm > 25) throw new IllegalArgumentException("실험 번호 오류 " + arm);
        if (arm == 25) return WidePolicies.pick(ROTATION[issued.size() % 3], eligible, issued, pastChronological, seed);
        var rng = new SplittableRandom(seed ^ 0x4D3595FAC6AA27ADL);
        if (arm == 16) {
            var groups = new TreeMap<Integer, List<PensionLotteryGeneratedNumber>>();
            for (var ticket : eligible)
                groups.computeIfAbsent(suffix(ticket.getWinningNumber()), k -> new ArrayList<>()).add(ticket);
            var choices = new ArrayList<>(groups.values()).get(rng.nextInt(groups.size()));
            return choices.get(rng.nextInt(choices.size()));
        }
        double[] scores = arm < 19 ? null : historyScores(pastChronological)[arm - 19];
        if (arm == 24) {
            double total = 0;
            for (var ticket : eligible) total += scores[suffix(ticket.getWinningNumber())];
            double value = rng.nextDouble() * total;
            for (var ticket : eligible) {
                value -= scores[suffix(ticket.getWinningNumber())];
                if (value < 0) return ticket;
            }
            return eligible.get(eligible.size() - 1);
        }
        double maximum = Double.NEGATIVE_INFINITY;
        int ties = 0;
        PensionLotteryGeneratedNumber selected = null;
        for (var ticket : eligible) {
            int n = suffix(ticket.getWinningNumber());
            double value = arm == 17 ? minCircularDistance(n, issued) : arm == 18 ? stepNovelty(n, issued) : scores[n];
            if (value > maximum) {
                maximum = value;
                selected = ticket;
                ties = 1;
            } else if (value == maximum && rng.nextInt(++ties) == 0) {
                selected = ticket;
            }
        }
        return selected;
    }
}
