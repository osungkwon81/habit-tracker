package com.habittracker.ui.lotto;

import com.habittracker.data.local.entity.PensionLotteryDrawEntity;
import kotlin.Unit;
import kotlin.jvm.functions.Function2;
import kotlin.random.Random;
import kotlin.random.RandomKt;

import java.io.PrintWriter;
import java.lang.reflect.InvocationTargetException;
import java.lang.reflect.Method;
import java.nio.file.Files;
import java.nio.file.Path;
import java.nio.file.StandardOpenOption;
import java.time.LocalDateTime;
import java.util.*;
import java.util.regex.Pattern;

public class SuffixReplay {
    static final String PIPELINE = "pension-250-50-1-distinct-suffix-v5";
    static final Map<String, Method> METHODS = new HashMap<>();
    static {
        for (Method method : PensionLotteryGeneratorViewModelKt.class.getDeclaredMethods()) {
            if (Set.of("generateCandidate", "buildGeneratorAnalysis", "forIndividualGeneration", "withCandidatePipeline").contains(method.getName())) {
                method.setAccessible(true);
                METHODS.put(method.getName(), method);
            }
        }
    }

    static Object call(String method, Object... args) throws Exception {
        try {
            return METHODS.get(method).invoke(null, args);
        } catch (InvocationTargetException failure) {
            if (failure.getCause() instanceof Exception e) throw e;
            throw failure;
        }
    }

    static String suffix(String n) { return n.substring(4); }
    static List<String> numbers(List<PensionLotteryGeneratedNumber> tickets) {
        return tickets.stream().map(PensionLotteryGeneratedNumber::getWinningNumber).toList();
    }
    static String opposite(List<PensionLotteryGeneratedNumber> prior, PensionLotteryGenerationType type) {
        for (int i = prior.size() - 1; i >= 0; i--) {
            if (prior.get(i).getType() != type) return prior.get(i).getWinningNumber();
        }
        return null;
    }

    static final class Pool {
        List<PensionLotteryGeneratedNumber> shortlist;
        String preferred;
    }

    static Pool create(Object analysis, PensionLotteryGenerationType type,
                       List<PensionLotteryGeneratedNumber> prior, long seed) throws Exception {
        Pool result = new Pool();
        Function2<List<PensionLotteryGeneratedNumber>, List<PensionLotteryGeneratedNumber>, Unit> capture = (raw, ranked) -> {
            if (raw.size() != 250 || ranked.size() != 50) throw new IllegalStateException("후보 수 불일치");
            result.shortlist = List.copyOf(ranked);
            return Unit.INSTANCE;
        };
        var chosen = (PensionLotteryGeneratedNumber) call("generateCandidate", analysis, type, opposite(prior, type),
                null, new HashSet<>(numbers(prior)), prior, 20000, seed, null, null, true, null, null, capture, false);
        if (chosen == null) return null;
        result.preferred = chosen.getWinningNumber();
        return result;
    }

    static PensionLotteryGeneratedNumber select(Object analysis, PensionLotteryGenerationType type,
            List<PensionLotteryGeneratedNumber> prior, Set<String> excluded, Pool pool, long seed) throws Exception {
        return (PensionLotteryGeneratedNumber) call("generateCandidate", analysis, type, opposite(prior, type),
                null, excluded, prior, 20000, seed, null, null, true, pool.shortlist, pool.preferred, null, false);
    }

    static final class Arm {
        final List<PensionLotteryGeneratedNumber> tickets = new ArrayList<>();
        String failure = "";
        int fallbacks;
        void issue(Object analysis, PensionLotteryGenerationType type, Pool pool, long seed, boolean widen) throws Exception {
            if (!failure.isEmpty()) return;
            if (pool == null) { failure = "POOL_" + type.name(); return; }
            Set<String> excluded = new HashSet<>(numbers(tickets));
            var choice = select(analysis, type, tickets, excluded, pool, seed);
            if (choice == null) { failure = "SHORTLIST_" + type.name(); return; }
            Set<String> used = new HashSet<>();
            for (String n : excluded) used.add(suffix(n));
            if (widen && used.contains(suffix(choice.getWinningNumber()))) {
                for (var ticket : pool.shortlist) {
                    if (used.contains(suffix(ticket.getWinningNumber()))) excluded.add(ticket.getWinningNumber());
                }
                var replacement = select(analysis, type, tickets, excluded, pool, seed);
                if (replacement == null) fallbacks++;
                else choice = replacement;
            }
            // App issuance re-stamps the shortlist on each tap. Only relative order affects the selector.
            tickets.add(choice.copy(choice.getType(), choice.getGroupNo(), choice.getWinningNumber(), choice.getDigitScores(),
                    choice.getTotalScore(), choice.getScoreBand(), choice.getDuplicateLabel(), choice.getColdPositions(),
                    choice.getColdPriorityScores(), choice.getGenerationSeed(),
                    LocalDateTime.of(2000, 1, 1, 0, 0).plusSeconds(tickets.size()), choice.getGenerationSnapshot(), null));
        }
    }

