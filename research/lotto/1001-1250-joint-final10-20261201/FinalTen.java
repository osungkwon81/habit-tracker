import com.habittracker.data.lotto.LottoBatchCoverage;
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
import java.util.StringTokenizer;

/** Applies the direct-issue diversified selector to externally supplied, ordered pools. */
public final class FinalTen {
    private static final int SIZE = 12000;
    private static final LottoNumberGenerator ENGINE = LottoNumberGenerator.INSTANCE;
    private final LotteryPatternModel model = new LotteryPatternModel();
    private final Object strategy;
    private final Method profile, neutralize, scoreCandidate, totalScore;

    private static Method method(Class<?> cls, String name, Class<?>... types) throws ReflectiveOperationException {
        Method result = cls.getDeclaredMethod(name, types);
        result.setAccessible(true);
        return result;
    }

    private FinalTen() throws ReflectiveOperationException {
        Class<?> cls = LottoNumberGenerator.class;
        Class<?> strategyType = Class.forName(cls.getName() + "$CoverageStrategy");
        strategy = Arrays.stream(strategyType.getEnumConstants())
                .filter(s -> ((Enum<?>) s).name().equals("DIVERSIFIED")).findFirst().orElseThrow();
        profile = method(cls, "buildTrendProfile", List.class, boolean.class, strategyType,
                int.class, double.class, LotteryPatternModel.class);
        Class<?> profileType = profile.getReturnType();
        neutralize = method(cls, "withNeutralNumberEvidence", profileType);
        scoreCandidate = method(cls, "scoreCandidate", List.class, profileType, List.class, strategyType, boolean.class);
        totalScore = method(scoreCandidate.getReturnType(), "getTotalScore");
    }

    private static List<Long> readPool(BufferedReader requests, int draw) throws Exception {
        String line = requests.readLine();
        if (line == null) throw new IllegalArgumentException("Missing pool at draw " + draw);
        StringTokenizer tokens = new StringTokenizer(line);
        List<Long> ordered = new ArrayList<>(SIZE);
        Set<Long> seen = new HashSet<>(SIZE * 2);
        while (tokens.hasMoreTokens()) {
            long mask = Long.parseLong(tokens.nextToken());
            if (mask >>> 45 != 0 || Long.bitCount(mask) != 6 || !seen.add(mask)) {
                throw new IllegalArgumentException("Invalid six-number mask or duplicate at draw " + draw);
            }
            ordered.add(mask);
        }
        if (ordered.size() != SIZE) throw new IllegalArgumentException("Wrong pool size at draw " + draw);
        return ordered;
    }

    private String select(List<Long> pool, Object neutral, List<Integer> last, Set<Integer> gap,
                          Map<Long, Double> cache) throws ReflectiveOperationException {
        for (long game : pool) {
            if (cache.containsKey(game)) continue;
            List<Integer> numbers = new ArrayList<>(6);
            for (long bits = game; bits != 0; bits &= bits - 1) numbers.add(1 + Long.numberOfTrailingZeros(bits));
            Object candidate = scoreCandidate.invoke(ENGINE, numbers, neutral, last, strategy, false);
            double score = (double) totalScore.invoke(candidate);
            if (gap != null) score = MiddleFrequencyGapComparison.Companion.lottoScore(score, numbers, gap);
            if (!Double.isFinite(score)) throw new IllegalStateException("Invalid candidate score");
            cache.put(game, score);
        }
        // Stable ranking preserves the supplied candidate order when scores tie.
        pool.sort(Comparator.comparingDouble((Long game) -> cache.get(game)).reversed());
        List<Integer> selected = LottoBatchCoverage.INSTANCE.selectByOverlap(pool, 20, Set.of(), List.of());
        if (selected.size() != 20) throw new IllegalStateException("Incomplete portfolio");
        StringJoiner output = new StringJoiner(" ");
        for (int i = 0; i < 10; i++) output.add(Long.toString(pool.get(selected.get(i))));
        return output.toString();
    }

    private void run(Path file, int first, int last, int requestsPerRound) throws Exception {
        if (first < 2 || first > last || requestsPerRound < 1) throw new IllegalArgumentException("Invalid replay scope");
        List<List<Integer>> seen = new ArrayList<>(last);
        try (BufferedReader draws = Files.newBufferedReader(file);
             BufferedReader requests = new BufferedReader(new InputStreamReader(System.in, StandardCharsets.UTF_8))) {
            System.out.println("READY");
            System.out.flush();
            for (int round = 2; round <= last; round++) {
                String line = draws.readLine();
                if (line == null) throw new IllegalArgumentException("Missing preceding draw " + (round - 1));
                String[] cells = line.split("\t", -1);
                if (cells.length != 8 || Integer.parseInt(cells[0]) != round - 1) {
                    throw new IllegalArgumentException("Draw sequence at " + (round - 1));
                }
                List<Integer> numbers = new ArrayList<>(6);
                for (int i = 1; i <= 6; i++) numbers.add(Integer.parseInt(cells[i]));
                Collections.sort(numbers);
                LottoBatchCoverage.INSTANCE.mask(numbers);
                seen.add(0, numbers);
                if (round < first) continue;
                Object neutral = neutralize.invoke(ENGINE,
                        profile.invoke(ENGINE, seen, false, strategy, round - 1, 32.0, model));
                Set<Integer> gap = MiddleFrequencyGapComparison.Companion.lottoNumbers(seen, round - 1);
                Map<Long, Double> cache = new HashMap<>();
                Set<String> cases = new HashSet<>();
                for (int i = 0; i < requestsPerRound; i++) {
                    String header = requests.readLine();
                    if (header == null) throw new IllegalArgumentException("Missing case at draw " + round);
                    String[] fields = header.strip().split("\\s+");
                    if (fields.length != 2 || Integer.parseInt(fields[0]) != round || !cases.add(fields[1])) {
                        throw new IllegalArgumentException("Unexpected case header " + header);
                    }
                    String result = select(readPool(requests, round), neutral, numbers, gap, cache);
                    System.out.println(round + " " + fields[1] + " " + result);
                    System.out.flush();
                }
            }
        }
    }

    public static void main(String[] args) throws Exception {
        if (args.length < 3 || args.length > 4) throw new IllegalArgumentException("draws.tsv first last [cases per round]");
        new FinalTen().run(Path.of(args[0]), Integer.parseInt(args[1]), Integer.parseInt(args[2]),
                args.length == 4 ? Integer.parseInt(args[3]) : 5);
    }
}
