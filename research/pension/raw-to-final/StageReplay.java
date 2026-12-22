package com.habittracker.ui.lotto;

import com.habittracker.data.local.entity.PensionLotteryDrawEntity;
import org.json.JSONArray;
import org.json.JSONObject;

import java.io.BufferedWriter;
import java.io.IOException;
import java.nio.file.Files;
import java.nio.file.Path;
import java.nio.file.StandardOpenOption;
import java.time.LocalDateTime;
import java.util.*;
import java.util.regex.Pattern;

public final class StageReplay {
    private static final String[] METHODS = {"baseline", "distinct250"};
    private record AnalysisKey(int round, double strength) {}

    private static List<String> strings(JSONArray values) throws Exception {
        List<String> out = new ArrayList<>();
        if (values != null) for (int i = 0; i < values.length(); i++) out.add(values.getString(i));
        return out;
    }

    private static TreeMap<Integer, PensionLotteryDrawEntity> history(Path file) throws IOException {
        var draws = new TreeMap<Integer, PensionLotteryDrawEntity>();
        var pattern = Pattern.compile("([1-9][0-9]*)\t([1-5])\t([0-9]{6})");
        try (var in = Files.newBufferedReader(file)) {
            if (!"round\tgroup\tnumber".equals(in.readLine())) throw new IOException("당첨 이력 열 오류");
            for (String line; (line = in.readLine()) != null;) {
                var m = pattern.matcher(line);
                if (!m.matches()) throw new IOException("당첨 이력 형식 오류");
                int round = Integer.parseInt(m.group(1));
                var draw = new PensionLotteryDrawEntity(round, Integer.parseInt(m.group(2)), m.group(3),
                        null, null, null, null, null);
                if (draws.put(round, draw) != null) throw new IOException("중복 회차 " + round);
            }
        }
        if (draws.size() != 343 || draws.firstKey() != 1 || draws.lastKey() != 343)
            throw new IOException("실기기 당첨 이력 1~343회 필요");
        return draws;
    }

    private static PensionLotteryGeneratorAnalysis analysis(int round, double strength,
            Map<AnalysisKey, PensionLotteryGeneratorAnalysis> cache, TreeMap<Integer, PensionLotteryDrawEntity> draws) throws Exception {
        var key = new AnalysisKey(round, strength);
        if (!cache.containsKey(key)) {
            var previous = List.copyOf(draws.headMap(round, false).descendingMap().values());
            if (previous.size() != round - 1) throw new IllegalArgumentException("추첨 전 이력 누락 " + round);
            var initial = SuffixReplay.call("buildGeneratorAnalysis", previous, 3, null, true, true, strength);
            var result = (PensionLotteryGeneratorAnalysis) SuffixReplay.call("withCandidatePipeline",
                    SuffixReplay.call("forIndividualGeneration", initial), SuffixReplay.PIPELINE, true, true);
            cache.put(key, result);
        }
        return cache.get(key);
    }

    private static PensionLotteryGeneratorAnalysis frozenConfig(PensionLotteryGeneratorAnalysis a, String settings) {
        var old = a.getGenerationSnapshot();
        var snapshot = new PensionLotteryGenerationSnapshot(old.getAnalysisThroughRound(), old.getInputDataHash(), settings);
        return a.copy(snapshot, a.getPreferDistinctLastDigits(), a.getSoftLastDigit(), a.getLastDigitStrength(),
                a.getAppearedLastDigitWeights(), a.getColdLastDigitWeights(), a.getLatestDraws(), a.getPastWinningNumbers(),
                a.getTargetScoreBand(), a.getTargetScoreBandDrawCount(), a.getTargetDuplicateLabel(),
                a.getTargetDuplicateDrawCount(), a.getTargetZeroScoreCount(), a.getTargetZeroScoreDrawCount(),
                a.getAllTimeCounts(), a.getTrendWeightedScores(), a.getGroupSelectionWeights(), a.getAppearedDigits(),
                a.getTopAppearedLastDigits(), a.getZeroScoreDigits(), a.getLowestPositiveScoreDigits());
    }

    private static List<PensionLotteryGeneratedNumber> companions(JSONObject ctx, PensionLotteryGeneratorAnalysis a,
                                                                    PensionLotteryGenerationType type) throws Exception {
        List<String> numbers = strings(ctx.optJSONArray("others"));
        Set<Integer> recent = new LinkedHashSet<>();
        if (ctx.has("settings") && SuffixReplay.PIPELINE.equals(new JSONObject(ctx.getString("settings")).optString("candidatePipelineId"))) {
            Set<String> endings = new HashSet<>(strings(ctx.getJSONArray("prior_suffixes")));
            for (String ending : endings) {
                int i = 0;
                while (i < numbers.size() && !numbers.get(i).endsWith(ending)) i++;
                if (i == numbers.size()) throw new IllegalArgumentException("저장된 최신 끝 두 자리를 가진 동반 번호 누락");
                recent.add(i);
            }
            int required = Math.min(3, numbers.size());
            for (int i = 0; recent.size() < required && i < numbers.size(); i++) {
                if (endings.contains(SuffixReplay.suffix(numbers.get(i)))) recent.add(i);
            }
            if (recent.size() != required) throw new IllegalArgumentException("최근 동반 번호 상태 복원 오류");
        }
        List<PensionLotteryGeneratedNumber> prior = new ArrayList<>();
        for (int i = 0; i < numbers.size(); i++) {
            String n = numbers.get(i);
            if (!n.matches("[0-9]{6}")) throw new IllegalArgumentException("동반 번호 형식 오류");
            // The kernel uses only last-digit counts and the most recent three suffixes of this list.
            var at = LocalDateTime.of(2000, 1, 1, 0, 0).plusSeconds(i + (recent.contains(i) ? numbers.size() : 0));
            prior.add(new PensionLotteryGeneratedNumber(type, 1, n, List.of(), 0, "", "", Set.of(), Map.of(),
                    0L, at, a.getGenerationSnapshot(), null));
        }
        return prior;
    }

