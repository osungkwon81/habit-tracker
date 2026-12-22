import java.util.*;
import java.time.Instant;
import java.nio.file.*;

final class Replay {
    static class Trial extends Confirm.Panel {
        final Hybrid.Strategy[] strategies;
        final long[][][] trades;
        final long[][] perSeed;
        Trial(List<Integer> ids) {
            super(ids);
            strategies=ids.stream().map(Hybrid.Strategy::new).toArray(Hybrid.Strategy[]::new);
            trades=new long[keys.size()][346][13];
            perSeed=new long[keys.size()][10];
        }
        void play(int offset) {
            int half=seeds/2%2;
            var banks=new Hybrid.Bank[Hybrid.B];
            for(int m=0;m<strategies.length;m++) {
                Hybrid.Strategy st=strategies[m];
                st.reset();
                int a=st.bank;
                if(banks[a]==null) banks[a]=new Hybrid.Bank(a,345,1,offset,0);
                var b=banks[a];
                int diff=0,total=0,six=0;
                int[] parts=new int[3], sets=new int[3];
                for(int r=65,i=0;r<=345;r++,i+=4) {
                    int j=st.pick(i,b.noise,b.overlap);
                    int k=i+j;
                    if(r>=157) {
                        record(m,half,r,b.paths[k],offset);
                        var t=trades[m][r];
                        t[j]++;
                        if(!Arrays.equals(b.paths[k],b.paths[i])) t[4]++;
                        if(b.any[k]>b.any[i]) t[5]++;
                        if(b.any[k]<b.any[i]) t[6]++;
                        if(b.two[k]>b.two[i]) t[7]++;
                        if(b.two[k]<b.two[i]) t[8]++;
                        if(b.extra[k]>b.extra[i]) t[9]++;
                        if(b.extra[k]<b.extra[i]) t[10]++;
                        if(b.three[k]>0) t[11]++;
                        if(b.three[i]>0) t[12]++;
                        diff+=b.any[k]-b.any[i];
                        total+=b.any[k]+b.extra[k]-b.any[i]-b.extra[i];
                        six+=b.two[k]-b.two[i];
                        parts[(r-157)/63]+=b.any[k];
                        sets[(r-157)/63]+=b.any[k]+b.extra[k];
                    }
                    st.update(b,i,j);
                }
                var p=perSeed[m];
                p[Integer.signum(diff)+1]++; p[Integer.signum(total)+4]++; p[Integer.signum(six)+7]++;
                if(parts[0]<parts[1]&&parts[1]<parts[2]&&sets[0]<sets[1]&&sets[1]<sets[2]) p[9]++;
            }
            n[half]++; seeds++;
        }
        void save(String name) throws Exception {
            super.save(name);
            try(var out=Files.newBufferedWriter(Path.of(name+"-changes.txt"),StandardOpenOption.CREATE_NEW);
                var per=Files.newBufferedWriter(Path.of(name+"-seeds.txt"),StandardOpenOption.CREATE_NEW)){
                for(int j=0;j<keys.size();j++) {
                    per.write(keys.get(j)+" "+Compare.join(perSeed[j])+"\n");
                    for(int r=157;r<=345;r++)out.write(keys.get(j)+" "+r+" "+Compare.join(trades[j][r])+"\n");
                }
            }
        }
    }
    static List<Integer> ids() throws Exception {
        if(!Files.readString(Path.of("lock.sha256")).startsWith(Choose.sha("locked.txt")+" ")) throw new IllegalStateException("Unsealed");
        var keys=new ArrayList<Integer>();
        for(var line:Files.readAllLines(Path.of("locked.txt"))) {
            int key=Integer.parseInt(line.split(" ")[0]);
            if(!line.startsWith(new Hybrid.Strategy(key).description()+" ")) throw new IllegalStateException("Parameters");
            keys.add(key);
        }
        if(keys.size()!=6 || new HashSet<>(keys).size()!=6) throw new IllegalStateException("Candidate list");
        return keys;
    }
    public static void main(String[] args) throws Exception {
        var keys=ids();
        long start=System.nanoTime();
        System.out.println("Locked replay "+Instant.now());
        Campaign.load(345);
        var original=new Trial(keys);
        for(int offset:Reference.ORIGINAL)original.play(offset);
        original.save("mixed-old");
        var fresh=new Trial(keys);
        for(int i=0;i<Reference.N;i++) {
            fresh.play(Reference.offset(i));
            if((i+1)%2048==0)System.out.printf("%d seeds %.2fs%n",i+1,(System.nanoTime()-start)/1e9);
        }
        fresh.save("mixed");
        Files.writeString(Path.of("mixed-time.txt"),(System.nanoTime()-start)/1e9+"\n",StandardOpenOption.CREATE_NEW);
    }
}
