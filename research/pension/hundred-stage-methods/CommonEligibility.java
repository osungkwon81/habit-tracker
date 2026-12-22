package com.habittracker.ui.lotto;

import com.habittracker.data.local.entity.PensionLotteryDrawEntity;
import com.habittracker.data.lotto.LotteryPatternModel;
import java.lang.reflect.Method;
import java.nio.file.Files;
import java.nio.file.Path;
import java.nio.file.StandardOpenOption;
import java.security.MessageDigest;
import java.util.HashMap;
import java.util.HexFormat;
import java.util.Map;
import java.util.TreeMap;
import org.json.JSONArray;
import org.json.JSONObject;

/** Post-draw diagnostic of necessary conditions shared by both historical proposal types. */
public final class CommonEligibility {
    private static String hash(Path path) throws Exception {
        return HexFormat.of().formatHex(MessageDigest.getInstance("SHA-256").digest(Files.readAllBytes(path)));
    }

    public static void main(String[] args) throws Exception {
        if (args.length != 4) throw new IllegalArgumentException("draws.json, 이전 generation.json, 진단 소스, 신규 결과 경로 필요");
        Path source = Path.of(args[0]);
        Path priorManifest = Path.of(args[1]);
        String digest = hash(source);
        if (!new JSONObject(Files.readString(priorManifest)).getString("draws_sha256").equals(digest))
            throw new IllegalArgumentException("원래 기기의 당첨 이력 스냅샷과 다릅니다.");
        var list = new JSONArray(Files.readString(source));
        var draws = new TreeMap<Integer, PensionLotteryDrawEntity>();
        for (int i = 0; i < list.length(); i++) {
            var row = list.getJSONObject(i);
            int r = row.getInt("round_no"), g = row.getInt("group_no");
            String n = row.getString("winning_number");
            if (r < 1 || r > 343 || g < 1 || g > 5 || !n.matches("[0-9]{6}") || draws.containsKey(r))
                throw new IllegalArgumentException("기기 회차·번호 오류 " + r);
            draws.put(r, new PensionLotteryDrawEntity(r, g, n, null, null, null, null, null));
        }
        if (draws.size() != 343) throw new IllegalArgumentException("기기 회차 누락");
        Method analysis = StageReplay.class.getDeclaredMethod("analysis", int.class, double.class, Map.class, TreeMap.class);
        analysis.setAccessible(true);
        Method pattern = PensionLotteryGeneratorViewModelKt.class.getDeclaredMethod("patternModel", PensionLotteryGeneratorAnalysis.class);
        pattern.setAccessible(true);
        var rows = new JSONArray();
        var excluded = new JSONArray();
        var included = new JSONArray();
        var counts = new TreeMap<String,Integer>();
        var combinations = new TreeMap<String,Integer>();
        for (String name : new String[]{"past_pass","score_band_pass","duplicate_pass","all_pass","blocked",
                "blocked_only_score","blocked_only_duplicate","blocked_score_and_duplicate","past_seen","pattern_admission_override"})
            counts.put(name, 0);
        for (int r = 157; r <= 341; r++) {
            // The analysis function can only access draws strictly before the target.
            var earlier = new TreeMap<>(draws.headMap(r, false));
            var a = (PensionLotteryGeneratorAnalysis) analysis.invoke(null, r, 1.0, new HashMap<>(), earlier);
            if (a.getGenerationSnapshot().getAnalysisThroughRound() != r - 1)
                throw new IllegalStateException("분석 기준 회차 오류 " + r);
            var model = (LotteryPatternModel) pattern.invoke(null, a);
            String n = draws.get(r).getWinningNumber();
            boolean pastOk = !a.getPastWinningNumbers().contains(n);
            String actualDup = PensionLotteryViewModelKt.pensionDuplicateLabel(n);
            boolean exact = a.getTargetDuplicateLabel().equals(actualDup);
            boolean admitted = model.admits$app_debug(n);
            boolean dupOk = exact || admitted;
            int total = PensionLotteryViewModelKt.calculatePensionNumberScores(a.getLatestDraws(), n)
                    .stream().mapToInt(Integer::intValue).sum();
            String actualBand = PensionLotteryViewModelKt.pensionScoreBandLabel(total);
            boolean scoreOk = a.getTargetScoreBand().equals(actualBand);
            boolean all = dupOk && scoreOk && pastOk;
            combinations.merge(String.format("past=%b,duplicate=%b,score=%b", pastOk, dupOk, scoreOk), 1, Integer::sum);
            if (pastOk) counts.merge("past_pass", 1, Integer::sum); else counts.merge("past_seen", 1, Integer::sum);
            if (scoreOk) counts.merge("score_band_pass", 1, Integer::sum);
            if (dupOk) counts.merge("duplicate_pass", 1, Integer::sum);
            if (admitted && !exact) counts.merge("pattern_admission_override", 1, Integer::sum);
            if (pastOk && !scoreOk && dupOk) counts.merge("blocked_only_score", 1, Integer::sum);
            if (pastOk && scoreOk && !dupOk) counts.merge("blocked_only_duplicate", 1, Integer::sum);
            if (pastOk && !scoreOk && !dupOk) counts.merge("blocked_score_and_duplicate", 1, Integer::sum);
            counts.merge(all ? "all_pass" : "blocked", 1, Integer::sum);
            (all ? included : excluded).put(r);
            rows.put(new JSONObject().put("round", r).put("winning_number", n).put("past_winner_exclusion_pass", pastOk)
                    .put("score_total", total).put("winning_score_band",actualBand).put("required_score_band",a.getTargetScoreBand())
                    .put("score_band_pass",scoreOk).put("winning_duplicate",actualDup).put("required_duplicate",a.getTargetDuplicateLabel())
                    .put("pattern_admitted", admitted).put("duplicate_pass",dupOk).put("all_three_pass",all));
        }
        var result = new JSONObject().put("scope", "157~341회, 분석 강도 1.0·전조의 두 생성 유형에 공통인 세 가지 필요조건을 확인한 사후 진단")
                .put("denominator", rows.length()).put("counts", new JSONObject(counts))
                .put("pass_combinations", new JSONObject(combinations)).put("common_eligible_rounds",included)
                .put("common_blocked_rounds",excluded).put("detail",rows).put("draws_sha256",digest)
                .put("prior_manifest_sha256",hash(priorManifest)).put("diagnostic_source_sha256",hash(Path.of(args[2])))
                .put("limitations","세 조건을 통과한 회차에서도 유형별 후보 생성 가능성, 추가 제외·동반 번호 조건, 250개 표집·최종 선택은 별도다. 생성기는 평가 대상 당첨번호를 입력받지 않는다.");
        Files.writeString(Path.of(args[3]), result.toString(2) + "\n", StandardOpenOption.CREATE_NEW);
        System.out.println("공통 필수조건 통과 집계 " + counts);
    }
}
