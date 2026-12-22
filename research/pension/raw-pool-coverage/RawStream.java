package com.habittracker.ui.lotto;

import com.habittracker.data.local.entity.PensionLotteryDrawEntity;
import com.habittracker.data.lotto.LotteryPatternModel;
import com.habittracker.data.lotto.LottoDesignRecordJson;
import kotlin.random.Random;
import kotlin.random.RandomKt;
import org.json.JSONArray;
import org.json.JSONObject;

import java.io.BufferedWriter;
import java.io.IOException;
import java.io.OutputStreamWriter;
import java.lang.reflect.InvocationTargetException;
import java.lang.reflect.Method;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.nio.file.StandardOpenOption;
import java.util.HashMap;
import java.util.HashSet;
import java.util.List;
import java.util.Map;
import java.util.Set;
import java.util.TreeMap;
import java.util.regex.Pattern;
import java.util.zip.GZIPOutputStream;

public final class RawStream {
    private static final int MAX_ATTEMPTS = 20_000;
    private static final int POOL_SIZE = 250;
    private static final Method APPEARED = builder("buildAppearedSelection");
    private static final Method COLD = builder("buildColdMixSelection");

    private record AnalysisKey(int round, double strength) {}

    private static Method builder(String methodName) {
        try {
            Method m = PensionLotteryGeneratorViewModelKt.class.getDeclaredMethod(methodName,
                    PensionLotteryGeneratorAnalysis.class, Integer.class, Random.class);
            m.setAccessible(true);
            return m;
        } catch (ReflectiveOperationException e) {
            throw new ExceptionInInitializerError(e);
        }
    }

    private static CandidateSelection propose(Method m, PensionLotteryGeneratorAnalysis analysis,
                                             Integer comparisonLast, Random rng) throws Exception {
        try {
            return (CandidateSelection) m.invoke(null, analysis, comparisonLast, rng);
        } catch (InvocationTargetException e) {
            if (e.getCause() instanceof Exception cause) throw cause;
            throw e;
        }
    }

    private static TreeMap<Integer, PensionLotteryDrawEntity> readHistory(Path path) throws IOException {
        var history = new TreeMap<Integer, PensionLotteryDrawEntity>();
        var pattern = Pattern.compile("([1-9][0-9]*)\t([1-5])\t([0-9]{6})");
        try (var in = Files.newBufferedReader(path)) {
            if (!"round\tgroup\tnumber".equals(in.readLine())) throw new IOException("당첨 이력 열 오류");
            for (String line; (line = in.readLine()) != null;) {
                var m = pattern.matcher(line);
                if (!m.matches()) throw new IOException("당첨 이력 형식 오류");
                int round = Integer.parseInt(m.group(1));
                var draw = new PensionLotteryDrawEntity(round, Integer.parseInt(m.group(2)), m.group(3),
                        null, null, null, null, null);
                if (history.put(round, draw) != null) throw new IOException("당첨 이력 회차 중복 " + round);
            }
        }
        return history;
    }

    private static LotteryPatternModel model(JSONObject ctx, PensionLotteryGeneratorAnalysis analysis) throws Exception {
        String config = ctx.optString("settings", analysis.getGenerationSnapshot().getConfigJson());
        var snapshot = new PensionLotteryGenerationSnapshot(
                analysis.getGenerationSnapshot().getAnalysisThroughRound(),
                analysis.getGenerationSnapshot().getInputDataHash(), config);
        var parsed = new JSONObject(config);
        if (!snapshot.getUsesAllGroups() || !analysis.getSoftLastDigit()
                || parsed.optDouble("lastDigitStrength", 1.0) != analysis.getLastDigitStrength()) {
            throw new IllegalArgumentException("개별 연금 생성 가중치 또는 전조 조건 불일치");
        }
        if (!parsed.has("patternModel")) return new LotteryPatternModel();
        byte[] json = parsed.getJSONObject("patternModel").toString().getBytes(StandardCharsets.UTF_8);
        return LotteryPatternModel.Companion.from$app_debug(LottoDesignRecordJson.INSTANCE.decode(json, false));
    }

    private static boolean compatible(String value, String opposite) {
        if (opposite == null) return true;
        if (opposite.charAt(5) == value.charAt(5)) return false;
        int differences = 0;
        for (int i = 0; i < 6; i++) if (value.charAt(i) != opposite.charAt(i)) differences++;
        return differences >= 3;
    }

