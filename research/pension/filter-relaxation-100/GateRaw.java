package com.habittracker.ui.lotto;

import com.habittracker.data.lotto.LotteryPatternModel;
import kotlin.random.Random;
import kotlin.random.RandomKt;

import java.lang.reflect.InvocationTargetException;
import java.lang.reflect.Method;
import java.time.LocalDateTime;
import java.util.ArrayList;
import java.util.HashSet;
import java.util.List;
import java.util.Map;
import java.util.Set;
import java.util.SplittableRandom;

final class GateRaw {
    private static final int SIZE = 250, LIMIT = 20_000;
    private static final LocalDateTime REPLAY_TIME = LocalDateTime.of(2000, 1, 1, 0, 0);
    private static final Method APPEARED = method("buildAppearedSelection", PensionLotteryGeneratorAnalysis.class,
            Integer.class, Random.class);
    private static final Method COLD = method("buildColdMixSelection", PensionLotteryGeneratorAnalysis.class,
            Integer.class, Random.class);
    private static final Method MODEL = method("patternModel", PensionLotteryGeneratorAnalysis.class);
    // Duplicate labels depend only on the six digits and are shared by every replay context.
    private static final String[] duplicateLabels = new String[1_000_000];

    private static Method method(String name, Class<?>... parameters) {
        try {
            Method value = PensionLotteryGeneratorViewModelKt.class.getDeclaredMethod(name, parameters);
            value.setAccessible(true);
            return value;
        } catch (ReflectiveOperationException e) {
            throw new ExceptionInInitializerError(e);
        }
    }

    private static Object invoke(Method method, Object... args) throws Exception {
        try {
            return method.invoke(null, args);
        } catch (InvocationTargetException failure) {
            if (failure.getCause() instanceof Exception cause) throw cause;
            throw failure;
        }
    }

    private static String padded(int value) {
        char[] digits = new char[6];
        for (int i=5; i>=0; i--) {
            digits[i] = (char)('0' + value % 10);
            value /= 10;
        }
        return new String(digits);
    }

    private static int[][] scoreTable(PensionLotteryGeneratorAnalysis analysis) {
        int[][] values = new int[6][10];
        for (int digit=0; digit<10; digit++) {
            var points = PensionLotteryViewModelKt.calculatePensionNumberScores(
                    analysis.getLatestDraws(), String.valueOf((char)('0'+digit)).repeat(6));
            for (int i=0; i<6; i++) values[i][digit] = points.get(i);
        }
        return values;
    }

    private static boolean compatible(String n, String comparison) {
        if (comparison == null) return true;
        if (n.charAt(5) == comparison.charAt(5)) return false;
        int differences = 0;
        for (int i=0; i<6; i++) if (n.charAt(i) != comparison.charAt(i)) differences++;
        return differences >= 3;
    }

    private static boolean accepts(int gate, boolean sameBand, boolean samePattern, int number, long seed) {
        if (gate == 0) return sameBand && samePattern;
        if (gate == 1) return samePattern;
        if (gate == 2) return sameBand;
        if (gate == 3 || (sameBand && samePattern)) return true;
        long hash = seed + (number+1L) * 0x9E3779B97F4A7C15L;
        hash = (hash ^ (hash >>> 30)) * 0xBF58476D1CE4E5B9L;
        hash = (hash ^ (hash >>> 27)) * 0x94D049BB133111EBL;
        hash ^= hash >>> 31;
        return (hash & (sameBand || samePattern ? 1L : 3L)) == 0;
    }

    private static String latinNumber(int[][] block, int slot, SplittableRandom random) {
        char[] number = new char[6];
        for (int position=0; position<6; position++) {
            var column = block[position];
            if (slot == 0) {
                for (int digit=0; digit<10; digit++) column[digit] = digit;
                for (int digit=9; digit>0; digit--) {
                    int other = random.nextInt(digit+1);
                    int temp = column[digit];
                    column[digit] = column[other];
                    column[other] = temp;
                }
            }
            number[position] = (char)('0'+column[slot]);
        }
        return new String(number);
    }

