package com.habittracker.ui.lotto;

import com.habittracker.data.local.entity.PensionLotteryDrawEntity;
import java.io.*;
import java.lang.reflect.Method;
import java.nio.file.*;
import java.util.*;
import java.util.function.IntUnaryOperator;
import java.util.zip.GZIPOutputStream;

public final class PortfolioReplay {
    private static final int RAW = 250, SHORT = 50;
    private static final long SHORT_SALT = 0x10AF14B51D7180B3L, PICK_SALT = 0x6229D44E034A208FL;
    private static final PensionLotteryGenerationType[] TYPES = {
        PensionLotteryGenerationType.APPEARED, PensionLotteryGenerationType.COLD_MIX
    };
    private static final int[] PLACE = {100000,10000,1000,100,10,1};
    private static final int[][] RECENT_DIGITS = new int[6][10];
    private static final int[][] OLDER_DIGITS = new int[6][10];
    private static final int[][][] ADJACENT = new int[5][10][10];
    private static final int[] RECENT_END = new int[1000];
    private static int[] history;
    private static Set<Integer> past;
    private static final int[] nearestCache = new int[1_000_000];

    private static int digit(int n, int p) { return n / PLACE[p] % 10; }
    private static String number(int n) { return Integer.toString(1_000_000+n).substring(1); }
    private static int different(int a, int b) {
        int count = 0;
        for (int i=0; i<6; i++, a/=10, b/=10) if (a%10 != b%10) count++;
        return count;
    }
    private static boolean compatible(int n, int opposite) {
        return opposite < 0 || n%10 != opposite%10 && different(n,opposite) >= 3;
    }
    private static boolean contains(int[] numbers, int length, int n) {
        for (int i=0; i<length; i++) if (numbers[i] == n) return true;
        return false;
    }
    private static int sample(int[] weights, SplittableRandom random) {
        int cursor = random.nextInt(Arrays.stream(weights).sum());
        for (int i=0; i<weights.length; i++) {
            cursor -= weights[i];
            if (cursor < 0) return i;
        }
        throw new IllegalStateException();
    }
    private static void prepare(int[] draws) {
        history = draws;
        past = new HashSet<>();
        for (var row : RECENT_DIGITS) Arrays.fill(row,0);
        for (var row : OLDER_DIGITS) Arrays.fill(row,0);
        for (var pair : ADJACENT) for (var row : pair) Arrays.fill(row,0);
        Arrays.fill(RECENT_END,0);
        Arrays.fill(nearestCache,-1);
        for (int i=0; i<draws.length; i++) {
            int n = draws[i], age = draws.length-i;
            past.add(n);
            if (age <= 26) RECENT_END[n%1000]++;
            if (age > 156) continue;
            int[][] counts = age <= 16 ? RECENT_DIGITS : OLDER_DIGITS;
            for (int p=0; p<6; p++) counts[p][digit(n,p)]++;
            for (int p=0; p<5; p++) ADJACENT[p][digit(n,p)][digit(n,p+1)]++;
        }
    }
    private static int pastExample(SplittableRandom random) {
        return history[history.length-1-random.nextInt(156)];
    }
    private static int checksum(int n) {
        return Arrays.stream(PLACE).map(p -> n/p%10).sum()%10;
    }
    private static int force(int n, int rule, int stratum, int offset) {
        return switch (rule) {
            case 1 -> n/100*100 + stratum;
            case 2 -> (stratum*2 + offset/3)*10000 + n/100%100*100 + (stratum*37 + offset)%100;
            case 3 -> stratum/10*100000 + n/10%10000*10 + stratum%10;
            case 4 -> n/10*10 + Math.floorMod(stratum-checksum(n/10*10),10);
            default -> n;
        };
    }
    private static int proposal(int rule, SplittableRandom random) {
        if (rule == 5) {
            int n = 0;
            int[] weights = new int[10];
            for (int p=0; p<6; p++) {
                for (int d=0; d<10; d++)
                    weights[d] = 24 + Math.min(RECENT_DIGITS[p][d]*8, OLDER_DIGITS[p][d]);
                n = n*10 + sample(weights,random);
            }
            return n;
        }
        if (rule == 6) {
            int previous = random.nextInt(10), n = previous;
            for (int p=0; p<5; p++) {
                int d = random.nextBoolean() ? random.nextInt(10) :
                    sample(Arrays.stream(ADJACENT[p][previous]).map(c -> c+4).toArray(),random);
                n = n*10+d;
                previous = d;
            }
            return n;
        }
        if (rule == 7 || rule == 8) {
            int n = pastExample(random);
            if (rule == 7) n = n/1000*1000 + pastExample(random)%1000;
            int changed = 0;
            int replacements = rule == 7 ? 1 : 3;
            for (int k=0; k<replacements; k++) {
                int p;
                do p = random.nextInt(6); while ((changed & (1<<p)) != 0);
                changed |= 1<<p;
                n += (1+random.nextInt(9)+digit(n,p))%10*PLACE[p] - digit(n,p)*PLACE[p];
            }
            return n;
        }
        if (rule == 9) {
            int n = 0, uniform = random.nextInt(3);
            for (int p = 0; p<3; p++) {
                int donor = p == uniform ? random.nextInt(1_000_000) : pastExample(random);
                n += digit(donor,p)*PLACE[p] + digit(donor,5-p)*PLACE[5-p];
            }
            return n;
        }
        return random.nextInt(1_000_000);
    }

