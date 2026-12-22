package com.habittracker.ui.lotto;

import java.util.HashSet;
import java.util.List;
import java.util.Set;

final class SuffixRankAlternatives {
    static void adjust(SuffixReplay.Arm arm, SuffixReplay.Pool pool, PensionLotteryGenerationType type,
                       PensionLotteryGeneratorAnalysis analysis, boolean preferHigh) {
        int slot = arm.tickets.size() - 1;
        var issued = arm.tickets.get(slot);
        String original = issued.getWinningNumber();
        List<PensionLotteryGeneratedNumber> prior = arm.tickets.subList(0, slot);
        Set<String> excluded = new HashSet<>(SuffixReplay.numbers(prior));
        Set<String> recentSuffixes = new HashSet<>();
        for (var ticket : prior.subList(Math.max(0, slot - 3), slot)) {
            recentSuffixes.add(SuffixReplay.suffix(ticket.getWinningNumber()));
        }
        String opposite = SuffixReplay.opposite(prior, type);
        var draws = analysis.getLatestDraws();
        if (draws.size() != 16) throw new IllegalStateException("연금 점수에 필요한 직전 16회 이력 누락");
        int[][] frequencies = new int[2][10];
        for (var draw : draws) {
            String n = draw.getWinningNumber();
            frequencies[0][n.charAt(3) - '0']++;
            frequencies[1][n.charAt(4) - '0']++;
        }
        var best = issued;
        int bestScore = score(original, frequencies);
        for (var candidate : pool.shortlist) {
            String n = candidate.getWinningNumber();
            if (n.charAt(5) != original.charAt(5) || excluded.contains(n)
                    || recentSuffixes.contains(SuffixReplay.suffix(n)) || !compatible(n, opposite)) continue;
            int score = score(n, frequencies);
            if (preferHigh ? score > bestScore : score < bestScore) {
                best = candidate;
                bestScore = score;
            }
        }
        if (best == issued) return;
        arm.tickets.set(slot, best.copy(best.getType(), best.getGroupNo(), best.getWinningNumber(), best.getDigitScores(),
                best.getTotalScore(), best.getScoreBand(), best.getDuplicateLabel(), best.getColdPositions(),
                best.getColdPriorityScores(), best.getGenerationSeed(), issued.getGeneratedAt(), best.getGenerationSnapshot(),
                best.getReplacesSavedNumberId()));
    }

    private static int score(String n, int[][] frequencies) {
        return frequencies[0][n.charAt(3) - '0'] + frequencies[1][n.charAt(4) - '0'];
    }

    private static boolean compatible(String n, String opposite) {
        if (opposite == null) return true;
        if (n.charAt(5) == opposite.charAt(5)) return false;
        int differences = 0;
        for (int i = 0; i < n.length(); i++) {
            if (n.charAt(i) != opposite.charAt(i)) differences++;
        }
        return differences >= 3;
    }
}
