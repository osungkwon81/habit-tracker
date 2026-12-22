import com.habittracker.data.lotto.LottoLaboratoryPool;
import java.io.*;
import java.nio.file.*;
import java.util.*;

public class LabPools {
    public static void main(String[] args) throws IOException {
        var draws = new ArrayList<List<Integer>>();
        for (String line : Files.readAllLines(Path.of(args[0]))) {
            int[] row = Arrays.stream(line.split("\\t")).mapToInt(Integer::parseInt).toArray();
            if (row.length != 8 || row[0] != draws.size() + 1) throw new IllegalArgumentException(line);
            draws.add(Arrays.stream(row, 1, 7).boxed().toList());
        }
        int panel = Integer.parseInt(args[1]);
        for (int round = Integer.parseInt(args[2]); round <= Integer.parseInt(args[3]); round++) {
            var history = new ArrayList<>(draws.subList(0, round - 1));
            Collections.reverse(history);
            long seed = (0x145B2L + round * 1000003L) ^ (panel == 0 ? 0L : 0x37e4ac51L);
            var engine = LottoLaboratoryPool.INSTANCE;
            var pool = engine.generate(history, seed);
            var raw = pool.getRaw().getMasks();
            var ten = engine.compress(pool.getOrder(), seed, Collections.emptySet()).getFinal();
            if (raw.size() != 12000 || new HashSet<>(raw).size() != 12000 ||
                ten.size() != 10 || new HashSet<>(ten).size() != 10 || !raw.containsAll(ten)) throw new IllegalStateException();
            try (var out = new DataOutputStream(new BufferedOutputStream(Files.newOutputStream(
                Path.of(args[4], panel + "-" + round + ".bin"), StandardOpenOption.CREATE_NEW)))) {
                for (long mask : ten) out.writeLong(mask);
                for (long mask : raw) out.writeLong(mask);
            }
        }
    }
}