    private record Generated(int[] numbers, int attempts) {}
    private static Generated generate(int rule, PensionLotteryGeneratorAnalysis a, int type,
            int[] issued, int count, long seed) throws Exception {
        int opposite = count>0 ? issued[count-1] : -1;
        if (rule == 0) {
            Set<String> excluded = new HashSet<>();
            for (int i=0; i<count; i++) excluded.add(number(issued[i]));
            var stage = GateRaw.create(1,3,a,TYPES[type],opposite<0?null:number(opposite),excluded,List.of(),seed);
            return new Generated(stage.raw().stream().mapToInt(n -> Integer.parseInt(n.getWinningNumber())).toArray(),stage.attempts());
        }
        var random = new SplittableRandom(seed ^ 0x3D64A790237175EAL);
        int[] result = new int[RAW];
        Set<Integer> used = new HashSet<>();
        int strata = switch (rule) {case 1,3 -> 100; case 2 -> 50; case 4 -> 10; default -> 1;};
        var order = new ArrayList<Integer>();
        for (int i=0; i<strata; i++) {
            int last = switch (rule) {case 1,3 -> i%10; case 2 -> (i*37+type*3)%10; default -> -1;};
            if (opposite < 0 || last != opposite%10) order.add(i);
        }
        Collections.shuffle(order, new Random(seed ^ SHORT_SALT));
        int size = 0, attempts = 0;
        while (size<RAW && attempts<20000) {
            int stratum = order.get(size % order.size());
            int n = force(proposal(rule,random),rule,stratum,type*3);
            attempts++;
            if (!compatible(n,opposite) || past.contains(n) || contains(issued,count,n) || !used.add(n)) continue;
            result[size++] = n;
        }
        return new Generated(Arrays.copyOf(result,size),attempts);
    }
    private static List<Integer> shuffled(int[] raw,long seed) {
        var order = new ArrayList<Integer>(RAW);
        for (var n:raw) order.add(n);
        Collections.shuffle(order,new Random(seed ^ SHORT_SALT));
        return order;
    }
    private static int maxMultiplicity(int n) {
        int[] counts = new int[10];
        int max = 0;
        for (int p=0; p<6;p++,n/=10) max = Math.max(max,++counts[n%10]);
        return max;
    }
    private static int nearest(int n) {
        if (nearestCache[n] >= 0) return nearestCache[n];
        int gap = 6;
        for (int i = history.length-26; i<history.length; i++) gap = Math.min(gap,different(n,history[i]));
        return nearestCache[n] = gap;
    }
    private static int[] compress(int[] raw,int rule,long seed) {
        var order = shuffled(raw,seed);
        if (rule == 0) {
            Set<Integer> endings = new HashSet<>();
            var originals = List.copyOf(order);
            order.clear();
            for (int n : originals) if (endings.add(n%1000)) order.add(n);
            if (order.size()<SHORT) {
                var unique = new HashSet<>(order);
                for (int n : originals) if (!unique.contains(n)) order.add(n);
            }
        } else if (rule == 2) {
            boolean[] fronts = new boolean[1000], ends = new boolean[1000];
            var diverse = new ArrayList<Integer>(RAW);
            var held = new ArrayList<Integer>(RAW);
            for (int n : order) {
                if (!fronts[n/1000] && !ends[n%1000]) {
                    diverse.add(n);
                    fronts[n/1000] = ends[n%1000] = true;
                } else held.add(n);
            }
            diverse.addAll(held);
            order = diverse;
        } else if (rule == 1 || rule == 3 || rule == 4) {
            IntUnaryOperator key = rule == 1 ? n -> n%10 : rule == 3 ? PortfolioReplay::maxMultiplicity : PortfolioReplay::nearest;
            var buckets = new LinkedHashMap<Integer,ArrayDeque<Integer>>();
            for (int n : order) buckets.computeIfAbsent(key.applyAsInt(n), k -> new ArrayDeque<>()).add(n);
            order.clear();
            while (order.size()<SHORT) for (var bucket : buckets.values()) {
                int block = rule == 3 ? 5 : 1;
                while (block-- > 0 && !bucket.isEmpty()) order.add(bucket.removeFirst());
            }
        }
        return order.subList(0,SHORT).stream().mapToInt(Integer::intValue).toArray();
    }

