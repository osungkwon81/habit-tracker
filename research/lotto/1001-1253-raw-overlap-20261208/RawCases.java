import com.habittracker.data.lotto.LottoLaboratoryPool;
import java.io.*;
import java.nio.file.*;
import java.util.*;

public class RawCases {
    static final int N=12000;
    static final int[][] choose=new int[46][7];
    static {
        for(int n=0;n<=45;n++) {
            choose[n][0]=1;
            for(int k=1;k<=Math.min(n,6);k++) choose[n][k]=choose[n-1][k-1]+choose[n-1][k];
        }
    }
    static long uniform(SplittableRandom rng) {
        long mask=0;
        while(Long.bitCount(mask)<6) mask|=1L<<rng.nextInt(45);
        return mask;
    }
    static long mix(long x) {
        x=(x^(x>>>30))*0xBF58476D1CE4E5B9L;
        x=(x^(x>>>27))*0x94D049BB133111EBL;
        return x^(x>>>31);
    }
    static int quadCount(long mask, int[] counts, boolean add) {
        int score=0;
        for(long a=mask;a!=0;a&=a-1) {
            int ca=Long.numberOfTrailingZeros(a);
            for(long b=a&(a-1);b!=0;b&=b-1) {
                int cb=ca+choose[Long.numberOfTrailingZeros(b)][2];
                for(long c=b&(b-1);c!=0;c&=c-1) {
                    int cc=cb+choose[Long.numberOfTrailingZeros(c)][3];
                    for(long d=c&(c-1);d!=0;d&=d-1) {
                        int idx=cc+choose[Long.numberOfTrailingZeros(d)][4];
                        score+=counts[idx];
                        if(add) counts[idx]++;
                    }
                }
            }
        }
        return score;
    }
    static List<Long> supplemented(List<Long> shuffled, int keep, long seed, boolean reduce) {
        var pool=new ArrayList<>(shuffled.subList(0,keep));
        var seen=new HashSet<>(pool);
        int[] counts=reduce ? new int[choose[45][4]] : null;
        if(reduce) for(long mask:pool) quadCount(mask,counts,true);
        for(int i=0;pool.size()<N;i++) {
            var rng=new SplittableRandom(mix(seed ^ 0x554E49464F524DL ^ i));
            long best=0;
            int low=Integer.MAX_VALUE;
            for(int valid=0;valid<(reduce?8:1);) {
                long mask=uniform(rng);
                if(seen.contains(mask)) continue;
                valid++;
                int loss=reduce ? quadCount(mask,counts,false) : 0;
                if(loss<low){best=mask;low=loss;}
            }
            if(!seen.add(best)) throw new IllegalStateException();
            pool.add(best);
            if(reduce) quadCount(best,counts,true);
        }
        return pool;
    }
    record Item(long mask,double score) {}
    static List<Long> rank(List<Long> pool,long seed,long[] history,Map<Long,Double> cache) {
        long rankSeed=seed ^ 0x5911D7BB3L ^ (3*0xA8A45D3FL);
        var items=new Item[pool.size()];
        for(int i=0;i<items.length;i++) {
            long m=pool.get(i);
            double value=cache.computeIfAbsent(m, key->{
                int recent=0, middle=0, older=0;
                for(int r=0;r<312;r++) if(Long.bitCount(m&history[r])>=3) {
                    if(r<52) recent++; else if(r<156) middle++; else older++;
                }
                double noise=(mix(m^rankSeed)>>>11)/9007199254740992.0;
                return noise+0.43*recent-0.18*(middle/2.0)+0.12*(older/3.0);
            });
            items[i]=new Item(m,value);
        }
        Arrays.sort(items,Comparator.comparingDouble(Item::score).reversed().thenComparingLong(Item::mask));
        return Arrays.stream(items).map(Item::mask).toList();
    }
    static void select(List<List<Integer>> history,int round,int panel,Path folder) throws Exception {
        if(history.size()!=round-1) throw new IllegalArgumentException();
        long seed=(0x145B2L+round*1000003L) ^ (panel==0?0L:0x37e4ac51L);
        var lab=LottoLaboratoryPool.INSTANCE;
        var base=lab.generate(history,seed);
        var shuffled=new ArrayList<>(base.getRaw().getMasks());
        Collections.shuffle(shuffled,new Random(seed^0x52455441494EL));
        var randomPool=new LinkedHashSet<Long>();
        var control=new SplittableRandom(seed^0x434F4E54524F4CL);
        while(randomPool.size()<N) randomPool.add(uniform(control));
        var arms=List.of(base.getRaw().getMasks(),supplemented(shuffled,9000,seed,false),
            supplemented(shuffled,9000,seed,true),supplemented(shuffled,6000,seed,false),
            supplemented(shuffled,6000,seed,true),List.copyOf(randomPool));
        long[] prior=new long[312];
        for(int r=0;r<312;r++) for(int n:history.get(r)) prior[r]|=1L<<(n-1);
        var cache=new HashMap<Long,Double>();
        try(var out=new DataOutputStream(new BufferedOutputStream(Files.newOutputStream(folder.resolve(panel+"-"+round+".dat"),StandardOpenOption.CREATE_NEW)))) {
            for(int a=0;a<arms.size();a++) {
                var raw=arms.get(a);
                var order=rank(raw,seed,prior,cache);
                if(a==0 && !order.equals(base.getOrder())) throw new IllegalStateException("App rank mismatch "+round);
                var ten=lab.compress(order,seed,Set.of()).getFinal();
                if(raw.size()!=N || new HashSet<>(raw).size()!=N || new HashSet<>(ten).size()!=10 || !raw.containsAll(ten))
                    throw new IllegalStateException("Pool mismatch "+round);
                for(long m:ten) out.writeLong(m);
                for(long m:raw) out.writeLong(m);
            }
        }
    }
    public static void main(String[] args) throws Exception {
        var draws=new ArrayList<List<Integer>>();
        for(String line:Files.readAllLines(Path.of(args[0]))) {
            var row=Arrays.stream(line.split("\\t")).mapToInt(Integer::parseInt).toArray();
            if(row.length!=8 || row[0]!=draws.size()+1 || Arrays.stream(row,1,8).distinct().count()!=7)
                throw new IllegalArgumentException(line);
            draws.add(Arrays.stream(row,1,7).boxed().toList());
        }
        int panel=Integer.parseInt(args[1]);
        for(int round=Integer.parseInt(args[2]);round<=Integer.parseInt(args[3]);round++) {
            var history=new ArrayList<>(draws.subList(0,round-1));
            Collections.reverse(history);
            select(history,round,panel,Path.of(args[4]));
        }
    }
}
