import java.io.*;
import java.nio.file.*;
import java.util.*;
import java.time.Instant;
import java.security.MessageDigest;

final class Choose {
    record Grade(int id,int a,int b,int c,int multi,int six, Campaign.Signature h) {
        int score() {
            int m=Math.min(b-a,c-b);
            return 5*(a+b+c)+multi+2*six+2*m+2*Math.min(m,0);
        }
        String line() {
            return id+" "+a+" "+b+" "+c+" "+multi+" "+six+" "+score()+" "+Long.toHexString(h.a())+"."+Long.toHexString(h.b())+"\n";
        }
    }
    static final Comparator<Grade> order=Comparator.comparingInt(Grade::score).reversed().thenComparingInt(Grade::id);
    static Grade play(Hybrid.Strategy st,Hybrid.Bank bank,int end,int n) {
        int[] hits=new int[3];
        long h=0xcbf29ce484222325L,g=0x369dea0f31a53f85L;
        int multi=0, six=0;
        for(int s=0;s<n;s++) {
            st.reset();
            int i=s*bank.base;
            for(int r=65;r<=end;r++,i+=4) {
                int j=st.pick(i,bank.noise,bank.overlap);
                if(r>end-30) {
                    int k=i+j;
                    for(int x:bank.paths[k]){
                        h=(h^x)*0x100000001b3L;
                        g=Long.rotateLeft(g+x,19)*0x9e3779b97f4a7c15L;
                    }
                    hits[(r-end+29)/10]+=bank.any[k];
                    multi+=bank.extra[k]; six+=bank.two[k];
                }
                st.update(bank,i,j);
            }
        }
        return new Grade(st.id,hits[0],hits[1],hits[2],multi,six,new Campaign.Signature(h,g));
    }
    static String sha(String file) throws Exception {
        return HexFormat.of().formatHex(MessageDigest.getInstance("SHA-256").digest(Files.readAllBytes(Path.of(file))));
    }
    public static void main(String[] args) throws Exception {
        long start=System.nanoTime();
        Campaign.load(126);
        System.out.println("Design "+Instant.now());
        var top=new ArrayList<TreeSet<Grade>>();
        for(int m=0;m<6;m++) top.add(new TreeSet<>(order));
        var seen=new HashSet<Campaign.Signature>();
        var banks=new Hybrid.Bank[Hybrid.B];
        for(int b=0;b<banks.length;b++) banks[b]=new Hybrid.Bank(b,126,24,820000000,1237);
        int[] count=new int[6];
        int tested=0;
        var digest=MessageDigest.getInstance("SHA-256");
        int[] schedule=PensionPool.deck(Hybrid.PER,0x346345cafeL);
        long cap=Long.parseLong(args[0])*1000000000L, next=start+30000000000L;
        for(int v:schedule) {
            for(int p=0;p<6;p++){
                var st=new Hybrid.Strategy(Hybrid.START+v*6+p+1);
                var x=play(st,banks[st.bank],126,24);
                tested++;
                if(!seen.add(x.h)) continue;
                count[p]++;
                var list=top.get(p);
                if(list.size()<24 || order.compare(x,list.last())<0){
                    list.add(x); if(list.size()>24) list.pollLast();
                }
                for(long w:new long[]{x.id,x.h.a(),x.h.b(),x.score()})
                    for(int shift=0;shift<64;shift+=8)digest.update((byte)(w>>>shift));
            }
            long now=System.nanoTime();
            if(now>next) {
                System.out.printf("design %d, unique %d, %.1fs%n",tested,seen.size(),(now-start)/1e9);
                next=now+30000000000L;
            }
            if(now-start>=cap) break;
        }
        long t=System.nanoTime();
        String summary=tested+" "+seen.size()+" "+Arrays.toString(count)+" "+(t-start)/1e9+" "+HexFormat.of().formatHex(digest.digest());
        System.out.println(summary);
        Files.writeString(Path.of("design.txt"),summary+"\n",StandardOpenOption.CREATE_NEW);
        seen.clear();
        Campaign.load(156);
        var pick=new ArrayList<Grade>();
        var finals=new ArrayList<Grade>();
        try(var a=Files.newBufferedWriter(Path.of("shortlist.txt"),StandardOpenOption.CREATE_NEW);
            var b=Files.newBufferedWriter(Path.of("selection.txt"),StandardOpenOption.CREATE_NEW)){
            for(var list:top) for(var x:list) a.write(x.line());
            for(int h=0;h<Hybrid.B;h++){
                var bank=new Hybrid.Bank(h,156,384,860000000,2011);
                for(var list:top)for(var x:list) {
                    var st=new Hybrid.Strategy(x.id);
                    if(st.bank!=h) continue;
                    var y=play(st,bank,156,384);
                    b.write(y.line());
                    if(seen.add(y.h)) pick.add(y);
                }
            }
            pick.sort(order);
            var used=new HashSet<Integer>();
            for(var item:pick) if (used.add(new Hybrid.Strategy(item.id).policy)) finals.add(item);
        }
        if(finals.size()!=6) throw new IllegalStateException("Incomplete selection");
        try(var out=Files.newBufferedWriter(Path.of("locked.txt"),StandardOpenOption.CREATE_NEW)){
            for(var item:finals) out.write(new Hybrid.Strategy(item.id).description()+" "+item.score()+"\n");
        }
        String lock=sha("locked.txt")+" "+(System.nanoTime()-start)/1e9+" "+Instant.now()+"\n";
        Files.writeString(Path.of("lock.sha256"),lock,StandardOpenOption.CREATE_NEW);
        System.out.println("selection locked "+lock);
    }
}