    private static JSONObject stageJson(StageKernel.Stage stage) throws Exception {
        return new JSONObject().put("raw", new JSONArray(SuffixReplay.numbers(stage.raw())))
                .put("short", new JSONArray(SuffixReplay.numbers(stage.shortlist())))
                .put("selected", stage.selected() == null ? JSONObject.NULL : stage.selected().getWinningNumber())
                .put("attempts", stage.attempts()).put("failure", stage.failure());
    }

    private static void write(BufferedWriter out, JSONObject row) throws IOException {
        out.write(row.toString());
        out.newLine();
    }

    private static void single(JSONObject ctx, PensionLotteryGeneratorAnalysis a, BufferedWriter out) throws Exception {
        if (ctx.has("settings")) a = frozenConfig(a, ctx.getString("settings"));
        var type = PensionLotteryGenerationType.valueOf(ctx.getString("type"));
        var others = companions(ctx, a, type);
        String comparison = ctx.isNull("comparison") ? null : ctx.getString("comparison");
        Set<String> excluded = new HashSet<>(strings(ctx.getJSONArray("exclusions")));
        long seed = Long.parseLong(ctx.getString("seed"));
        for (String name : METHODS) {
            var stage = StageKernel.create(a, type, comparison, excluded, others, seed, name.equals("distinct250"));
            write(out, stageJson(stage).put("id", ctx.getString("id")).put("segment", ctx.getString("segment"))
                    .put("round", ctx.getInt("round")).put("type", type.name()).put("method", name));
        }
    }

    private static void sequence(int round, String method, PensionLotteryGeneratorAnalysis a, BufferedWriter out) throws Exception {
        long base = 0x145B2L + round * 1000003L;
        var arm = new SuffixReplay.Arm();
        Map<PensionLotteryGenerationType, SuffixReplay.Pool> pools = new EnumMap<>(PensionLotteryGenerationType.class);
        JSONObject stages = new JSONObject();
        for (int slot = 1; slot <= 10 && arm.failure.isEmpty(); slot++) {
            var type = slot % 2 == 1 ? PensionLotteryGenerationType.APPEARED : PensionLotteryGenerationType.COLD_MIX;
            if (!pools.containsKey(type)) {
                var stage = StageKernel.create(a, type, SuffixReplay.opposite(arm.tickets, type),
                        new HashSet<>(SuffixReplay.numbers(arm.tickets)), arm.tickets, base * 32 + slot,
                        method.equals("distinct250"));
                stages.put(type.name(), stageJson(stage));
                if (!stage.failure().isEmpty()) { arm.failure = stage.failure(); break; }
                var pool = new SuffixReplay.Pool();
                pool.shortlist = stage.shortlist();
                pool.preferred = stage.selected().getWinningNumber();
                pools.put(type, pool);
            }
            arm.issue(a, type, pools.get(type), base * 32 + 16 + slot, false);
        }
        write(out, new JSONObject().put("id", "seq-" + round).put("segment", "sequence").put("round", round)
                .put("method", method).put("stages", stages).put("picks", new JSONArray(SuffixReplay.numbers(arm.tickets)))
                .put("failure", arm.failure));
    }

    public static void main(String[] args) throws Exception {
        if (args.length != 3) throw new IllegalArgumentException("이력 TSV, 원본별 조건 JSONL, 발급 결과 JSONL 필요");
        var draws = history(Path.of(args[0]));
        var cache = new HashMap<AnalysisKey, PensionLotteryGeneratorAnalysis>();
        try (var out = Files.newBufferedWriter(Path.of(args[2]), StandardOpenOption.CREATE_NEW);
             var contexts = Files.newBufferedReader(Path.of(args[1]))) {
            Set<String> seen = new HashSet<>();
            int historical = 0;
            for (String line; (line = contexts.readLine()) != null;) {
                var ctx = new JSONObject(line);
                if (!seen.add(ctx.getString("id"))) throw new IllegalArgumentException("발급 조건 ID 중복");
                if (ctx.getString("segment").equals("historical")) historical++;
                single(ctx, analysis(ctx.getInt("round"), ctx.getDouble("strength"), cache, draws), out);
            }
            // The runner accepts the phone-only file or the previous raw study's combined context file.
            if (historical == 0) {
                for (int r = 157; r <= 341; r++) {
                    long base = 0x145B2L + r * 1000003L;
                    for (int i = 1; i <= 2; i++) {
                        String type = i == 1 ? "APPEARED" : "COLD_MIX";
                        var ctx = new JSONObject().put("id", "history-" + r + "-" + type).put("segment", "historical")
                                .put("round", r).put("type", type).put("seed", Long.toString(base * 32 + i))
                                .put("exclusions", new JSONArray()).put("comparison", JSONObject.NULL);
                        single(ctx, analysis(r, 1.0, cache, draws), out);
                    }
                }
            } else if (historical != 370) throw new IllegalArgumentException("단독 과거 재생 조건 수 오류");
            for (int round = 157; round <= 341; round++) {
                var a = analysis(round, 1.0, cache, draws);
                for (String method : METHODS) sequence(round, method, a, out);
            }
        }
    }
}
