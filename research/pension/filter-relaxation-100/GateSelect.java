package com.habittracker.ui.lotto;

import java.util.ArrayDeque;
import java.util.ArrayList;
import java.util.Collections;
import java.util.Comparator;
import java.util.HashMap;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Random;

final class GateSelect {
    private static final int SEATS = 50;
    private static final long SHORT_SALT = 0x10AF14B51D7180B3L;
    private static final long PICK_SALT = 0x6229D44E034A208FL;
    private static List<String> cachedHistory;
    private static double[][] cachedPositionWeights;

    private static int stratum(int rule, PensionLotteryGeneratedNumber number) {
        String n = number.getWinningNumber();
        if (rule == 1) return Integer.parseInt(n, 0, 2, 10);
        if (rule == 2) return Integer.parseInt(n) / 20_000;
        int[] digits = new int[10], multiplicities = new int[7];
        for (int i=0; i<6; i++) digits[n.charAt(i)-'0']++;
        for (int count : digits) if (count > 0) multiplicities[count]++;
        int key = 0;
        for (int count=1; count<=6; count++) key = 7 * key + multiplicities[count];
        return key;
    }

    private static double[][] positionWeights(List<String> history) {
        if (history == cachedHistory) return cachedPositionWeights;
        int start = Math.max(0, history.size()-156);
        double[][] weights = new double[6][10];
        for (int i=start; i<history.size(); i++) {
            String n = history.get(i);
            for (int j=0; j<6; j++) weights[j][n.charAt(j)-'0']++;
        }
        for (double[] row : weights) {
            for (int d=0; d<10; d++) row[d] = 10.0 * (1.0+row[d]) / (10+history.size()-start);
        }
        cachedHistory = history;
        cachedPositionWeights = weights;
        return weights;
    }

    private static double weight(PensionLotteryGeneratedNumber ticket, double[][] positions) {
        String n = ticket.getWinningNumber();
        double ratio = 1;
        for (int j=0; j<6; j++) ratio *= positions[j][n.charAt(j)-'0'];
        return .75 + .25 * ratio;
    }

    private record Ranked(double key, PensionLotteryGeneratedNumber ticket) {}

    static List<PensionLotteryGeneratedNumber> shortlist(int rule, List<PensionLotteryGeneratedNumber> raw,
            List<String> history, long seed) {
        if (rule < 0 || rule > 4 || raw.size() < SEATS) throw new IllegalArgumentException("압축 규칙 또는 원본 크기 오류");
        var rng = new Random(seed ^ SHORT_SALT);
        if (rule == 3) {
            var weights = positionWeights(history);
            var ranked = new ArrayList<Ranked>(raw.size());
            for (var ticket : raw) ranked.add(new Ranked(-Math.log1p(-rng.nextDouble())/weight(ticket,weights), ticket));
            ranked.sort(Comparator.comparingDouble(Ranked::key));
            return ranked.subList(0, SEATS).stream().map(Ranked::ticket).toList();
        }
        var candidates = new ArrayList<>(raw);
        Collections.shuffle(candidates, rng);
        if (rule == 0) return List.copyOf(candidates.subList(0, SEATS));
        var groups = new LinkedHashMap<Integer, ArrayDeque<PensionLotteryGeneratedNumber>>();
        for (var ticket : candidates) groups.computeIfAbsent(stratum(rule, ticket), k -> new ArrayDeque<>()).add(ticket);
        var buckets = new ArrayList<>(groups.values());
        Collections.shuffle(buckets, rng);
        var selected = new ArrayList<PensionLotteryGeneratedNumber>(SEATS);
        while (selected.size() < SEATS) {
            for (var bucket : buckets) {
                if (!bucket.isEmpty()) selected.add(bucket.removeFirst());
                if (selected.size() == SEATS) break;
            }
        }
        return List.copyOf(selected);
    }

    static PensionLotteryGeneratedNumber pick(int rule, List<PensionLotteryGeneratedNumber> eligible,
            List<PensionLotteryGeneratedNumber> issued, List<String> history, long seed) {
        if (rule < 0 || rule > 4) throw new IllegalArgumentException("최종 선택 규칙 오류");
        if (eligible.isEmpty()) return null;
        var rng = new Random(seed ^ PICK_SALT);
        if (rule == 0 || (rule == 2 && issued.isEmpty())) return eligible.get(rng.nextInt(eligible.size()));
        if (rule == 3) {
            var positions = positionWeights(history);
            double[] weights = new double[eligible.size()];
            double total = 0;
            for (int i=0; i<eligible.size(); i++) total += weights[i] = weight(eligible.get(i), positions);
            double cursor = rng.nextDouble() * total;
            for (int i=0; i<eligible.size()-1; i++) {
                cursor -= weights[i];
                if (cursor < 0) return eligible.get(i);
            }
            return eligible.get(eligible.size()-1);
        }
        if (rule == 2) {
            int[] used = issued.stream().mapToInt(t -> Integer.parseInt(t.getWinningNumber())).toArray();
            var options = new ArrayList<PensionLotteryGeneratedNumber>();
            int farthest = -1;
            for (var ticket : eligible) {
                int value = Integer.parseInt(ticket.getWinningNumber());
                int distance = 1_000_000;
                for (int n : used) distance = Math.min(distance, Math.abs(n-value));
                if (distance > farthest) {
                    options.clear();
                    farthest = distance;
                }
                if (distance == farthest) options.add(ticket);
            }
            return options.get(rng.nextInt(options.size()));
        }
        var counts = new HashMap<Integer, Integer>();
        for (var ticket : issued) counts.merge(stratum(rule,ticket), 1, Integer::sum);
        var groups = new LinkedHashMap<Integer, ArrayList<PensionLotteryGeneratedNumber>>();
        int minimum = Integer.MAX_VALUE;
        for (var ticket : eligible) {
            int key = stratum(rule,ticket);
            int use = counts.getOrDefault(key,0);
            if (use < minimum) {
                groups.clear();
                minimum = use;
            }
            if (use == minimum) groups.computeIfAbsent(key, k -> new ArrayList<>()).add(ticket);
        }
        var options = new ArrayList<>(groups.values());
        var chosenGroup = options.get(rng.nextInt(options.size()));
        return chosenGroup.get(rng.nextInt(chosenGroup.size()));
    }
}
