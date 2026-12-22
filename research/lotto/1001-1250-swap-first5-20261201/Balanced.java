import com.habittracker.data.lotto.LottoBatchCoverage;
import com.habittracker.data.lotto.LottoNumberGenerator;
import com.habittracker.data.lotto.LotteryPatternModel;
import com.habittracker.data.lotto.MiddleFrequencyGapComparison;
import java.io.BufferedReader;
import java.lang.reflect.Method;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.Collections;
import java.util.Comparator;
import java.util.HashSet;
import java.util.List;
import java.util.Set;
import java.util.StringJoiner;
import kotlin.collections.CollectionsKt;
import kotlin.random.Random;
import kotlin.random.RandomKt;

/** Compare two shortlists from one archived Kotlin balanced pool with identical direct-issue selection. */
public final class Balanced {
    private static final LottoNumberGenerator ENGINE = LottoNumberGenerator.INSTANCE;
    private final LotteryPatternModel pattern = new LotteryPatternModel();
    private final Object balanced;
    private final Method profile, generate, score, total;

    private record Game(long mask, double score) {}

    private static Method method(Class<?> cls, String name, Class<?>... arguments) throws ReflectiveOperationException {
        Method m = cls.getDeclaredMethod(name, arguments);
        m.setAccessible(true);
        return m;
    }

    Balanced() throws ReflectiveOperationException {
        Class<?> cls = LottoNumberGenerator.class;
        Class<?> strategy = Class.forName(cls.getName() + "$CoverageStrategy");
        balanced = Arrays.stream(strategy.getEnumConstants()).filter(v -> ((Enum<?>) v).name().equals("BALANCED"))
                .findFirst().orElseThrow();
        profile = method(cls, "buildTrendProfile", List.class, boolean.class, strategy, int.class,
                double.class, LotteryPatternModel.class);
        generate = method(cls, "generateRandomCombination", Random.class);
        score = method(cls, "scoreCandidate", List.class, profile.getReturnType(), List.class, strategy, boolean.class);
        total = method(score.getReturnType(), "getTotalScore");
    }

    @SuppressWarnings("unchecked")
    private List<Long> ranked(List<List<Integer>> history, int through, long seed) throws ReflectiveOperationException {
        Object p = profile.invoke(ENGINE, history, false, balanced, through, 32.0, pattern);
        Set<Integer> gap = MiddleFrequencyGapComparison.Companion.lottoNumbers(history, through);
        Random random = RandomKt.Random(seed);
        List<Game> pool = new ArrayList<>(12000);
        Set<Long> seen = new HashSet<>();
        while (pool.size() < 12000) {
            List<Integer> numbers = (List<Integer>) generate.invoke(ENGINE, random);
            long mask = LottoBatchCoverage.INSTANCE.mask(numbers);
            if (!seen.add(mask)) continue;
            Object candidate = score.invoke(ENGINE, numbers, p, history.get(0), balanced, false);
            double value = (double) total.invoke(candidate);
            if (gap != null) value = MiddleFrequencyGapComparison.Companion.lottoScore(value, numbers, gap);
            if (!Double.isFinite(value)) throw new IllegalStateException("Invalid candidate score");
            pool.add(new Game(mask, value));
        }
        pool.sort(Comparator.comparingDouble(Game::score).reversed());
        return pool.stream().map(Game::mask).toList();
    }

    private static List<Long> stratified(List<Long> ranked, long seed) {
        Random random = RandomKt.Random(seed ^ 0x53545241L);
        Set<Long> chosen = new HashSet<>();
        for (int i = 0; i < ranked.size(); i += 3000) {
            List<Long> bag = CollectionsKt.shuffled(ranked.subList(i, i + 3000), random);
            chosen.addAll(bag.subList(0, 65));
        }
        if (chosen.size() != 260) throw new IllegalStateException("Unexpected shortlist size");
        return ranked.stream().filter(chosen::contains).toList();
    }

    private static String firstFive(List<Long> shortlist) {
        List<Integer> indices = LottoBatchCoverage.INSTANCE.selectByOverlap(shortlist, 20, Set.of(), List.of());
        StringJoiner output = new StringJoiner(" ");
        for (int i = 0; i < 5; ++i) output.add(shortlist.get(indices.get(i)).toString());
        return output.toString();
    }

    private void run(Path path, int first, int last) throws Exception {
        if (first < 2 || last < first) throw new IllegalArgumentException("Invalid round range");
        List<List<Integer>> history = new ArrayList<>();
        try (BufferedReader input = Files.newBufferedReader(path)) {
            for (int r = 2; r <= last; r++) {
                String line = input.readLine();
                if (line == null) throw new IllegalStateException("Missing preceding draw " + (r - 1));
                String[] cells = line.split("\t", -1);
                if (cells.length != 8 || Integer.parseInt(cells[0]) != r - 1) throw new IllegalArgumentException("Draw order");
                List<Integer> numbers = new ArrayList<>(6);
                for (int i = 1; i <= 6; i++) numbers.add(Integer.parseInt(cells[i]));
                Collections.sort(numbers);
                LottoBatchCoverage.INSTANCE.mask(numbers);
                history.add(0, numbers);
                if (r < first) continue;
                long seed = 0x145B2L + r * 1_000_003L;
                List<Long> ranked = ranked(history, r - 1, seed);
                System.out.println(r + " " + firstFive(ranked.subList(0, 260)) + " " + firstFive(stratified(ranked, seed)));
                System.out.flush();
            }
        }
    }

    public static void main(String[] args) throws Exception {
        if (args.length != 3) throw new IllegalArgumentException("draws.tsv first last");
        new Balanced().run(Path.of(args[0]), Integer.parseInt(args[1]), Integer.parseInt(args[2]));
    }
}
