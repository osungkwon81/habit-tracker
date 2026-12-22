import com.habittracker.data.lotto.LottoBatchCoverage;
import com.habittracker.data.lotto.LottoFrequencyPoolStudy;
import com.habittracker.data.lotto.LottoNumberGenerator;
import com.habittracker.data.lotto.LotteryPatternModel;
import com.habittracker.data.lotto.MiddleFrequencyGapComparison;
import java.io.BufferedReader;
import java.io.InputStreamReader;
import java.lang.reflect.Method;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.Collections;
import java.util.Comparator;
import java.util.HashMap;
import java.util.HashSet;
import java.util.List;
import java.util.Map;
import java.util.Set;
import java.util.StringJoiner;

/** Reuses the archived Kotlin historical replay's precise, full-pool diversified selection. */
public final class Selection {
    private static final int SIZE = 12000;
    private static final LottoNumberGenerator GENERATOR = LottoNumberGenerator.INSTANCE;
    private final Method buildProfile, neutralize, numberRates, scoreCandidate, totalScore;
    private final Object strategy;
    private final LotteryPatternModel pattern = new LotteryPatternModel();

    private static Method method(Class<?> owner, String name, Class<?>... args) throws ReflectiveOperationException {
        Method m = owner.getDeclaredMethod(name, args);
        m.setAccessible(true);
        return m;
    }

    Selection() throws ReflectiveOperationException {
        Class<?> owner = LottoNumberGenerator.class;
        Class<?> strategyClass = Class.forName(owner.getName() + "$CoverageStrategy");
        strategy = Arrays.stream(strategyClass.getEnumConstants())
                .filter(value -> ((Enum<?>) value).name().equals("DIVERSIFIED")).findFirst().orElseThrow();
        buildProfile = method(owner, "buildTrendProfile", List.class, boolean.class, strategyClass,
                int.class, double.class, LotteryPatternModel.class);
        Class<?> profile = buildProfile.getReturnType();
        neutralize = method(owner, "withNeutralNumberEvidence", profile);
        numberRates = method(profile, "getNumberRates");
        scoreCandidate = method(owner, "scoreCandidate", List.class, profile, List.class, strategyClass, boolean.class);
        totalScore = method(scoreCandidate.getReturnType(), "getTotalScore");
    }

    private static void validatePool(List<Long> games) {
        if (games.size() != SIZE || new HashSet<>(games).size() != SIZE ||
                games.stream().anyMatch(m -> m >>> 45 != 0 || Long.bitCount(m) != 6)) {
            throw new IllegalArgumentException("Expected 12000 distinct six-ball masks");
        }
    }

    private static List<Long> parsePool(String line) {
        if (line == null) throw new IllegalStateException("No replacement pool on stdin");
        List<Long> games = new ArrayList<>(SIZE);
        for (String cell : line.strip().split("\\s+")) games.add(Long.parseLong(cell));
        validatePool(games);
        return games;
    }

    private static String encode(List<Long> games) {
        StringJoiner s = new StringJoiner(" ");
        for (long m : games) s.add(Long.toString(m));
        return s.toString();
    }

    private List<Long> select(List<Long> pool, Object profile, List<Integer> last, Set<Integer> gap,
                              Map<Long, Double> scores) throws ReflectiveOperationException {
        for (long game : pool) {
            if (scores.containsKey(game)) continue;
            List<Integer> numbers = new ArrayList<>(6);
            for (long m = game; m != 0; m &= m - 1) numbers.add(1 + Long.numberOfTrailingZeros(m));
            Object candidate = scoreCandidate.invoke(GENERATOR, numbers, profile, last, strategy, false);
            double score = (double) totalScore.invoke(candidate);
            if (gap != null) score = MiddleFrequencyGapComparison.Companion.lottoScore(score, numbers, gap);
            if (!Double.isFinite(score)) throw new IllegalStateException("Invalid candidate score");
            scores.put(game, score);
        }
        // Java List.sort is stable: ties retain their native candidate slot order.
        List<Long> ordered = new ArrayList<>(pool);
        ordered.sort(Comparator.comparingDouble((Long game) -> scores.get(game)).reversed());
        List<Integer> positions = LottoBatchCoverage.INSTANCE.selectByOverlap(ordered, 20, Set.of(), List.of());
        List<Long> first = new ArrayList<>(5);
        for (int i = 0; i < 5; i++) first.add(ordered.get(positions.get(i)));
        return first;
    }

    @SuppressWarnings("unchecked")
    private void run(Path path, int first, int last) throws Exception {
        if (first < 2 || first > last) throw new IllegalArgumentException("Invalid round range");
        List<List<Integer>> seen = new ArrayList<>(last);
        try (BufferedReader input = Files.newBufferedReader(path);
             BufferedReader replacement = new BufferedReader(new InputStreamReader(System.in, StandardCharsets.UTF_8))) {
            for (int draw = 2; draw <= last; draw++) {
                String line = input.readLine();
                if (line == null) throw new IllegalStateException("Missing preceding draw " + (draw - 1));
                String[] cells = line.split("\t", -1);
                if (cells.length != 8 || Integer.parseInt(cells[0]) != draw - 1) {
                    throw new IllegalArgumentException("Input sequence at " + (draw - 1));
                }
                List<Integer> numbers = new ArrayList<>(6);
                for (int i = 1; i <= 6; i++) numbers.add(Integer.parseInt(cells[i]));
                Collections.sort(numbers);
                LottoBatchCoverage.INSTANCE.mask(numbers);
                seen.add(0, numbers);
                if (draw < first) continue;
                Object profile = buildProfile.invoke(GENERATOR, seen, false, strategy, draw - 1, 32.0, pattern);
                Map<Integer, Double> rates = (Map<Integer, Double>) numberRates.invoke(profile);
                long seed = 0x145B2L + draw * 1_000_003L;
                Map<String, Object> frozen = LottoFrequencyPoolStudy.INSTANCE.freeze(rates, seed);
                List<Long> before = (List<Long>) frozen.get("masks");
                validatePool(before);
                System.out.println(draw);
                System.out.println(encode(before));
                System.out.flush();
                List<Long> after = parsePool(replacement.readLine());
                Object neutral = neutralize.invoke(GENERATOR, profile);
                Set<Integer> gap = MiddleFrequencyGapComparison.Companion.lottoNumbers(seen, draw - 1);
                Map<Long, Double> scores = new HashMap<>();
                List<Long> baseline = select(before, neutral, numbers, gap, scores);
                List<Long> changed = select(after, neutral, numbers, gap, scores);
                System.out.println(draw + " " + encode(baseline) + " " + encode(changed));
                System.out.flush();
            }
        }
    }

    public static void main(String[] args) throws Exception {
        if (args.length != 3) throw new IllegalArgumentException("draws.tsv first last");
        new Selection().run(Path.of(args[0]), Integer.parseInt(args[1]), Integer.parseInt(args[2]));
    }
}
