package com.habittracker.ui.lotto;

import com.habittracker.data.local.entity.PensionLotteryDrawEntity;
import org.json.JSONArray;
import org.json.JSONObject;

import java.io.BufferedWriter;
import java.io.BufferedReader;
import java.io.OutputStreamWriter;
import java.lang.reflect.InvocationTargetException;
import java.lang.reflect.Method;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.nio.file.StandardOpenOption;
import java.security.MessageDigest;
import java.time.LocalDateTime;
import java.util.*;
import java.util.zip.GZIPOutputStream;

public final class GateReplay {
    private static final int[] ARMS = java.util.stream.IntStream.concat(
            java.util.stream.IntStream.of(-999),
            java.util.stream.IntStream.rangeClosed(1, 100)).toArray();
    private static final PensionLotteryGenerationType[] TYPES = {PensionLotteryGenerationType.APPEARED, PensionLotteryGenerationType.COLD_MIX};
    private static final Map<String, Method> CONTEXT_HELPERS = new HashMap<>();
    static {
        for (Method m : StageReplay.class.getDeclaredMethods()) {
            if (Set.of("history", "analysis", "frozenConfig", "companions").contains(m.getName())) {
                m.setAccessible(true);
                CONTEXT_HELPERS.put(m.getName(), m);
            }
        }
    }

    @SuppressWarnings("unchecked")
    private static <T> T context(String name, Object... args) throws Exception {
        try {
            return (T) CONTEXT_HELPERS.get(name).invoke(null, args);
        } catch (InvocationTargetException e) {
            if (e.getCause() instanceof Exception cause) throw cause;
            throw e;
        }
    }

    private static final long RAW_SALT = 0x5c00845ca39b9e2dL;
    private static final long SHORT_SALT = 0x79c59a425c46d31eL;
    private static final long ISSUE_SALT = 0x1f8308af95cb54beL;

    private static int rawArm(int arm) { return arm > 0 ? (arm-1) / 5 : -1; }
    private static int downstream(int arm) { return arm > 0 ? (arm-1) % 5 : -1; }

    private static StageKernel.Stage uniformRaw(PensionLotteryGeneratorAnalysis a,
            PensionLotteryGenerationType type, long seed) {
        var random = new SplittableRandom(seed ^ RAW_SALT);
        var seen = new HashSet<Integer>();
        List<PensionLotteryGeneratedNumber> raw = new ArrayList<>(250);
        int attempts = 0;
        while (raw.size() < 250) {
            attempts++;
            int value = random.nextInt(1_000_000);
            if (!seen.add(value)) continue;
            String number = Integer.toString(1_000_000 + value).substring(1);
            raw.add(new PensionLotteryGeneratedNumber(type, 1, number, List.of(), 0, "", "", Set.of(), Map.of(),
                    seed, LocalDateTime.of(2000, 1, 1, 0, 0), a.getGenerationSnapshot(), null));
        }
        return new StageKernel.Stage(List.copyOf(raw), List.of(), null, attempts, "");
    }

    private static List<PensionLotteryGeneratedNumber> uniformShort(List<PensionLotteryGeneratedNumber> raw, long seed) {
        var shuffled = new ArrayList<>(raw);
        var random = new SplittableRandom(seed ^ SHORT_SALT);
        for (int i = 0; i < 50; i++) Collections.swap(shuffled, i, i+random.nextInt(shuffled.size()-i));
        return List.copyOf(shuffled.subList(0, 50));
    }

    private static List<String> strings(JSONArray a) throws Exception {
        var result = new ArrayList<String>(a.length());
        for (int i = 0; i < a.length(); i++) result.add(a.getString(i));
        return result;
    }

    private record Key(int mechanism, PensionLotteryGenerationType type, long seed,
                       String comparison, Set<String> excluded, List<String> companionNumbers) {}

    private record ShortKey(Key rawKey, int compression) {}
    private static final class Cache {
        private final Map<Key, StageKernel.Stage> raw = new HashMap<>();
        private final Map<ShortKey, List<PensionLotteryGeneratedNumber>> shorts = new HashMap<>();
        void clear() { raw.clear(); shorts.clear(); }
    }