    private static void generate(JSONObject ctx, PensionLotteryGeneratorAnalysis analysis, BufferedWriter out) throws Exception {
        String id = ctx.getString("id");
        String comparison = ctx.isNull("comparison") ? null : ctx.getString("comparison");
        if (id.isBlank() || !id.matches("[^\t\r\n]+") || (comparison != null && !comparison.matches("[0-9]{6}"))) {
            throw new IllegalArgumentException("발급 식별자 또는 동반 번호 오류");
        }
        Integer last = comparison == null ? null : Integer.valueOf(comparison.charAt(5) - '0');
        JSONArray rawExclusions = ctx.getJSONArray("exclusions");
        Set<String> excluded = new HashSet<>();
        for (int i = 0; i < rawExclusions.length(); i++) excluded.add(rawExclusions.getString(i));
        JSONArray expected = ctx.optJSONArray("expected");
        if (expected != null && expected.length() != POOL_SIZE) throw new IllegalArgumentException(id + " 보관 원본 크기 오류");
        Method generator = switch (ctx.getString("type")) {
            case "APPEARED", "APPEARED_SECOND" -> APPEARED;
            case "COLD_MIX", "COLD_MIX_SECOND" -> COLD;
            default -> throw new IllegalArgumentException(id + " 지원하지 않는 유형");
        };
        Random rng = RandomKt.Random(Long.parseLong(ctx.getString("seed")));
        var pattern = model(ctx, analysis);
        Set<String> unique = new HashSet<>();
        boolean[] endings = new boolean[1000];
        int distinctEndings = 0;
        boolean impossible = generator == COLD && analysis.getTargetZeroScoreCount() > 0
                && analysis.getZeroScoreDigits().stream().filter(d -> !d.isEmpty()).count() < analysis.getTargetZeroScoreCount();
        for (int attempt = 1; !impossible && attempt <= MAX_ATTEMPTS; attempt++) {
            CandidateSelection proposal = propose(generator, analysis, last, rng);
            if (proposal == null) continue;
            String number = proposal.getWinningNumber();
            if (analysis.getPastWinningNumbers().contains(number) || excluded.contains(number)
                    || !compatible(number, comparison)) continue;
            if (!PensionLotteryViewModelKt.pensionDuplicateLabel(number).equals(analysis.getTargetDuplicateLabel())
                    && (pattern.getWeights().isEmpty() || !pattern.admits$app_debug(number))) continue;
            int total = 0;
            for (int s : PensionLotteryViewModelKt.calculatePensionNumberScores(analysis.getLatestDraws(), number)) total += s;
            if (!PensionLotteryViewModelKt.pensionScoreBandLabel(total).equals(analysis.getTargetScoreBand())) continue;
            // In the app's all-groups raw-pool path no group draw or final-selection random call occurs here.
            if (!unique.add(number)) continue;
            int ordinal = unique.size() - 1;
            if (expected != null && ordinal < POOL_SIZE && !number.equals(expected.getString(ordinal))) {
                throw new IllegalStateException(id + " 실제 원본과 후보 생성 순서 불일치: " + (ordinal + 1) + "번째");
            }
            out.write(id + "\t" + attempt + "\t" + number);
            out.newLine();
            int ending = Integer.parseInt(number.substring(3));
            if (!endings[ending]) {
                endings[ending] = true;
                if (++distinctEndings == POOL_SIZE) break;
            }
        }
        if (expected != null && unique.size() < POOL_SIZE) throw new IllegalStateException(id + " 실제 원본 250개 재현 실패");
    }

    public static void main(String[] args) throws Exception {
        if (args.length != 3) throw new IllegalArgumentException("이력 TSV, 발급 조건 JSONL, 출력 TSV.GZ가 필요합니다.");
        var history = readHistory(Path.of(args[0]));
        Map<AnalysisKey, PensionLotteryGeneratorAnalysis> cache = new HashMap<>();
        Set<String> ids = new HashSet<>();
        try (var input = Files.newBufferedReader(Path.of(args[1]));
             var out = new BufferedWriter(new OutputStreamWriter(new GZIPOutputStream(
                     Files.newOutputStream(Path.of(args[2]), StandardOpenOption.CREATE_NEW)), StandardCharsets.UTF_8))) {
            out.write("id\tattempt\tnumber\n");
            for (String line; (line = input.readLine()) != null;) {
                var ctx = new JSONObject(line);
                if (!ids.add(ctx.getString("id"))) throw new IllegalArgumentException("중복 발급 조건 " + ctx.getString("id"));
                int round = ctx.getInt("round");
                var key = new AnalysisKey(round, ctx.getDouble("strength"));
                var analysis = cache.get(key);
                if (analysis == null) {
                    var draws = List.copyOf(history.headMap(round, false).descendingMap().values());
                    if (draws.size() != round - 1) throw new IOException("당첨 이력 누락, 대상 " + round);
                    analysis = (PensionLotteryGeneratorAnalysis) SuffixReplay.call("forIndividualGeneration",
                            SuffixReplay.call("buildGeneratorAnalysis", draws, 3, null, true, true, key.strength()));
                    cache.put(key, analysis);
                }
                generate(ctx, analysis, out);
            }
        }
    }
}
