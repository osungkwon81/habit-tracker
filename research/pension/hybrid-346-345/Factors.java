import java.util.*;
import java.nio.file.*;
import java.time.Instant;

final class Factors {
    // Matched ablation for the locked leader. Preserve the same four offers and miss penalty.
    public static void main(String[] args)throws Exception{
        int key=Replay.ids().get(0);
        long start=System.nanoTime();
        Campaign.load(345);
        var st=new Hybrid.Strategy[]{new Hybrid.Strategy(key),new Hybrid.Strategy(key)};
        if(st[0].policy!=5)throw new IllegalStateException("Designed for miss-penalty strategy");
        var panel=new Confirm.Panel(List.of(-34,-36));
        for(int s=0;s<Reference.N;s++){
            int offset=Reference.offset(s);
            int half=s/2%2;
            var b=new Hybrid.Bank(st[0].bank,345,1,offset,0);
            for(int m=0;m<2;m++){
                var a=st[m]; a.reset();
                for(int r=65,i=0;r<=345;r++,i+=4){
                    if(m==0) Arrays.fill(a.recent,0);
                    else Arrays.fill(a.w,0);
                    int j=a.pick(i,b.noise,b.overlap);
                    if(r>=157) panel.record(m,half,r,b.paths[i+j],offset);
                    a.update(b,i,j);
                }
            }
            panel.n[half]++; panel.seeds++;
        }
        panel.save("factors");
        Files.writeString(Path.of("factors-time.txt"),(System.nanoTime()-start)/1e9+"\n",StandardOpenOption.CREATE_NEW);
        System.out.println("Ablations finished "+Instant.now());
    }
}