    private static List<PensionLotteryGeneratedNumber> eligible(PensionLotteryGeneratorAnalysis a,
            List<PensionLotteryGeneratedNumber> shortlist, String comparison, Set<String> excluded,
            List<PensionLotteryGeneratedNumber> prior, boolean preserveUseRule) throws Exception {
        var config = new JSONObject(a.getGenerationSnapshot().getConfigJson());
        Set<String> banned = new HashSet<>();
        if (SuffixReplay.PIPELINE.equals(config.optString("candidatePipelineId"))) {
            prior.stream().sorted(Comparator.comparing(PensionLotteryGeneratedNumber::getGeneratedAt).reversed())
                    .limit(3).forEach(t -> banned.add(SuffixReplay.suffix(t.getWinningNumber())));
        }
        List<PensionLotteryGeneratedNumber> remaining = new ArrayList<>();
        int[] uses = new int[10];
        if (preserveUseRule && a.getPreferDistinctLastDigits()) {
            for (var t : prior) uses[t.getWinningNumber().charAt(5) - '0']++;
        }
        int minimum = Integer.MAX_VALUE;
        for (var t : shortlist) {
            String n = t.getWinningNumber();
            if (excluded.contains(n) || banned.contains(SuffixReplay.suffix(n))) continue;
            if (comparison != null) {
                if (n.charAt(5) == comparison.charAt(5)) continue;
                int different = 0;
                for (int i = 0; i < 6; i++) if (n.charAt(i) != comparison.charAt(i)) different++;
                if (different < 3) continue;
            }
            int use = uses[n.charAt(5) - '0'];
            if (use < minimum) { remaining.clear(); minimum = use; }
            if (use == minimum) remaining.add(t);
        }
        return remaining;
    }

    private static PensionLotteryGeneratedNumber pick(int arm, PensionLotteryGeneratorAnalysis a,
            List<PensionLotteryGeneratedNumber> shortlist, String comparison, Set<String> excluded,
            List<PensionLotteryGeneratedNumber> prior, List<String> past, long seed) throws Exception {
        if (arm == -999) {
            var unissued = shortlist.stream().filter(n -> !excluded.contains(n.getWinningNumber())).toList();
            if (unissued.isEmpty()) return null;
            return unissued.get(new SplittableRandom(seed ^ ISSUE_SALT).nextInt(unissued.size()));
        }
        var allowed = eligible(a, shortlist, comparison, excluded, prior, true);
        if (allowed.isEmpty()) return null;
        var selected = GateSelect.pick(downstream(arm), allowed, prior, past, seed);
        if (!allowed.contains(selected)) throw new IllegalStateException("최종 선택이 허용 후보에 없습니다.");
        return selected;
    }

    private static StageKernel.Stage stage(int arm, PensionLotteryGeneratorAnalysis a, PensionLotteryGenerationType type,
            String comparison, Set<String> excluded, List<PensionLotteryGeneratedNumber> prior, List<String> past,
            long seed, long finalSeed, Cache cache) throws Exception {
        var key = new Key(rawArm(arm), type, seed, comparison, Set.copyOf(excluded), SuffixReplay.numbers(prior));
        var source = cache.raw.get(key);
        if (source == null) {
            source = arm == -999 ? uniformRaw(a, type, seed)
                    : GateRaw.create(key.mechanism()/4, key.mechanism()%4, a, type, comparison, excluded, prior, seed);
            cache.raw.put(key, source);
        }
        if (!source.failure().isEmpty() || source.raw().size() != 250) return source;
        int compression = downstream(arm);
        var shortKey = new ShortKey(key, compression);
        var shortlist = cache.shorts.get(shortKey);
        if (shortlist == null) {
            shortlist = arm == -999 ? uniformShort(source.raw(), seed)
                    : GateSelect.shortlist(compression, source.raw(), past, seed);
            if (shortlist.isEmpty() && !source.failure().isEmpty()) return source;
            var rawSet = new HashSet<>(SuffixReplay.numbers(source.raw()));
            var shortSet = new HashSet<>(SuffixReplay.numbers(shortlist));
            if (rawSet.size() != 250 || shortlist.size() != 50 || shortSet.size() != 50 || !rawSet.containsAll(shortSet)) {
                throw new IllegalStateException("압축 목록의 개수·포함 관계 불일치 " + arm);
            }
            cache.shorts.put(shortKey, shortlist);
        }
        var selected = pick(arm, a, shortlist, comparison, excluded, prior, past, finalSeed);
        return new StageKernel.Stage(source.raw(), shortlist, selected, source.attempts(), selected == null ? "NO_ELIGIBLE_SHORTLIST" : "");
    }

    private static String hash(List<String> numbers) throws Exception {
        return HexFormat.of().formatHex(MessageDigest.getInstance("SHA-256").digest(String.join(",", numbers).getBytes(StandardCharsets.US_ASCII)));
    }

