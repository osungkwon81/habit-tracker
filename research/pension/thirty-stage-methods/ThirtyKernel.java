package com.habittracker.ui.lotto;

import com.habittracker.data.lotto.LotteryPatternModel;
import kotlin.Unit;
import kotlin.jvm.functions.Function1;
import kotlin.jvm.functions.Function2;
import kotlin.random.Random;
import kotlin.random.RandomKt;

import java.lang.reflect.InvocationTargetException;
import java.lang.reflect.Method;
import java.time.LocalDateTime;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.HashSet;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.Set;

final class ThirtyKernel {
    private static final int SIZE = 250;
    private static final int PROPOSALS = 500;
    private static final int LIMIT = 20_000;
    private static final LocalDateTime REPLAY_TIME = LocalDateTime.of(2000, 1, 1, 0, 0);
    private static final Method APPEARED = method("buildAppearedSelection", PensionLotteryGeneratorAnalysis.class,
            Integer.class, Random.class);
    private static final Method COLD = method("buildColdMixSelection", PensionLotteryGeneratorAnalysis.class,
            Integer.class, Random.class);
    private static final Method MODEL = method("patternModel", PensionLotteryGeneratorAnalysis.class);
    private static final Method SELECT = method("generateCandidate$selectPool", List.class, LinkedHashMap.class,
            PensionLotteryGenerationType.class, PensionLotteryGeneratorAnalysis.class, List.class, String.class,
            LotteryPatternModel.class, boolean.class, Map.class, Function1.class, String.class, Integer.class,
            Set.class, long.class, Function2.class, Random.class);

    private static Method method(String name, Class<?>... params) {
        try {
            Method found = PensionLotteryGeneratorViewModelKt.class.getDeclaredMethod(name, params);
            found.setAccessible(true);
            return found;
        } catch (ReflectiveOperationException e) {
            throw new ExceptionInInitializerError(e);
        }
    }

    private static Object invoke(Method method, Object... args) throws Exception {
        try {
            return method.invoke(null, args);
        } catch (InvocationTargetException e) {
            if (e.getCause() instanceof Exception cause) throw cause;
            throw e;
        }
    }

    private static boolean compatible(String n, String comparison) {
        if (comparison == null) return true;
        if (n.charAt(5) == comparison.charAt(5)) return false;
        int differences = 0;
        for (int i = 0; i < 6; i++) if (n.charAt(i) != comparison.charAt(i)) differences++;
        return differences >= 3;
    }

    static StageKernel.Stage create(PensionLotteryGeneratorAnalysis analysis, PensionLotteryGenerationType type,
            String comparison, Set<String> exclusions, List<PensionLotteryGeneratedNumber> others,
            long seed, int arm) throws Exception {
        if (arm < -1 || arm > 7) throw new IllegalArgumentException("실험 케이스 범위 오류 " + arm);
        if (arm <= 0) return StageKernel.create(analysis, type, comparison, exclusions, others, seed, arm == -1);
        if (!analysis.getGenerationSnapshot().getUsesAllGroups() || !analysis.getSoftLastDigit()) {
            throw new IllegalArgumentException("연구 대상인 전조·개별 생성 설정과 다릅니다.");
        }
        Method builder = type.getPattern() == PensionLotteryNumberPattern.APPEARED ? APPEARED : COLD;
        if (builder == COLD && analysis.getTargetZeroScoreCount() > 0
                && analysis.getZeroScoreDigits().stream().filter(d -> !d.isEmpty()).count() < analysis.getTargetZeroScoreCount()) {
            return new StageKernel.Stage(List.of(), List.of(), null, 0, "COLD_ZERO_CONSTRAINT");
        }
        Integer comparisonLast = comparison == null ? null : Integer.valueOf(comparison.charAt(5) - '0');
        Random rng = RandomKt.Random(seed);
        var model = (LotteryPatternModel) invoke(MODEL, analysis);
        var proposals = new ArrayList<PensionLotteryGeneratedNumber>(PROPOSALS);
        var seen = new HashSet<String>();
        int attempts = 0;
        while (attempts < LIMIT && proposals.size() < PROPOSALS) {
            attempts++;
            var proposal = (CandidateSelection) invoke(builder, analysis, comparisonLast, rng);
            if (proposal == null) continue;
            String n = proposal.getWinningNumber();
            if (analysis.getPastWinningNumbers().contains(n) || exclusions.contains(n) || !compatible(n, comparison)) continue;
            String duplicateLabel = PensionLotteryViewModelKt.pensionDuplicateLabel(n);
            if (!duplicateLabel.equals(analysis.getTargetDuplicateLabel())
                    && (model.getWeights().isEmpty() || !model.admits$app_debug(n))) continue;
            List<Integer> scores = PensionLotteryViewModelKt.calculatePensionNumberScores(analysis.getLatestDraws(), n);
            int total = 0;
            for (int score : scores) total += score;
            if (!PensionLotteryViewModelKt.pensionScoreBandLabel(total).equals(analysis.getTargetScoreBand())
                    || !seen.add(n)) continue;
            proposals.add(new PensionLotteryGeneratedNumber(type, 1, n, scores, total, analysis.getTargetScoreBand(),
                    duplicateLabel, proposal.getColdPositions(), proposal.getColdPriorityScores(), seed,
                    REPLAY_TIME, analysis.getGenerationSnapshot(), null));
        }
        if (proposals.size() < SIZE) return new StageKernel.Stage(List.of(), List.of(), null, attempts, "RAW_UNDER_250");
        boolean[] keep = ThirtyRaw.choose(proposals, seed, arm);
        var tickets = new ArrayList<PensionLotteryGeneratedNumber>(SIZE);
        var orderedPool = new LinkedHashMap<String, PensionLotteryGeneratedNumber>();
        for (int i = 0; i < proposals.size(); i++) {
            if (!keep[i]) continue;
            var ticket = proposals.get(i);
            tickets.add(ticket);
            orderedPool.put(ticket.getWinningNumber(), ticket);
        }
        if (tickets.size() != SIZE) throw new IllegalStateException("원본 250개 선택 불일치 " + arm);
        var uses = new HashMap<Integer, Integer>();
        if (analysis.getPreferDistinctLastDigits()) {
            for (var other : others) uses.merge(other.getWinningNumber().charAt(5) - '0', 1, Integer::sum);
        }
        var shortlist = new ArrayList<PensionLotteryGeneratedNumber>(50);
        Function2<List<PensionLotteryGeneratedNumber>, List<PensionLotteryGeneratedNumber>, Unit> capture =
                (raw, ranked) -> {
                    if (ranked.size() != 50 || !raw.equals(tickets)) throw new IllegalStateException("압축 원본·개수 불일치");
                    shortlist.addAll(ranked);
                    return Unit.INSTANCE;
                };
        var chosen = (PensionLotteryGeneratedNumber) invoke(SELECT, null, orderedPool, type, analysis,
                others, null, model, false, uses, null, comparison, null, exclusions, seed, capture, rng);
        if (chosen != null && (shortlist.size() != 50 || !shortlist.contains(chosen))) {
            throw new IllegalStateException("최종 번호가 앱 압축 목록에 없습니다.");
        }
        return new StageKernel.Stage(List.copyOf(tickets), List.copyOf(shortlist), chosen, attempts,
                chosen == null ? "NO_ELIGIBLE_SHORTLIST" : "");
    }
}
