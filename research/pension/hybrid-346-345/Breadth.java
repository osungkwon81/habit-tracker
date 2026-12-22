import java.util.*;
import java.time.Instant;
import java.nio.file.*;

final class Breadth {
    // Exploratory coverage only. Do not elect a replacement using evaluation results.
    public static void main(String[] args)throws Exception {
        var locked=Replay.ids();
        var ids=new ArrayList<Integer>();
        for(String line:Files.readAllLines(Path.of("shortlist.txt"))){
            int k=Integer.parseInt(line.split(" ")[0]);
            if(!locked.contains(k)) ids.add(k);
        }
        if(ids.size()!=138 || new HashSet<>(ids).size()!=138)throw new IllegalStateException("Unexpected shortlist");
        var st=ids.stream().map(Hybrid.Strategy::new).toArray(Hybrid.Strategy[]::new);
        Campaign.load(345);
        long start=System.nanoTime();
        System.out.println("Exploratory coverage "+Instant.now());
        var panel=new Confirm.Panel(ids);
        for(int s=0;s<Reference.N;s++){
            int half=s/2%2, offset=Reference.offset(s);
            var banks=new Hybrid.Bank[Hybrid.B];
            for(int m=0;m<st.length;m++){
                var a=st[m]; a.reset();
                if(banks[a.bank]==null) banks[a.bank]=new Hybrid.Bank(a.bank,345,1,offset,0);
                var b=banks[a.bank];
                for(int r=65,i=0;r<=345;r++,i+=4){
                    int j=a.pick(i,b.noise,b.overlap);
                    if(r>=157)panel.record(m,half,r,b.paths[i+j],offset);
                    a.update(b,i,j);
                }
            }
            panel.n[half]++; panel.seeds++;
            if((s+1)%2048==0) System.out.printf("exploratory %d %.1fs%n",s+1,(System.nanoTime()-start)/1e9);
        }
        panel.save("explore");
        Files.writeString(Path.of("explore-time.txt"),(System.nanoTime()-start)/1e9+"\n",StandardOpenOption.CREATE_NEW);
    }
}
