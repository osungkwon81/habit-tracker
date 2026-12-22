import com.habittracker.data.lotto.LottoLaboratoryPool;
import java.io.*;
import java.nio.file.*;
import java.util.*;

public class Followup {
    static int[] grades(List<Long> games,long main,long bonus) {
        int[] counts=new int[5];
        for(long m:games) {
            int h=Long.bitCount(m&main);
            if(h>=3) counts[h==6?0:h==5?((m&bonus)!=0?1:2):h==4?3:4]++;
        }
        return counts;
    }
    public static void main(String[] args) throws Exception {
        Path folder=Path.of(args[0]);
        int p=Integer.parseInt(args[1]),start=Integer.parseInt(args[2]),end=Integer.parseInt(args[3]);
        var draws=new ArrayList<List<Integer>>();
        var bonuses=new ArrayList<Integer>();
        for(String line:Files.readAllLines(folder.resolve("draws.tsv"))) {
            var row=Arrays.stream(line.split("\\t")).mapToInt(Integer::parseInt).toArray();
            if(row[0]!=draws.size()+1 || row.length!=8) throw new IllegalArgumentException();
            draws.add(Arrays.stream(row,1,7).boxed().toList());
            bonuses.add(row[7]);
        }
        try(var out=Files.newBufferedWriter(folder.resolve("extra-"+p+"-"+start+".txt"),StandardOpenOption.CREATE_NEW)) {
            for(int r=start;r<=end;r++) {
                long seed=(0x145B2L+r*1000003L)^(p==0?0x6e6f76656c413031L:0x6e6f76656c423032L);
                var hist=new ArrayList<>(draws.subList(0,r-1));
                Collections.reverse(hist);
                var lab=LottoLaboratoryPool.INSTANCE;
                var base=lab.generate(hist,seed);
                var shuffled=new ArrayList<>(base.getRaw().getMasks());
                Collections.shuffle(shuffled,new Random(seed^0x52455441494EL));
                var changed=RawCases.supplemented(shuffled,6000,seed,true);
                long[] past=new long[312];
                for(int j=0;j<312;j++) for(int n:hist.get(j)) past[j]|=1L<<(n-1);
                var cache=new HashMap<Long,Double>();
                var order=RawCases.rank(changed,seed,past,cache);
                var raws=List.of(base.getRaw().getMasks(),changed);
                var finals=List.of(lab.compress(base.getOrder(),seed,Set.of()).getFinal(),lab.compress(order,seed,Set.of()).getFinal());
                long win=0,bonus=1L<<(bonuses.get(r-1)-1);
                for(int n:draws.get(r-1))win|=1L<<(n-1);
                for(int arm=0;arm<2;arm++) {
                    var raw=raws.get(arm);var ten=finals.get(arm);
                    if(raw.size()!=12000||new HashSet<>(raw).size()!=12000||new HashSet<>(ten).size()!=10||!raw.containsAll(ten))
                        throw new IllegalStateException();
                    out.write(r+" "+p+" "+seed+" "+arm);
                    for(int v:grades(raw,win,bonus))out.write(" "+v);
                    for(int v:grades(ten,win,bonus))out.write(" "+v);
                    for(long m:ten)out.write(" "+m);
                    out.newLine();
                }
            }
        }
    }
}