    private record FullPools(BufferedWriter writer, Set<String> hashes) {
        void save(String digest, List<String> ordered) throws Exception {
            if (hashes.add(digest)) {
                emit(writer, new JSONObject().put("hash", digest).put("numbers", new JSONArray(ordered)));
            }
        }
    }

    private static JSONObject stageJson(StageKernel.Stage s, FullPools full) throws Exception {
        var out = new JSONObject();
        var raw = SuffixReplay.numbers(s.raw());
        var shortlist = SuffixReplay.numbers(s.shortlist());
        int index = 0;
        for (var list : List.of(raw, shortlist)) {
            String field = index++ == 0 ? "raw" : "short";
            var endings = new TreeSet<String>();
            for (String n : list) endings.add(n.substring(3));
            String digest = hash(list);
            full.save(digest, list);
            out.put(field, new JSONArray(endings)).put(field + "_count", list.size()).put(field + "_hash", digest);
        }
        if (s.selected() != null && !shortlist.contains(s.selected().getWinningNumber())) throw new IllegalStateException("선택 번호가 압축에 없습니다.");
        return out.put("selected", s.selected() == null ? JSONObject.NULL : s.selected().getWinningNumber())
                .put("attempts", s.attempts()).put("failure", s.failure());
    }

    private static void emit(BufferedWriter out, JSONObject row) throws Exception {
        out.write(row.toString());
        out.newLine();
    }

    private static void single(JSONObject ctx, PensionLotteryGeneratorAnalysis a, List<String> past, BufferedWriter out,
                               Cache cache, FullPools full, BufferedReader refs) throws Exception {
        referenceRows(refs, out, ctx.getString("id"));
        if (ctx.has("settings")) a = context("frozenConfig", a, ctx.getString("settings"));
        var type = PensionLotteryGenerationType.valueOf(ctx.getString("type"));
        List<PensionLotteryGeneratedNumber> prior = context("companions", ctx, a, type);
        String comparison = ctx.isNull("comparison") ? null : ctx.getString("comparison");
        Set<String> excluded = Set.copyOf(strings(ctx.getJSONArray("exclusions")));
        long seed = Long.parseLong(ctx.getString("seed"));
        for (int arm : ARMS) {
            var s = stage(arm, a, type, comparison, arm == -999 ? Set.of() : excluded, prior, past, seed, seed, cache);
            emit(out, stageJson(s, full).put("id", ctx.getString("id")).put("round", ctx.getInt("round"))
                    .put("type", type.name()).put("segment", ctx.getString("segment")).put("arm", arm));
        }
    }

    private static PensionLotteryGeneratedNumber stamp(PensionLotteryGeneratedNumber n, int index) {
        return n.copy(n.getType(), n.getGroupNo(), n.getWinningNumber(), n.getDigitScores(), n.getTotalScore(), n.getScoreBand(),
                n.getDuplicateLabel(), n.getColdPositions(), n.getColdPriorityScores(), n.getGenerationSeed(),
                LocalDateTime.of(2000, 1, 1, 0, 0).plusSeconds(index), n.getGenerationSnapshot(), null);
    }

    private static void sequence(int round, int arm, int seedIndex, PensionLotteryGeneratorAnalysis a,
            List<String> past, Cache cache, BufferedWriter out, FullPools full) throws Exception {
        long base = 0x145B2L + round * 1000003L + (seedIndex == 0 ? 0L : seedIndex == 1 ? 104729L : 32452843L);
        var pools = new EnumMap<PensionLotteryGenerationType, StageKernel.Stage>(PensionLotteryGenerationType.class);
        List<PensionLotteryGeneratedNumber> issued = new ArrayList<>(10);
        String failure = "";
        for (int slot = 1; slot <= 10; slot++) {
            var type = TYPES[(slot-1) % 2];
            var excluded = Set.copyOf(SuffixReplay.numbers(issued));
            String comparison = SuffixReplay.opposite(issued, type);
            long rawSeed = base * 32 + slot, issueSeed = rawSeed + 16;
            boolean fresh = !pools.containsKey(type);
            if (fresh) {
                var s = stage(arm, a, type, comparison, excluded, issued, past, rawSeed,
                        issueSeed, cache);
                pools.put(type, s);
                if (!s.failure().isEmpty()) { failure = s.failure(); break; }
            }
            var s = pools.get(type);
            var chosen = fresh ? s.selected() : pick(arm, a, s.shortlist(), comparison, excluded, issued, past, issueSeed);
            if (chosen == null) { failure = "SHORTLIST_" + type.name(); break; }
            if (arm != -999 && !eligible(a, s.shortlist(), comparison, excluded, issued, false).contains(chosen))
                throw new IllegalStateException("발급의 압축 목록 또는 유효 조건 불일치 " + round + "/" + arm + "/" + slot);
            issued.add(stamp(chosen, slot));
        }
        var jsonPools = new JSONObject();
        for (var entry : pools.entrySet()) jsonPools.put(entry.getKey().name(), stageJson(entry.getValue(), full));
        emit(out, new JSONObject().put("id", (seedIndex == 0 ? "seq-" : seedIndex == 1 ? "rep-" : "tri-") + round).put("round", round)
                .put("segment", seedIndex == 0 ? "sequence" : seedIndex == 1 ? "replicate" : "third").put("arm", arm).put("pools", jsonPools)
                .put("picks", new JSONArray(SuffixReplay.numbers(issued))).put("failure", failure));
    }

