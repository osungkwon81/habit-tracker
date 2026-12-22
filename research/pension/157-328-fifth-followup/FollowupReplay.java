package com.habittracker.ui.lotto;

import com.habittracker.data.local.entity.PensionLotteryDrawEntity;
import kotlin.random.Random;
import kotlin.random.RandomKt;

import java.io.BufferedWriter;
import java.io.IOException;
import java.nio.file.Files;
import java.nio.file.Path;
import java.nio.file.StandardOpenOption;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.EnumMap;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import java.util.TreeMap;
import java.util.regex.Pattern;

public class FollowupReplay {
    private static final List<Integer> DIGITS = List.of(0, 1, 2, 3, 4, 5, 6, 7, 8, 9);

    private static PensionLotteryGeneratorAnalysis withTens(PensionLotteryGeneratorAnalysis base, List<Integer> tens) {
        List<List<Integer>> digits = new ArrayList<>(base.getAppearedDigits());
        digits.set(4, List.copyOf(tens));
        return base.copy(base.getGenerationSnapshot(), base.getPreferDistinctLastDigits(), base.getSoftLastDigit(),
                base.getLastDigitStrength(), base.getAppearedLastDigitWeights(), base.getColdLastDigitWeights(),
                base.getLatestDraws(), base.getPastWinningNumbers(), base.getTargetScoreBand(), base.getTargetScoreBandDrawCount(),
                base.getTargetDuplicateLabel(), base.getTargetDuplicateDrawCount(), base.getTargetZeroScoreCount(),
                base.getTargetZeroScoreDrawCount(), base.getAllTimeCounts(), base.getTrendWeightedScores(),
                base.getGroupSelectionWeights(), digits, base.getTopAppearedLastDigits(), base.getZeroScoreDigits(),
                base.getLowestPositiveScoreDigits());
    }

    private record RecentTens(int[] counts, int twiceMedian, int last) {
        static RecentTens from(List<PensionLotteryDrawEntity> history) {
            int[] counts = new int[10];
            for (var draw : history.subList(0, 16)) counts[draw.getWinningNumber().charAt(4) - '0']++;
            int[] sorted = counts.clone();
            Arrays.sort(sorted);
            return new RecentTens(counts, sorted[4] + sorted[5], history.get(0).getWinningNumber().charAt(4) - '0');
        }

        List<Integer> weighted(String name) {
            // The app draws from this positional list by index, before its ordinary candidate filters.
            List<Integer> entries = new ArrayList<>(DIGITS);
            for (int d : DIGITS) {
                boolean doubleWeight = switch (name) {
                    case "tens_missing_weight" -> counts[d] == 0;
                    case "tens_seen_weight" -> counts[d] > 0;
                    case "tens_last_weight" -> d == last;
                    default -> throw new IllegalArgumentException(name);
                };
                if (doubleWeight) entries.add(d);
            }
            return entries;
        }
    }

    private static final class Model {
        final String name;
        final PensionLotteryGeneratorAnalysis appeared;
        final SuffixReplay.Arm arm = new SuffixReplay.Arm();
        final Map<PensionLotteryGenerationType, SuffixReplay.Pool> pools = new EnumMap<>(PensionLotteryGenerationType.class);

        Model(String name, PensionLotteryGeneratorAnalysis appeared) {
            this.name = name;
            this.appeared = appeared;
        }

