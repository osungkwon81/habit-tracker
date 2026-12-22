package com.habittracker.ui.lotto;

import com.habittracker.data.local.entity.PensionLotteryDrawEntity;
import kotlin.Unit;
import kotlin.jvm.functions.Function2;
import kotlin.random.Random;
import kotlin.random.RandomKt;

import java.util.ArrayList;
import java.util.HashMap;
import java.util.HashSet;
import java.util.List;
import java.util.Map;
import java.util.Set;
import java.util.function.ToDoubleFunction;

final class DiverseMethods {
    static void adjust(String name, SuffixReplay.Arm arm, SuffixReplay.Pool pool,
                       PensionLotteryGenerationType type, List<PensionLotteryDrawEntity> descendingPriorDraws) {
        var history = descendingPriorDraws.subList(0, Math.min(156, descendingPriorDraws.size()));
        var prior = arm.tickets.subList(0, arm.tickets.size() - 1);
        ToDoubleFunction<String> score = switch (name) {
            case "transition" -> transitionScore(history);
            case "pair_lift" -> pairLiftScore(history);
            case "batch_spread" -> number -> spreadScore(number, prior);
            default -> throw new IllegalArgumentException("알 수 없는 선택 방식 " + name);
        };
        rerank(arm, pool, type, score);
    }

    private static ToDoubleFunction<String> transitionScore(List<PensionLotteryDrawEntity> history) {
        String current = history.get(0).getWinningNumber();
        int[][] nextCounts = new int[2][10];
        int[] totals = new int[2];
        for (int i = 1; i < history.size(); i++) {
            String before = history.get(i).getWinningNumber();
            String after = history.get(i - 1).getWinningNumber();
            for (int column = 0; column < 2; column++) {
                int position = column + 3;
                if (before.charAt(position) == current.charAt(position)) {
                    totals[column]++;
                    nextCounts[column][digit(after, position)]++;
                }
            }
        }
        // Both denominators are fixed within this round. Use the common numerator for exact ties.
        return n -> (nextCounts[0][digit(n, 3)] + 1) * (totals[1] + 10)
                + (nextCounts[1][digit(n, 4)] + 1) * (totals[0] + 10);
    }

    private static ToDoubleFunction<String> pairLiftScore(List<PensionLotteryDrawEntity> history) {
        int[] hundreds = new int[10], tens = new int[10];
        int[][] joint = new int[10][10];
        for (var draw : history) {
            String n = draw.getWinningNumber();
            int h = digit(n, 3), t = digit(n, 4);
            hundreds[h]++;
            tens[t]++;
            joint[h][t]++;
        }
        return n -> {
            int h = digit(n, 3), t = digit(n, 4);
            return (double) ((joint[h][t] + 1) * (history.size() + 100))
                    / ((hundreds[h] + 10) * (tens[t] + 10));
        };
    }

    private static int digit(String n, int position) { return n.charAt(position) - '0'; }

    private static int spreadScore(String n, List<PensionLotteryGeneratedNumber> prior) {
        if (prior.isEmpty()) return 0;
        int minimum = 2, sum = 0;
        for (var ticket : prior) {
            String p = ticket.getWinningNumber();
            int distance = (n.charAt(3) == p.charAt(3) ? 0 : 1) + (n.charAt(4) == p.charAt(4) ? 0 : 1);
            minimum = Math.min(minimum, distance);
            sum += distance;
        }
        return minimum * (2 * prior.size() + 1) + sum;
    }

    static void rerank(SuffixReplay.Arm arm, SuffixReplay.Pool pool, PensionLotteryGenerationType type,
                       ToDoubleFunction<String> score) {
        int slot = arm.tickets.size() - 1;
        var issued = arm.tickets.get(slot);
        String original = issued.getWinningNumber();
        var prior = arm.tickets.subList(0, slot);
        Set<String> excluded = new HashSet<>(SuffixReplay.numbers(prior));
        Set<String> recentSuffixes = new HashSet<>();
        for (var t : prior.subList(Math.max(0, slot - 3), slot)) {
            recentSuffixes.add(SuffixReplay.suffix(t.getWinningNumber()));
        }
        String opposite = SuffixReplay.opposite(prior, type);
        var best = issued;
        double bestScore = score.applyAsDouble(original);
        for (var t : pool.shortlist) {
            String n = t.getWinningNumber();
            if (n.charAt(5) != original.charAt(5) || excluded.contains(n)
                    || recentSuffixes.contains(SuffixReplay.suffix(n)) || !compatible(n, opposite)) continue;
            double value = score.applyAsDouble(n);
            if (value > bestScore) {
                best = t;
                bestScore = value;
            }
        }
        if (best == issued) return;
        arm.tickets.set(slot, best.copy(best.getType(), best.getGroupNo(), best.getWinningNumber(), best.getDigitScores(),
                best.getTotalScore(), best.getScoreBand(), best.getDuplicateLabel(), best.getColdPositions(),
                best.getColdPriorityScores(), best.getGenerationSeed(), issued.getGeneratedAt(), best.getGenerationSnapshot(),
                best.getReplacesSavedNumberId()));
    }

    private static boolean compatible(String n, String opposite) {
        if (opposite == null) return true;
        if (n.charAt(5) == opposite.charAt(5)) return false;
        int distance = 0;
        for (int i = 0; i < 6; i++) if (n.charAt(i) != opposite.charAt(i)) distance++;
        return distance >= 3;
    }

    static SuffixReplay.Pool shuffledPool(PensionLotteryGeneratorAnalysis analysis, PensionLotteryGenerationType type,
                                         List<PensionLotteryGeneratedNumber> prior, long poolSeed) throws Exception {
        var result = new SuffixReplay.Pool();
        Map<String, String> replacements = new HashMap<>();
        Random random = RandomKt.Random(poolSeed ^ 0x6A09E667L);
        Function2<List<PensionLotteryGeneratedNumber>, List<PensionLotteryGeneratedNumber>, Unit> capture = (raw, ranked) -> {
            if (raw.size() != 250 || ranked.size() != 50) throw new IllegalStateException("후보 수 불일치");
            Map<String, List<PensionLotteryGeneratedNumber>> groups = new HashMap<>();
            for (var ticket : raw) {
                groups.computeIfAbsent(SuffixReplay.suffix(ticket.getWinningNumber()), ignored -> new ArrayList<>()).add(ticket);
            }
            var shuffled = new ArrayList<PensionLotteryGeneratedNumber>();
            for (var original : ranked) {
                String n = original.getWinningNumber();
                var bucket = groups.get(SuffixReplay.suffix(n));
                var replacement = bucket.remove(random.nextInt(bucket.size()));
                shuffled.add(replacement);
                replacements.put(n, replacement.getWinningNumber());
            }
            result.shortlist = List.copyOf(shuffled);
            return Unit.INSTANCE;
        };
        var first = (PensionLotteryGeneratedNumber) SuffixReplay.call("generateCandidate", analysis, type,
                SuffixReplay.opposite(prior, type), null, new HashSet<>(SuffixReplay.numbers(prior)), prior,
                20000, poolSeed, null, null, true, null, null, capture, false);
        if (first == null) return null;
        result.preferred = replacements.get(first.getWinningNumber());
        if (result.preferred == null) throw new IllegalStateException("기존 선호 후보의 대체 번호 누락");
        return result;
    }
}
