package com.habittracker.ui.lotto;

import java.util.ArrayDeque;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.Collections;
import java.util.Comparator;
import java.util.List;
import java.util.Random;

final class ThirtyRaw {
    private static final int SIZE = 250;

    private static int circularDistance(int a, int b) {
        int gap = Math.abs(a-b);
        return Math.min(gap, 1000-gap);
    }

    private static List<Integer> shuffled(int n, Random rng) {
        List<Integer> indices = new ArrayList<>(n);
        for (int i = 0; i < n; i++) indices.add(i);
        Collections.shuffle(indices, rng);
        return indices;
    }

    private static List<ArrayDeque<Integer>> buckets(int n) {
        var groups = new ArrayList<ArrayDeque<Integer>>(n);
        for (int i = 0; i < n; i++) groups.add(new ArrayDeque<>());
        return groups;
    }

    private static void roundRobin(List<ArrayDeque<Integer>> groups, boolean[] keep, Random rng, boolean shuffleEveryPass) {
        List<Integer> order = shuffled(groups.size(), rng);
        int taken = 0;
        while (taken < SIZE) {
            if (shuffleEveryPass) Collections.shuffle(order, rng);
            for (int group : order) {
                Integer index = groups.get(group).poll();
                if (index == null) continue;
                keep[index] = true;
                if (++taken == SIZE) return;
            }
        }
    }

    private static void latin(int[] endings, List<Integer> order, boolean[] keep, Random rng) {
        int phase = rng.nextInt(10);
        List<Integer> targets = new ArrayList<>(SIZE);
        for (int h = 0; h < 10; h++) {
            for (int t = 0; t < 10; t++) {
                int base = h+t+phase;
                targets.add(100*h+10*t+base%10);
                targets.add(100*h+10*t+(base+3)%10);
                if (Math.floorMod(t-h, 10) < 5) {
                    // Each of five diagonals contributes each unit digit exactly once.
                    int offset = h < 5 ? 6 : 7;
                    targets.add(100*h+10*t+(base+offset)%10);
                }
            }
        }
        Collections.shuffle(targets, rng);
        for (int target : targets) {
            int best = -1, bestCost = Integer.MAX_VALUE;
            for (int i : order) {
                if (keep[i]) continue;
                int n = endings[i];
                int mismatches = (n/100 != target/100 ? 1 : 0) + (n/10%10 != target/10%10 ? 1 : 0)
                        + (n%10 != target%10 ? 1 : 0);
                int cost = 501*mismatches + circularDistance(n, target);
                if (cost < bestCost) { bestCost = cost; best = i; }
                if (cost == 0) break;
            }
            keep[best] = true;
        }
    }

    private static void balanceCoordinates(int[] endings, List<Integer> order, boolean[] keep) {
        int[][] counts = new int[3][10];
        for (int k = 0; k < SIZE; k++) {
            int best = -1, bestCost = Integer.MAX_VALUE;
            for (int i : order) {
                if (keep[i]) continue;
                int n = endings[i];
                int cost = counts[0][n/100] + counts[1][n/10%10] + counts[2][n%10];
                if (cost < bestCost) { bestCost = cost; best = i; }
            }
            keep[best] = true;
            int n = endings[best];
            counts[0][n/100]++;
            counts[1][n/10%10]++;
            counts[2][n%10]++;
        }
    }

    private static void squareRootAllocation(int[] endings, List<Integer> order, boolean[] keep, Random rng) {
        var groups = buckets(100);
        for (int i : order) groups.get(endings[i]%100).add(i);
        var groupOrder = shuffled(100, rng);
        int[] extras = new int[100];
        double[] weights = new double[100];
        int taken = 0;
        for (int g : groupOrder) {
            var bucket = groups.get(g);
            weights[g] = Math.sqrt(bucket.size());
            if (!bucket.isEmpty()) {
                keep[bucket.remove()] = true;
                taken++;
            }
        }
        while (taken < SIZE) {
            int chosen = -1;
            double best = -1;
            for (int g : groupOrder) {
                if (groups.get(g).isEmpty()) continue;
                double priority = weights[g]/(1+extras[g]);
                if (priority > best) { chosen = g; best = priority; }
            }
            keep[groups.get(chosen).remove()] = true;
            extras[chosen]++;
            taken++;
        }
    }

    private static void farthest(int[] endings, List<Integer> order, boolean[] keep) {
        int[] nearest = new int[endings.length];
        Arrays.fill(nearest, 501);
        for (int k = 0; k < SIZE; k++) {
            int best = -1;
            for (int i : order) {
                if (!keep[i] && (best < 0 || nearest[i] > nearest[best])) best = i;
            }
            keep[best] = true;
            for (int i : order) {
                if (!keep[i]) nearest[i] = Math.min(nearest[i], circularDistance(endings[i], endings[best]));
            }
        }
    }

    static boolean[] choose(List<PensionLotteryGeneratedNumber> proposals, long seed, int arm) {
        int n = proposals.size();
        if (n < SIZE || n > 500) throw new IllegalArgumentException("원본 제안 수 오류 " + n);
        Random rng = new Random(seed ^ 0x3ba6c18746e52d9fL);
        List<Integer> order = shuffled(n, rng);
        int[] endings = new int[n];
        for (int i = 0; i < n; i++) endings[i] = Integer.parseInt(proposals.get(i).getWinningNumber().substring(3));
        boolean[] keep = new boolean[n];
        switch (arm) {
            case 1, 5 -> {
                int groupCount = arm == 1 ? 13 : 1000;
                var groups = buckets(groupCount);
                for (int i : order) groups.get(endings[i] % groupCount).add(i);
                roundRobin(groups, keep, rng, arm == 5);
            }
            case 2 -> latin(endings, order, keep, rng);
            case 3 -> balanceCoordinates(endings, order, keep);
            case 4 -> squareRootAllocation(endings, order, keep, rng);
            case 6 -> farthest(endings, order, keep);
            case 7 -> {
                int[] gaps = new int[n];
                for (int i = 0; i < n; i++) {
                    int prefix = Integer.parseInt(proposals.get(i).getWinningNumber().substring(0, 3));
                    gaps[i] = Math.abs(prefix-endings[i]);
                }
                order.sort(Comparator.comparingInt(i -> gaps[i]));
                for (int band = 0; band < 10; band++) {
                    var decile = order.subList(band*n/10, (band+1)*n/10);
                    Collections.shuffle(decile, rng);
                    for (int j = 0; j < SIZE/10; j++) keep[decile.get(j)] = true;
                }
            }
            default -> throw new IllegalArgumentException("원본 생성 케이스 오류 " + arm);
        }
        return keep;
    }
}