    static StageKernel.Stage create(int gate, int proposal, PensionLotteryGeneratorAnalysis analysis,
            PensionLotteryGenerationType type, String comparison, Set<String> exclusions,
            List<PensionLotteryGeneratedNumber> prior, long seed) throws Exception {
        if (gate < 0 || gate > 4 || proposal < 0 || proposal > 3) throw new IllegalArgumentException("허용되지 않은 원본 생성 규칙");
        if (!analysis.getGenerationSnapshot().getUsesAllGroups() || !analysis.getSoftLastDigit())
            throw new IllegalArgumentException("전조 개별 생성용 연구 설정이 필요합니다.");
        Method builder = type.getPattern() == PensionLotteryNumberPattern.APPEARED ? APPEARED : COLD;
        boolean coldUnavailable = builder == COLD && analysis.getTargetZeroScoreCount() > 0
                && analysis.getZeroScoreDigits().stream().filter(d -> !d.isEmpty()).count() < analysis.getTargetZeroScoreCount();
        if (proposal == 0 && coldUnavailable)
            return new StageKernel.Stage(List.of(), List.of(), null, 0, "COLD_ZERO_CONSTRAINT");
        var model = (LotteryPatternModel) invoke(MODEL, analysis);
        Integer last = comparison == null ? null : Integer.valueOf(comparison.charAt(5)-'0');
        var original = RandomKt.Random(seed);
        var uniform = new SplittableRandom(seed ^ 0x3571008C4A7DE311L);
        var latin = new SplittableRandom(seed ^ 0x26E0279D152A4F17L);
        int[][] block = new int[6][10], points = scoreTable(analysis);
        var seen = new HashSet<String>();
        var raw = new ArrayList<PensionLotteryGeneratedNumber>(SIZE);
        int attempts = 0;
        while (raw.size() < SIZE && attempts < LIMIT) {
            int index = attempts++;
            CandidateSelection built = null;
            String n;
            if (proposal == 0 || (proposal == 3 && index % 2 == 0)) {
                if (coldUnavailable) continue;
                built = (CandidateSelection) invoke(builder, analysis, last, original);
                if (built == null) continue;
                n = built.getWinningNumber();
            } else if (proposal == 2) {
                n = latinNumber(block, index % 10, latin);
            } else {
                n = padded(uniform.nextInt(1_000_000));
            }
            if (exclusions.contains(n) || analysis.getPastWinningNumbers().contains(n) || !compatible(n, comparison) || seen.contains(n)) continue;
            int value = Integer.parseInt(n);
            String label = duplicateLabels[value];
            if (label == null) duplicateLabels[value] = label = PensionLotteryViewModelKt.pensionDuplicateLabel(n);
            boolean pattern = label.equals(analysis.getTargetDuplicateLabel())
                    || (!model.getWeights().isEmpty() && model.admits$app_debug(n));
            int sum = 0;
            for (int i=0; i<6; i++) sum += points[i][n.charAt(i)-'0'];
            String band = PensionLotteryViewModelKt.pensionScoreBandLabel(sum);
            if (!accepts(gate, band.equals(analysis.getTargetScoreBand()), pattern, value, seed)) continue;
            var scores = new ArrayList<Integer>(6);
            for (int i=0; i<6; i++) scores.add(points[i][n.charAt(i)-'0']);
            seen.add(n);
            raw.add(new PensionLotteryGeneratedNumber(type, 1, n, scores, sum, band, label,
                    built == null ? Set.of() : built.getColdPositions(), built == null ? Map.of() : built.getColdPriorityScores(),
                    seed, REPLAY_TIME, analysis.getGenerationSnapshot(), null));
        }
        if (raw.size() != SIZE) return new StageKernel.Stage(List.of(), List.of(), null, attempts, "RAW_UNDER_250");
        return new StageKernel.Stage(List.copyOf(raw), List.of(), null, attempts, "");
    }
}