    static void write(PrintWriter out, int round, int count, String arm, List<String> tickets, String win, String failure, int fallbacks) {
        Set<String> suffixes = new HashSet<>();
        for (String n : tickets) suffixes.add(suffix(n));
        if (new HashSet<>(tickets).size() != tickets.size()) throw new IllegalStateException("번호 중복");
        boolean complete = tickets.size() == count;
        out.println(String.join("\t", String.valueOf(round), String.valueOf(count), arm, win,
                String.join(",", tickets), complete ? String.valueOf(suffixes.size()) : "",
                complete ? (suffixes.contains(suffix(win)) ? "1" : "0") : "", failure, String.valueOf(fallbacks)));
    }

    public static void main(String[] args) throws Exception {
        TreeMap<Integer,PensionLotteryDrawEntity> draws = new TreeMap<>();
        var row = Pattern.compile("\\s*(\\d+),([1-5]),(\\d{6})\\s*");
        for (String line : Files.readAllLines(Path.of(args[0]))) {
            var match = row.matcher(line);
            if (match.matches()) {
                int r = Integer.parseInt(match.group(1));
                if (draws.put(r, new PensionLotteryDrawEntity(r, Integer.parseInt(match.group(2)),
                        match.group(3), null, null, null, null, null)) != null) throw new IllegalArgumentException("중복 회차 " + r);
            }
        }
        if (draws.firstKey() != 1 || draws.headMap(328, true).size() != 328) throw new IllegalArgumentException("이력 누락");
        try (var out = new PrintWriter(Files.newBufferedWriter(Path.of(args[1]), StandardOpenOption.CREATE_NEW))) {
            out.println("round\tcount\tarm\twinning_number\tnumbers\tdistinct_suffixes\thit\tfailure\tfallbacks");
            for (int round = 157; round <= 328; round++) {
                long base = 0x145B2L + round * 1000003L;
                var history = List.copyOf(draws.headMap(round, false).descendingMap().values());
                Object analysis = call("withCandidatePipeline", call("forIndividualGeneration",
                        call("buildGeneratorAnalysis", history, 3, null, true, true, 1.0)), PIPELINE, true, true);
                Map<PensionLotteryGenerationType, Pool> pools = new EnumMap<>(PensionLotteryGenerationType.class);
                Arm recent = new Arm(), all = new Arm();
                Random control = RandomKt.Random(base ^ 0x51F15EEDL);
                List<String> uniform = new ArrayList<>();
                for (int slot = 1; slot <= 10; slot++) {
                    var type = slot % 2 == 1 ? PensionLotteryGenerationType.APPEARED : PensionLotteryGenerationType.COLD_MIX;
                    if (!pools.containsKey(type) && recent.failure.isEmpty()) {
                        if (!numbers(recent.tickets).equals(numbers(all.tickets))) throw new IllegalStateException("초기 후보 불일치");
                        pools.put(type, create(analysis, type, recent.tickets, base * 32 + slot));
                    }
                    long seed = base * 32 + 16 + slot;
                    recent.issue(analysis, type, pools.get(type), seed, false);
                    all.issue(analysis, type, pools.get(type), seed, true);
                    if (slot <= 4 && !numbers(recent.tickets).equals(numbers(all.tickets))) throw new IllegalStateException("공통 앞 4번호 불일치");
                    String n;
                    do { n = String.format(Locale.ROOT, "%06d", control.nextInt(1000000)); } while (uniform.contains(n));
                    uniform.add(n);
                    if (slot == 5 || slot == 10) {
                        String win = draws.get(round).getWinningNumber();
                        write(out, round, slot, "recent3", numbers(recent.tickets), win, recent.failure, 0);
                        write(out, round, slot, "all", numbers(all.tickets), win, all.failure, all.fallbacks);
                        write(out, round, slot, "uniform", uniform, win, "", 0);
                    }
                }
                if (round % 40 == 0) { out.flush(); System.out.println("완료 회차 " + round); }
            }
            if (out.checkError()) throw new java.io.IOException("결과 기록 실패");
        }
    }
}