    // The eight controls were frozen before this experiment. Merge their exact archived rows by context.
    private static void referenceRows(BufferedReader refs, BufferedWriter out, String id) throws Exception {
        for (int i = 0; i < 8; i++) {
            String raw = refs.readLine();
            if (raw == null || !id.equals(new JSONObject(raw).getString("id"))) {
                throw new IllegalStateException("기준 기록 ID 불일치 " + id);
            }
            out.write(raw);
            out.newLine();
        }
    }

    public static void main(String[] args) throws Exception {
        if (args.length != 6) throw new IllegalArgumentException("history.tsv contexts.jsonl output.jsonl.gz pools-full.jsonl.gz reference.jsonl reference-pools.jsonl");
        TreeMap<Integer, PensionLotteryDrawEntity> draws = context("history", Path.of(args[0]));
        var grouped = new TreeMap<Integer, List<JSONObject>>();
        Set<String> ids = new HashSet<>();
        for (String line : Files.readAllLines(Path.of(args[1]))) {
            var ctx = new JSONObject(line);
            if (!ids.add(ctx.getString("id"))) throw new IllegalArgumentException("생성 조건 ID 중복");
            grouped.computeIfAbsent(ctx.getInt("round"), k -> new ArrayList<>()).add(ctx);
        }
        if (ids.size() != 400 || grouped.size() != 188 || grouped.firstKey() != 157 || grouped.lastKey() != 344)
            throw new IllegalArgumentException("실기기 및 과거 400건의 입력 조건 필요");
        try (var refs = Files.newBufferedReader(Path.of(args[4]));
             var out = new BufferedWriter(new OutputStreamWriter(new GZIPOutputStream(
                Files.newOutputStream(Path.of(args[2]), StandardOpenOption.CREATE_NEW), 65536), StandardCharsets.UTF_8));
             var fullWriter = new BufferedWriter(new OutputStreamWriter(new GZIPOutputStream(
                Files.newOutputStream(Path.of(args[3]), StandardOpenOption.CREATE_NEW), 65536), StandardCharsets.UTF_8))) {
            var full = new FullPools(fullWriter, new HashSet<>());
            try (var dict = Files.newBufferedReader(Path.of(args[5]))) {
                for (String line; (line = dict.readLine()) != null;) {
                    var item = new JSONObject(line);
                    var values = strings(item.getJSONArray("numbers"));
                    String digest = hash(values);
                    if (!digest.equals(item.getString("hash"))) throw new IllegalStateException("기준 원본 해시 불일치");
                    full.save(digest, values);
                }
            }
            for (var group : grouped.entrySet()) {
                int round = group.getKey();
                var analysisCache = new HashMap<>();
                var stages = new Cache();
                var history = draws.headMap(round, false).values().stream().map(PensionLotteryDrawEntity::getWinningNumber).toList();
                for (var ctx : group.getValue()) {
                    PensionLotteryGeneratorAnalysis a = context("analysis", round, ctx.getDouble("strength"), analysisCache, draws);
                    // Isolate the exact archived configuration and issue chronology for every individual phone event.
                    single(ctx, a, history, out, ctx.has("settings") ? new Cache() : stages, full, refs);
                }
                if (round > 341) continue;
                PensionLotteryGeneratorAnalysis a = context("analysis", round, 1.0, analysisCache, draws);
                for (int seedIndex = 0; seedIndex < 3; seedIndex++) {
                    referenceRows(refs, out, (seedIndex == 0 ? "seq-" : seedIndex == 1 ? "rep-" : "tri-")+round);
                    for (int arm : ARMS) sequence(round, arm, seedIndex, a, history, stages, out, full);
                    stages.clear();
                }
            }
            if (refs.readLine() != null) throw new IllegalStateException("사용되지 않은 기준 기록");
        }
    }
}
