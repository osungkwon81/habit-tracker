package com.habittracker.ui.lotto;

import com.habittracker.data.local.entity.PensionLotteryDrawEntity;
import kotlin.Unit;
import kotlin.jvm.functions.Function2;
import kotlin.random.Random;
import kotlin.random.RandomKt;

import java.io.BufferedWriter;
import java.nio.file.Files;
import java.nio.file.Path;
import java.nio.file.StandardOpenOption;
import java.util.ArrayList;
import java.util.EnumMap;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import java.util.Set;
import java.util.TreeMap;
import java.util.regex.Pattern;
import java.util.stream.Collectors;

public class SuffixThreeReplay {
    private static PensionLotteryGeneratorAnalysis allowAllDigitsAt(PensionLotteryGeneratorAnalysis base, int... positions) {
        List<List<Integer>> digits = new ArrayList<>(base.getAppearedDigits());
        if (digits.size() != 6) throw new IllegalArgumentException("출현 후보 자리 수 불일치");
        for (int position : positions) digits.set(position, List.of(0, 1, 2, 3, 4, 5, 6, 7, 8, 9));
        return base.copy(base.getGenerationSnapshot(), base.getPreferDistinctLastDigits(), base.getSoftLastDigit(),
                base.getLastDigitStrength(), base.getAppearedLastDigitWeights(), base.getColdLastDigitWeights(),
                base.getLatestDraws(), base.getPastWinningNumbers(), base.getTargetScoreBand(), base.getTargetScoreBandDrawCount(),
                base.getTargetDuplicateLabel(), base.getTargetDuplicateDrawCount(), base.getTargetZeroScoreCount(),
                base.getTargetZeroScoreDrawCount(), base.getAllTimeCounts(), base.getTrendWeightedScores(),
                base.getGroupSelectionWeights(), digits, base.getTopAppearedLastDigits(), base.getZeroScoreDigits(),
                base.getLowestPositiveScoreDigits());
    }

    private static String suffixes(List<PensionLotteryGeneratedNumber> tickets) {
        return tickets.stream().map(t -> t.getWinningNumber().substring(3)).distinct().sorted()
                .collect(Collectors.joining(","));
    }

    private static class Model {
        final String name;
        final PensionLotteryGeneratorAnalysis appeared;
        final SuffixReplay.Arm arm = new SuffixReplay.Arm();
        final Map<PensionLotteryGenerationType, SuffixReplay.Pool> pools = new EnumMap<>(PensionLotteryGenerationType.class);
        String rawSuffixes = "";
        String shortSuffixes = "";

        Model(String name, PensionLotteryGeneratorAnalysis appeared) {
            this.name = name;
            this.appeared = appeared;
        }

        SuffixReplay.Pool firstAppearedPool(long seed) throws Exception {
            if (!arm.tickets.isEmpty()) throw new IllegalStateException("출현형이 첫 번째 슬롯이어야 합니다.");
            var pool = new SuffixReplay.Pool();
            Function2<List<PensionLotteryGeneratedNumber>, List<PensionLotteryGeneratedNumber>, Unit> capture = (raw, ranked) -> {
                if (raw.size() != 250 || ranked.size() != 50) throw new IllegalStateException("후보 수 불일치");
                rawSuffixes = suffixes(raw);
                shortSuffixes = suffixes(ranked);
                pool.shortlist = List.copyOf(ranked);
                return Unit.INSTANCE;
            };
            var chosen = (PensionLotteryGeneratedNumber) SuffixReplay.call("generateCandidate", appeared,
                    PensionLotteryGenerationType.APPEARED, null, null, Set.of(), arm.tickets, 20000,
                    seed, null, null, true, null, null, capture, false);
            if (chosen == null) return null;
            pool.preferred = chosen.getWinningNumber();
            return pool;
        }

