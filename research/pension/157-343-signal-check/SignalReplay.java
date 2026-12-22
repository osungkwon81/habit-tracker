package com.habittracker.ui.lotto;

import com.habittracker.data.local.entity.PensionLotteryDrawEntity;
import kotlin.random.Random;
import kotlin.random.RandomKt;

import java.io.BufferedWriter;
import java.io.DataInputStream;
import java.io.IOException;
import java.nio.file.Files;
import java.nio.file.Path;
import java.nio.file.StandardOpenOption;
import java.util.ArrayList;
import java.util.EnumMap;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import java.util.TreeMap;
import java.util.regex.Pattern;
import java.util.zip.GZIPInputStream;

public final class SignalReplay {
    private static final List<String> MODELS = List.of("position", "recent", "adjacent", "shape", "step");
    private static final int FIRST = 157;

    private static PensionLotteryGeneratorAnalysis allTens(PensionLotteryGeneratorAnalysis base) {
        var positions = new ArrayList<>(base.getAppearedDigits());
        positions.set(4, List.of(0, 1, 2, 3, 4, 5, 6, 7, 8, 9));
        return base.copy(base.getGenerationSnapshot(), base.getPreferDistinctLastDigits(), base.getSoftLastDigit(),
                base.getLastDigitStrength(), base.getAppearedLastDigitWeights(), base.getColdLastDigitWeights(),
                base.getLatestDraws(), base.getPastWinningNumbers(), base.getTargetScoreBand(), base.getTargetScoreBandDrawCount(),
                base.getTargetDuplicateLabel(), base.getTargetDuplicateDrawCount(), base.getTargetZeroScoreCount(),
                base.getTargetZeroScoreDrawCount(), base.getAllTimeCounts(), base.getTrendWeightedScores(),
                base.getGroupSelectionWeights(), positions, base.getTopAppearedLastDigits(), base.getZeroScoreDigits(),
                base.getLowestPositiveScoreDigits());
    }

    private static final class Arm {
        final String name;
        final PensionLotteryGeneratorAnalysis appeared;
        final double[] probabilities;
        final SuffixReplay.Arm issued = new SuffixReplay.Arm();
        final Map<PensionLotteryGenerationType, SuffixReplay.Pool> pools = new EnumMap<>(PensionLotteryGenerationType.class);

        Arm(String name, PensionLotteryGeneratorAnalysis appeared, double[] probabilities) {
            this.name = name;
            this.appeared = appeared;
            this.probabilities = probabilities;
        }

        void issue(PensionLotteryGeneratorAnalysis base, int slot, long seed) throws Exception {
            if (!issued.failure.isEmpty()) return;
            var type = slot % 2 == 1 ? PensionLotteryGenerationType.APPEARED : PensionLotteryGenerationType.COLD_MIX;
            var analysis = type == PensionLotteryGenerationType.APPEARED ? appeared : base;
            if (!pools.containsKey(type)) {
                pools.put(type, SuffixReplay.create(analysis, type, issued.tickets, seed * 32 + slot));
            }
            var pool = pools.get(type);
            issued.issue(analysis, type, pool, seed * 32 + 16 + slot, false);
            if (probabilities != null && issued.failure.isEmpty()) {
                DiverseMethods.rerank(issued, pool, type, n -> probabilities[Integer.parseInt(n.substring(3))]);
            }
        }
    }