    private static int pick(int[] shortList,int[] other,int[] issued,int count,int rule,long seed) {
        var eligible = new int[SHORT];
        int[] uses = new int[10];
        for (int i=0;i<count;i++) uses[issued[i]%10]++;
        int size = 0, min = Integer.MAX_VALUE;
        for (int n : shortList) {
            if (!compatible(n,count==0?-1:issued[count-1]) || contains(issued,count,n)) continue;
            boolean blocked = false;
            for (int i=Math.max(0,count-3);i<count;i++) if (n%100==issued[i]%100) blocked = true;
            if (blocked || uses[n%10]>min) continue;
            if (uses[n%10]<min) { min=uses[n%10]; size=0; }
            eligible[size++]=n;
        }
        if (size==0) return -1;
        var random = new Random(seed ^ PICK_SALT);
        if (rule == 5 && count>0) {
            int best=-1, keep=0;
            for (int i=0;i<size;i++) {
                int n=eligible[i], gap=6;
                for (int j=0;j<count;j++) gap=Math.min(gap,different(n,issued[j]));
                if (gap>best) { best=gap; keep=0; }
                if (best==gap) eligible[keep++]=n;
            }
            size=keep;
        }
        if (rule == 7) {
            var ends = new LinkedHashMap<Integer, List<Integer>>();
            for (int i=0;i<size;i++) ends.computeIfAbsent(eligible[i]%1000,k -> new ArrayList<>()).add(eligible[i]);
            var group = new ArrayList<>(ends.values()).get(random.nextInt(ends.size()));
            return group.get(random.nextInt(group.size()));
        }
        if (rule == 6 || rule == 8 || rule == 9) {
            int[] weights = new int[size];
            int total=0;
            for (int i=0;i<size;i++) {
                int n = eligible[i], overlaps=0;
                if (rule == 6) overlaps=RECENT_END[n%1000];
                if (rule == 8 && other!=null) for (int previous:other) if (previous%1000==n%1000) overlaps++;
                if (rule == 9) for (int j=Math.max(0,count-4);j<count;j++)
                    if (issued[j]/1000==n/1000 || issued[j]%1000==n%1000) overlaps++;
                weights[i]=12/(1+Math.min(overlaps,3));
                total+=weights[i];
            }
            int draw=random.nextInt(total);
            for (int i=0;i<size;i++) {
                draw-=weights[i];
                if (draw<0) return eligible[i];
            }
        }
        return eligible[random.nextInt(size)];
    }
    private static void write(DataOutputStream out,int[] numbers) throws IOException {
        if (numbers == null) { out.writeShort(0); return; }
        out.writeShort(numbers.length);
        for (int n:numbers) {
            out.writeByte(n >>> 16);
            out.writeShort(n & 65535);
        }
    }

