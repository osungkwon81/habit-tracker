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
import java.util.ArrayDeque;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.Comparator;
import java.util.HashMap;
import java.util.HashSet;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.Set;

final class WideKernel {
    private static final int SIZE = 250;
    private static final int PROPOSALS = 500;
    private static final int LIMIT = 20_000;
    private static final long POLICY_SALT = 0x39c9b75d2a4e50e1L;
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

    private static int patternGroup(int suffix) {
        int h = suffix / 100, t = suffix / 10 % 10, u = suffix % 10;
        if (h == t && t == u) return 0;
        if (h == t) return 1;
        if (h == u) return 2;
        if (t == u) return 3;
        return 4;
    }

    private static void stratify(int[] endings, boolean[] keep, boolean byPattern, java.util.Random rng) {
        int groupCount = byPattern ? 5 : 10;
        var groups = new ArrayList<ArrayDeque<Integer>>(groupCount);
        for (int i = 0; i < groupCount; i++) groups.add(new ArrayDeque<>());
        for (int i = 0; i < endings.length; i++) {
            int group = byPattern ? patternGroup(endings[i]) : endings[i] / 100;
            groups.get(group).add(i);
        }
        int group = rng.nextInt(groupCount);
        int taken = 0;
        while (taken < SIZE) {
            Integer index = groups.get(group).poll();
            if (index != null) {
                keep[index] = true;
                taken++;
            }
            group = (group + 1) % groupCount;
        }
    }

    private static boolean[] choose(List<PensionLotteryGeneratedNumber> proposals, long seed, int arm) {
        int n = proposals.size();
        var keep = new boolean[n];
        int[] endings = new int[n];
        for (int i = 0; i < n; i++) endings[i] = Integer.parseInt(proposals.get(i).getWinningNumber().substring(3));
        var policyRng = new java.util.Random(seed ^ POLICY_SALT);
        switch (arm) {
            case 1 -> {
                int[] sample = new int[SIZE];
                for (int i = 0; i < SIZE; i++) sample[i] = i;
                for (int i = SIZE; i < n; i++) {
                    int slot = policyRng.nextInt(i + 1);
                    if (slot < SIZE) sample[slot] = i;
                }
                for (int index : sample) keep[index] = true;
            }
            case 2, 5 -> stratify(endings, keep, arm == 5, policyRng);
            case 3 -> {
                int phase = policyRng.nextInt(1000);
                for (int slot = 0; slot < SIZE; slot++) {
                    int target = (phase + slot * 4) % 1000;
                    int best = -1, distance = 1000;
                    for (int i = 0; i < n; i++) {
                        if (keep[i]) continue;
                        int gap = Math.abs(target - endings[i]);
                        gap = Math.min(gap, 1000 - gap);
                        if (gap < distance) {
                            best = i;
                            distance = gap;
                            if (gap == 0) break;
                        }
                    }
                    keep[best] = true;
                }
            }
            case 4 -> {
                int[] count = new int[1000];
                for (int ending : endings) count[ending]++;
                double[] keys = new double[n];
                Integer[] indices = new Integer[n];
                for (int i = 0; i < n; i++) {
                    indices[i] = i;
                    keys[i] = -Math.log1p(-policyRng.nextDouble()) * count[endings[i]];
                }
                Arrays.sort(indices, Comparator.comparingDouble(i -> keys[i]));
                for (int i = 0; i < SIZE; i++) keep[indices[i]] = true;
            }
            default -> throw new IllegalArgumentException("원본 방식 범위 오류 " + arm);
        }
        return keep;
    }

    static StageKernel.Stage create(PensionLotteryGeneratorAnalysis analysis, PensionLotteryGenerationType type,
            String comparison, Set<String> exclusions, List<PensionLotteryGeneratedNumber> others,
            long seed, int arm) throws Exception {
        if (arm < -1 || arm > 20) throw new IllegalArgumentException("실험 케이스 범위 오류 " + arm);
        if (arm <= 0 || arm > 5) return StageKernel.create(analysis, type, comparison, exclusions, others, seed, arm == -1);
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
        boolean[] keep = choose(proposals, seed, arm);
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