    private static TreeMap<Integer, PensionLotteryDrawEntity> readHistory(Path path, int last) throws IOException {
        var history = new TreeMap<Integer, PensionLotteryDrawEntity>();
        var format = Pattern.compile("([1-9][0-9]*)\t([1-5])\t([0-9]{6})");
        try (var in = Files.newBufferedReader(path)) {
            if (!"round\tgroup\tnumber".equals(in.readLine())) throw new IOException("당첨 이력 표 머리글 오류");
            String line;
            while ((line = in.readLine()) != null) {
                var match = format.matcher(line);
                if (!match.matches()) throw new IOException("당첨 이력 행 형식 오류");
                int round = Integer.parseInt(match.group(1));
                var draw = new PensionLotteryDrawEntity(round, Integer.parseInt(match.group(2)), match.group(3),
                        null, null, null, null, null);
                if (history.put(round, draw) != null) throw new IOException("당첨 이력 회차 중복 " + round);
            }
        }
        if (last < FIRST || history.headMap(last, false).size() != last - 1) {
            throw new IOException("생성에 필요한 과거 회차 이력 누락, 대상 회차 " + last);
        }
        return history;
    }

    private static double[] readProbabilities(DataInputStream input, int round, String model) throws IOException {
        double[] probabilities = new double[1000];
        double total = 0.0;
        for (int i = 0; i < probabilities.length; i++) {
            double value = input.readDouble();
            if (!Double.isFinite(value) || value <= 0 || value > 1) {
                throw new IOException("모델 확률 오류 " + round + " " + model + " " + i);
            }
            probabilities[i] = value;
            total += value;
        }
        if (Math.abs(total - 1.0) > 1e-9) throw new IOException("모델 확률 합 오류 " + round + " " + model);
        return probabilities;
    }

    private static void row(BufferedWriter output, String... columns) throws IOException {
        output.write(String.join("\t", columns));
        output.newLine();
    }

    public static void main(String[] args) throws Exception {
        if (args.length != 4) throw new IllegalArgumentException("당첨 이력 TSV, 확률 GZIP, 출력 TSV, 종료 회차가 필요합니다.");
        int last = Integer.parseInt(args[3]);
        var draws = readHistory(Path.of(args[0]), last);
        try (var input = new DataInputStream(new java.io.BufferedInputStream(new GZIPInputStream(Files.newInputStream(Path.of(args[1])))));
             var output = Files.newBufferedWriter(Path.of(args[2]), StandardOpenOption.CREATE_NEW)) {
            row(output, "round", "count", "arm", "numbers", "failure");
            for (int round = FIRST; round <= last; round++) {
                if (input.readInt() != round) throw new IOException("확률 파일 회차 불일치 " + round);
                var history = List.copyOf(draws.headMap(round, false).descendingMap().values());
                var base = (PensionLotteryGeneratorAnalysis) SuffixReplay.call("withCandidatePipeline",
                        SuffixReplay.call("forIndividualGeneration",
                                SuffixReplay.call("buildGeneratorAnalysis", history, 3, null, true, true, 1.0)),
                        SuffixReplay.PIPELINE, true, true);
                var arms = new ArrayList<Arm>();
                arms.add(new Arm("baseline", base, null));
                arms.add(new Arm("all_tens", allTens(base), null));
                for (String model : MODELS) arms.add(new Arm(model, base, readProbabilities(input, round, model)));
                long seed = 0x145B2L + round * 1000003L;
                Random random = RandomKt.Random(seed ^ 0x51F15EEDL);
                var uniform = new ArrayList<String>();
                for (int slot = 1; slot <= 10; slot++) {
                    for (Arm arm : arms) arm.issue(base, slot, seed);
                    String n;
                    do { n = String.format(Locale.ROOT, "%06d", random.nextInt(1000000)); } while (uniform.contains(n));
                    uniform.add(n);
                    if (slot == 5 || slot == 10) {
                        for (Arm arm : arms) {
                            row(output, String.valueOf(round), String.valueOf(slot), arm.name,
                                    String.join(",", SuffixReplay.numbers(arm.issued.tickets)), arm.issued.failure);
                        }
                        row(output, String.valueOf(round), String.valueOf(slot), "uniform", String.join(",", uniform), "");
                    }
                }
            }
            if (input.read() != -1) throw new IOException("종료 회차 이후 확률 파일 추가 데이터");
        }
    }
}