    private static void replay(DataOutputStream out,PensionLotteryGeneratorAnalysis a,int round) throws Exception {
        for (int seedIndex=-1;seedIndex<3;seedIndex++) {
            long base = 0x145B2L + round*1000003L + (seedIndex<=0?0:seedIndex==1?104729L:32452843L);
            var first = new Generated[10][2];
            for (int arm=0;arm<=100;arm++) {
                int rawRule = arm==0?0:(arm-1)/10;
                int downstream = arm==0?-1:(arm-1)%10;
                for (int solo=0;solo<(seedIndex<0?2:1);solo++) {
                    int[] issued = new int[10];
                    int[][] shortlists = new int[2][];
                    int games = 0;
                    out.writeShort(round);
                    out.writeByte(seedIndex<0?3+solo:seedIndex);
                    out.writeByte(arm);
                    for (int slot=0;slot<(seedIndex<0?1:10);slot++) {
                        int type=seedIndex<0?solo:slot%2;
                        long rawSeed=base*32+(seedIndex<0?solo:slot)+1;
                        if (shortlists[type]==null) {
                            Generated source;
                            if (slot==0) {
                                if (first[rawRule][type]==null) first[rawRule][type]=generate(rawRule,a,type,issued,0,rawSeed);
                                source=first[rawRule][type];
                            } else source=generate(rawRule,a,type,issued,games,rawSeed);
                            out.writeShort(source.attempts());
                            write(out,source.numbers());
                            if (source.numbers().length<RAW) {
                                write(out,null);
                                if (seedIndex>=0 && slot==0) {out.writeShort(0);write(out,null);write(out,null);}
                                break;
                            }
                            shortlists[type]=compress(source.numbers(),downstream,rawSeed);
                            write(out,shortlists[type]);
                        }
                        int n=pick(shortlists[type],shortlists[1-type],issued,games,downstream,seedIndex<0?rawSeed:rawSeed+16);
                        if (n<0) {
                            if (seedIndex>=0 && slot==0) {out.writeShort(0);write(out,null);write(out,null);}
                            break;
                        }
                        issued[games++]=n;
                    }
                    write(out,Arrays.copyOf(issued,games));
                }
            }
        }
    }

    public static void main(String[] args) throws Exception {
        Method load = StageReplay.class.getDeclaredMethod("history",Path.class);
        load.setAccessible(true);
        @SuppressWarnings("unchecked")
        var draws = (TreeMap<Integer,PensionLotteryDrawEntity>) load.invoke(null,Path.of(args[0]));
        Method analysis = StageReplay.class.getDeclaredMethod("analysis",int.class,double.class,Map.class,TreeMap.class);
        analysis.setAccessible(true);
        try (var out = new DataOutputStream(new GZIPOutputStream(Files.newOutputStream(Path.of(args[1]),StandardOpenOption.CREATE_NEW),262144))) {
            for (int round=157;round<=341;round++) {
                var before = draws.headMap(round,false);
                prepare(before.values().stream().mapToInt(draw -> Integer.parseInt(draw.getWinningNumber())).toArray());
                var settings = (PensionLotteryGeneratorAnalysis) analysis.invoke(null,round,1.0,new HashMap<>(),draws);
                replay(out,settings,round);
                if ((round-156)%25==0) System.out.println("고정한 마지막 회차 " + round);
            }
        }
    }
}
