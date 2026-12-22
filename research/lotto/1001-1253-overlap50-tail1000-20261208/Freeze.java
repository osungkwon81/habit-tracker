import com.habittracker.data.lotto.LottoLaboratoryPool;
import java.nio.file.*;
import java.io.*;
import java.util.*;

public class Freeze {
    static final long[] SALTS={0,0x37e4ac51L,0x6e6f76656c413031L,0x6e6f76656c423032L,0x5441494C41303031L,0x5441494C42303032L};
    public static void main(String[] args) throws Exception {
        Path work=Path.of(args[0]);
        int p=Integer.parseInt(args[1]),first=Integer.parseInt(args[2]),last=Integer.parseInt(args[3]);
        var draws=new ArrayList<List<Integer>>();
        for(String line:Files.readAllLines(work.resolve("draws.tsv"))) {
            int[] v=Arrays.stream(line.split("\\t")).mapToInt(Integer::parseInt).toArray();
            if(v.length!=8 || v[0]!=draws.size()+1 || Arrays.stream(v,1,8).distinct().count()!=7) throw new IllegalArgumentException();
            draws.add(Arrays.stream(v,1,7).boxed().toList());
        }
        for(int r=first;r<=last;r++) {
            long seed=(0x145B2L+r*1000003L)^SALTS[p];
            var history=new ArrayList<>(draws.subList(0,r-1));
            Collections.reverse(history);
            var engine=LottoLaboratoryPool.INSTANCE;
            var base=engine.generate(history,seed);
            var shuffled=new ArrayList<>(base.getRaw().getMasks());
            Collections.shuffle(shuffled,new Random(seed^0x52455441494EL));
            var raw=RawCases.supplemented(shuffled,6000,seed,true);
            long[] past=new long[312];
            for(int j=0;j<312;j++) for(int n:history.get(j))past[j]|=1L<<(n-1);
            var order=RawCases.rank(raw,seed,past,new HashMap<>());
            var compress=engine.compress(order,seed,Set.of());
            if(order.size()!=12000 || new HashSet<>(order).size()!=12000)throw new IllegalStateException();
            var positions=new HashMap<Long,Integer>();
            for(int i=0;i<order.size();i++)positions.put(order.get(i),i);
            try(var out=new DataOutputStream(new BufferedOutputStream(Files.newOutputStream(work.resolve(p+"-"+r+".bin"),StandardOpenOption.CREATE_NEW)))) {
                out.writeLong(seed);
                for(long mask:order)out.writeLong(mask);
                for(var stage:List.of(compress.getInitial(),compress.getMiddle(),compress.getFinal()))
                    for(long mask:stage)out.writeShort(positions.get(mask));
            }
        }
    }
}