        void issue(PensionLotteryGeneratorAnalysis base, List<PensionLotteryDrawEntity> history,
                   RecentTens recent, int slot, long roundSeed) throws Exception {
            if (!arm.failure.isEmpty()) return;
            boolean appearedSlot = name.equals("cold_first") ? slot % 2 == 0 : slot % 2 == 1;
            var type = appearedSlot ? PensionLotteryGenerationType.APPEARED : PensionLotteryGenerationType.COLD_MIX;
            var analysis = appearedSlot ? appeared : base;
            if (!pools.containsKey(type)) {
                long poolSeed = roundSeed * 32 + slot;
                var pool = name.equals("shuffle_hundreds")
                        ? DiverseMethods.shuffledPool(analysis, type, arm.tickets, poolSeed)
                        : SuffixReplay.create(analysis, type, arm.tickets, poolSeed);
                pools.put(type, pool);
            }
            var pool = pools.get(type);
            arm.issue(analysis, type, pool, roundSeed * 32 + 16 + slot, false);
            if (!arm.failure.isEmpty()) return;
            switch (name) {
                case "transition", "pair_lift", "batch_spread" -> DiverseMethods.adjust(name, arm, pool, type, history);
                case "fifth_middle" -> {
                    if (slot == 5) DiverseMethods.rerank(arm, pool, type,
                            n -> -Math.abs(2 * recent.counts()[n.charAt(4) - '0'] - recent.twiceMedian()));
                }
                case "fifth_spread" -> {
                    if (slot == 5) {
                        var prior = arm.tickets.subList(0, 4);
                        DiverseMethods.rerank(arm, pool, type, n -> {
                            int matches = 0;
                            for (var t : prior) {
                                if (n.charAt(3) == t.getWinningNumber().charAt(3)) matches++;
                                if (n.charAt(4) == t.getWinningNumber().charAt(4)) matches++;
                            }
                            return -matches;
                        });
                    }
                }
            }
        }
    }

    private static void row(BufferedWriter out, String... columns) throws IOException {
        out.write(String.join("\t", columns));
        out.newLine();
    }

    public static void main(String[] args) throws Exception {
        var draws = new TreeMap<Integer, PensionLotteryDrawEntity>();
        var encoded = Pattern.compile("\\s*(\\d+),([1-5]),(\\d{6})\\s*");
        for (String line : Files.readAllLines(Path.of(args[0]))) {
            var match = encoded.matcher(line);
            if (!match.matches()) continue;
            int round = Integer.parseInt(match.group(1));
            var draw = new PensionLotteryDrawEntity(round, Integer.parseInt(match.group(2)), match.group(3),
                    null, null, null, null, null);
            if (draws.put(round, draw) != null) throw new IllegalArgumentException("중복 회차 " + round);
        }
        if (draws.firstKey() != 1 || draws.headMap(328, false).size() != 327) {
            throw new IllegalArgumentException("과거 생성 입력 누락");
        }
        try (var out = Files.newBufferedWriter(Path.of(args[1]), StandardOpenOption.CREATE_NEW)) {
            row(out, "round", "count", "arm", "numbers", "failure");
            for (int round = 157; round <= 328; round++) {
                long roundSeed = 0x145B2L + round * 1000003L;
                var history = List.copyOf(draws.headMap(round, false).descendingMap().values());
                var base = (PensionLotteryGeneratorAnalysis) SuffixReplay.call("withCandidatePipeline",
                        SuffixReplay.call("forIndividualGeneration",
                                SuffixReplay.call("buildGeneratorAnalysis", history, 3, null, true, true, 1.0)),
                        SuffixReplay.PIPELINE, true, true);
                var recent = RecentTens.from(history);
                var tens = withTens(base, DIGITS);
                List<Model> models = new ArrayList<>();
                for (String name : List.of("baseline", "transition", "pair_lift", "batch_spread", "shuffle_hundreds", "cold_first")) {
                    models.add(new Model(name, base));
                }
                for (String name : List.of("all_tens", "fifth_middle", "fifth_spread")) models.add(new Model(name, tens));
                for (String name : List.of("tens_missing_weight", "tens_seen_weight", "tens_last_weight")) {
                    models.add(new Model(name, withTens(base, recent.weighted(name))));
                }
                Random random = RandomKt.Random(roundSeed ^ 0x51F15EEDL);
                List<String> uniform = new ArrayList<>();
                for (int slot = 1; slot <= 10; slot++) {
                    for (var model : models) model.issue(base, history, recent, slot, roundSeed);
                    String n;
                    do { n = String.format(Locale.ROOT, "%06d", random.nextInt(1000000)); } while (uniform.contains(n));
                    uniform.add(n);
                    if (slot == 5 || slot == 10) {
                        for (var model : models) {
                            row(out, String.valueOf(round), String.valueOf(slot), model.name,
                                    String.join(",", SuffixReplay.numbers(model.arm.tickets)), model.arm.failure);
                        }
                        row(out, String.valueOf(round), String.valueOf(slot), "uniform", String.join(",", uniform), "");
                    }
                }
            }
        }
    }
}