        void issue(PensionLotteryGeneratorAnalysis base, int slot, long roundSeed) throws Exception {
            if (!arm.failure.isEmpty()) return;
            var type = slot % 2 == 1 ? PensionLotteryGenerationType.APPEARED : PensionLotteryGenerationType.COLD_MIX;
            var analysis = type == PensionLotteryGenerationType.APPEARED ? appeared : base;
            if (!pools.containsKey(type)) {
                long seed = roundSeed * 32 + slot;
                var pool = type == PensionLotteryGenerationType.APPEARED ? firstAppearedPool(seed)
                        : SuffixReplay.create(analysis, type, arm.tickets, seed);
                pools.put(type, pool);
            }
            var pool = pools.get(type);
            arm.issue(analysis, type, pool, roundSeed * 32 + 16 + slot, false);
            if (arm.failure.isEmpty() && (name.equals("recent_high") || name.equals("recent_low"))) {
                SuffixRankAlternatives.adjust(arm, pool, type, analysis, name.equals("recent_high"));
            }
        }
    }

    private static void row(BufferedWriter out, String... columns) throws java.io.IOException {
        out.write(String.join("\t", columns));
        out.newLine();
    }

    public static void main(String[] args) throws Exception {
        var draws = new TreeMap<Integer, PensionLotteryDrawEntity>();
        var encoded = Pattern.compile("\\s*(\\d+),([1-5]),(\\d{6})\\s*");
        for (String line : Files.readAllLines(Path.of(args[0]))) {
            var m = encoded.matcher(line);
            if (!m.matches()) continue;
            int round = Integer.parseInt(m.group(1));
            var draw = new PensionLotteryDrawEntity(round, Integer.parseInt(m.group(2)), m.group(3),
                    null, null, null, null, null);
            if (draws.put(round, draw) != null) throw new IllegalArgumentException("중복 회차 " + round);
        }
        if (draws.firstKey() != 1 || draws.headMap(328, false).size() != 327) {
            throw new IllegalArgumentException("과거 생성 입력 누락");
        }
        try (var out = Files.newBufferedWriter(Path.of(args[1]), StandardOpenOption.CREATE_NEW);
             var stages = Files.newBufferedWriter(Path.of(args[2]), StandardOpenOption.CREATE_NEW)) {
            row(out, "round", "count", "arm", "numbers", "failure");
            row(stages, "round", "arm", "raw_suffixes", "short_suffixes");
            for (int round = 157; round <= 328; round++) {
                long roundSeed = 0x145B2L + round * 1000003L;
                var history = List.copyOf(draws.headMap(round, false).descendingMap().values());
                var base = (PensionLotteryGeneratorAnalysis) SuffixReplay.call("withCandidatePipeline",
                        SuffixReplay.call("forIndividualGeneration",
                                SuffixReplay.call("buildGeneratorAnalysis", history, 3, null, true, true, 1.0)),
                        SuffixReplay.PIPELINE, true, true);
                var models = List.of(new Model("baseline", base),
                        new Model("all_tens", allowAllDigitsAt(base, 4)),
                        new Model("all_hundreds", allowAllDigitsAt(base, 3)),
                        new Model("all_tens_hundreds", allowAllDigitsAt(base, 3, 4)),
                        new Model("recent_high", base), new Model("recent_low", base));
                Random random = RandomKt.Random(roundSeed ^ 0x51F15EEDL);
                List<String> control = new ArrayList<>();
                for (int slot = 1; slot <= 10; slot++) {
                    for (Model model : models) model.issue(base, slot, roundSeed);
                    String n;
                    do { n = String.format(Locale.ROOT, "%06d", random.nextInt(1000000)); } while (control.contains(n));
                    control.add(n);
                    if (slot == 5 || slot == 10) {
                        for (Model model : models) {
                            row(out, String.valueOf(round), String.valueOf(slot), model.name,
                                    String.join(",", SuffixReplay.numbers(model.arm.tickets)), model.arm.failure);
                        }
                        row(out, String.valueOf(round), String.valueOf(slot), "uniform", String.join(",", control), "");
                    }
                }
                for (Model model : models) {
                    row(stages, String.valueOf(round), model.name, model.rawSuffixes, model.shortSuffixes);
                }
            }
        }
    }
}
