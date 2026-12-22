import java.util.*;
import java.io.*;
import java.time.Instant;
import java.nio.file.*;
import java.util.zip.GZIPOutputStream;
public final class Run {
 static final int N=Tens.N;
 static final String LABEL="id,group,window,mode,reverse,other,window2,mode2,reverse2,weight1,weight2";
 static final String METRICS="all,full,b1,b2,b3,b4,t1,t2,t3,q1,q2,q3,q4,e1,e2,e3";
 final int[] h=new int[346],codes=new int[N],chosen=new int[16],leaders=new int[16],all3=new int[16];
 final int[][] stats=new int[N][16];
 final long[] ha=new long[N],hb=new long[N];
 final Tens.Frame f=new Tens.Frame();
 int early,top,alt,peak,high,pass,third;
 static boolean rise(int[] v,int p,int count){
    for(int j=1;j<count;j++)if(v[p+j]<=v[p+j-1])return false;return true;
 }
 static int later(int[] v){return v[6]+v[7]+v[8];}
 static boolean ok(int[] v){return v[0]>=19&&rise(v,2,4)&&rise(v,6,3);}
 static boolean strict(int[] v){return ok(v)&&v[1]>=20&&rise(v,9,4);}
 static int slope(int[] v,boolean lock){
    if(lock)return Math.min(v[14]-v[13],v[15]-v[14]);
    return Math.min(Math.min(v[3]-v[2],Math.min(v[4]-v[3],v[5]-v[4])),Math.min(v[7]-v[6],v[8]-v[7]));
 }
 boolean better(int x,int y,int mode){
    if(y<0)return true;
    int[] a=stats[x],b=stats[y];
    if(mode==3&&strict(a)!=strict(b))return strict(a);
    if(mode==1){
        boolean one=a[0]>=8&&rise(a,13,3),two=b[0]>=8&&rise(b,13,3);
        if(one!=two)return one;
    }else if(mode!=0&&ok(a)!=ok(b))return ok(a);
    if(a[0]!=b[0])return a[0]>b[0];
    int g=slope(a,mode==1),k=slope(b,mode==1);
    return g!=k?g>k:x<y;
 }
 static void hit(int[] v,int r){
    v[1]++;v[9+(r-2)/86]++;
    if(r>=18){v[0]++;v[2+(r-18)/82]++;}
    if(r>=157)v[6+(r-157)/63]++;
    if(r>=19&&r<157)v[13+(r-19)/46]++;
 }
 void period(int[] draws,int lo,int hi,boolean audit){
    for(int r=lo;r<=hi;r++){
        boolean match=(Tens.mask[r]&(1<<Tens.end[r]))!=0;
        // With fixed units, the three nonmatching suffixes cannot score. The real run
        // generates every suffix. Conditional simulations need only the eligible lane.
        if(audit){
            Arrays.fill(codes,0);
            int slot=-1;
            for(int j=0;j<4;j++){
                int d=Tens.endings[r][j];
                if(d==Tens.end[r])slot=j;
                f.prepare(h,r,d);
                for(int i=0;i<N;i++)codes[i]|=f.pick(i)<<(4*j);
            }
            if((slot>=0)!=match)throw new IllegalStateException();
            for(int i=0;i<N;i++){
                if(r>=18){
                    ha[i]=(ha[i]^codes[i])*0x100000001b3L;
                    hb[i]=Long.rotateLeft(hb[i]+codes[i]+0x739b7fa3142b2e21L,19)*0x9e3779b97f4a7c15L;
                }
                if(slot>=0&&(codes[i]>>>(4*slot)&15)==draws[r])hit(stats[i],r);
            }
        }else if(match){
            f.prepare(h,r,Tens.end[r]);
            for(int i=0;i<N;i++)if(f.pick(i)==draws[r])hit(stats[i],r);
        }
        h[r]=draws[r];
    }
 }
 static String join(int[] v){
    var s=new StringJoiner(","); for(int i:v)s.add(""+i);return s.toString();
 }
 void lock(int[] draws,boolean real)throws Exception{
    Arrays.fill(h,-1);h[1]=draws[1];
    for(var v:stats)Arrays.fill(v,0);
    period(draws,2,156,real);
    Arrays.fill(chosen,-1);early=-1;
    for(int i=0;i<N;i++){
        int family=Tens.P[i]/128;
        if(better(i,chosen[family],1))chosen[family]=i;
        if(better(i,early,1))early=i;
    }
    if(!real)return;
    try(var out=EndingLab.create("locked.csv")){
        out.write(LABEL+",hits,e1,e2,e3,first\n");
        for(int i:chosen){
            int[] v=stats[i];out.write(Tens.info(i)+","+v[0]+","+v[13]+","+v[14]+","+v[15]+","+(i==early?1:0)+"\n");
        }
    }
    var doc=new StringBuilder();
    for(String file:List.of("plan.json","Tens.java","Run.java","locked.csv",EndingLab.HISTORY,Tens.SOURCE,
        "../ending-only-345/EndingLab.java","../ending-only-345/EndingSignals.java","../ending-only-345/Trend.java",
        "../ending-only-345/TrendReplay.java","../ending-blends-345/Fine.java","../ending-blends-345/Inputs.java","../ending-blends-345/Blend.java","../ending-blends-345/Trial.java"))
        doc.append(EndingLab.digest(file)).append("  ").append(file).append('\n');
    Files.writeString(Path.of("lock.sha256"),doc,StandardOpenOption.CREATE_NEW);
    System.out.println("Locked "+(early+Tens.BASE)+" at "+Instant.now());
 }
 record Pair(long x,long y){}
 void finish(int[] draws,boolean real)throws Exception{
    period(draws,157,345,real);
    Arrays.fill(leaders,-1);Arrays.fill(all3,-1);
    high=pass=third=0;top=peak=alt=-1;
    Set<Pair> distinct=real?new HashSet<>():null;
    for(int i=0;i<N;i++){
        int g=Tens.P[i]/128;
        if(better(i,leaders[g],2))leaders[g]=i;
        if(better(i,all3[g],3))all3[g]=i;
        if(better(i,top,2))top=i;
        if(better(i,alt,3))alt=i;
        if(better(i,peak,0))peak=i;
        if(real&&!distinct.add(new Pair(ha[i],hb[i])))continue;
        if(ok(stats[i]))pass++;
        if(strict(stats[i]))third++;
    }
    for(int i:chosen)high=Math.max(high,later(stats[i]));
    if(!real)return;
    try(var out=EndingLab.create("roster.csv");var audit=new BufferedWriter(new OutputStreamWriter(
        new GZIPOutputStream(Files.newOutputStream(Path.of("scores.csv.gz"),StandardOpenOption.CREATE_NEW))))){
        out.write(LABEL+",locked,post,three,peak,"+METRICS+"\n");
        audit.write("id,"+METRICS+",a,b\n");
        for(int i=0;i<N;i++){
            int g=Tens.P[i]/128;
            if(i==chosen[g]||i==leaders[g]||i==all3[g]||i==peak)out.write(Tens.info(i)+","+(i==chosen[g]?1:0)+","+
                (i==leaders[g]?1:0)+","+(i==all3[g]?1:0)+","+(i==peak?1:0)+","+join(stats[i])+"\n");
            audit.write((i+Tens.BASE)+","+join(stats[i])+","+Long.toHexString(ha[i])+","+Long.toHexString(hb[i])+"\n");
        }
    }
    int[] z={N,distinct.size(),pass,third,Tens.BASE+early,Tens.BASE+top,Tens.BASE+alt,Tens.BASE+peak,high};
    Files.writeString(Path.of("results.csv"),"count,unique,up,strict,locked,top,alt,peak,bestLate\n"+join(z)+"\n",StandardOpenOption.CREATE_NEW);
    System.out.println(join(z));for(int i:new int[]{early,top,alt,peak})System.out.println(Tens.info(i)+" | "+join(stats[i]));
 }
 void simulate(Instant end)throws Exception{
    int[] values=new int[346];int k=0;
    long start=System.nanoTime(),next=start+90000000000L;
    try(var out=EndingLab.create("null.csv")){
        out.write("trial,early,late,high16,peak,top,alt,seconds\n");
        while(Instant.now().isBefore(end)){
            var rng=new SplittableRandom(2026121720000L+k);
            for(int r=1;r<=345;r++)values[r]=rng.nextInt(10);
            long from=System.nanoTime();
            lock(values,false);finish(values,false);
            long now=System.nanoTime();
            out.write(k+","+(stats[early][0]-later(stats[early]))+","+later(stats[early])+","+high+","+stats[peak][0]+","+
                (ok(stats[top])?stats[top][0]:0)+","+(strict(stats[alt])?stats[alt][0]:0)+","+(now-from)/1e9+"\n");out.flush();k++;
            if(k==1||now>next){
                System.out.printf(Locale.ROOT,"%d simulations, %.1fs elapsed, %.2fs last%n",k,(now-start)/1e9,(now-from)/1e9);
                if(k!=1)next=now+120000000000L;
            }
        }
    }
    System.out.println("Finished "+k+" histories at "+Instant.now());
 }
 public static void main(String[] args)throws Exception{
    Tens.inputs();
    var run=new Run();run.lock(Tens.tens,true);run.finish(Tens.tens,true);run.simulate(Instant.parse(args[0]));
 }
}
