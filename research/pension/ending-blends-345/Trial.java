import java.io.*;
import java.nio.file.*;
import java.time.*;
import java.util.*;
import java.util.zip.GZIPOutputStream;

public final class Trial {
    static final int N=Blend.ALL.length;
    static final int[] L={18,100,182,264,157,220,283,19,65,111};
    static final int[] R={99,181,263,345,219,282,345,64,110,156};
    static final int[][] GROUPS=new int[346][];
    static {
        for(int r=2;r<=345;r++){
            var groups=new ArrayList<Integer>();
            for(int j=0;j<L.length;j++)if(r>=L[j]&&r<=R[j])groups.add(j);
            GROUPS[r]=groups.stream().mapToInt(x->x).toArray();
        }
    }
    static final String COUNT="tried,uniquePaths,unique4,over55,rising,goal,goal4,late55,full55,all55,high,highGoal";
    static final String SCORE="hits,b1,b2,b3,b4,t1,t2,t3,train1,train2,train3,sum5to9,total2";
    final Inputs inputs=new Inputs();
    final int[][] stats=new int[N][13];
    final long[] h=new long[N],g=new long[N],a=new long[N],b=new long[N];
    final int[] chosen=new int[8],best=new int[8],highest=new int[8],bestAll=new int[8];
    final int[] winnerHits=new int[8];
    int lead,top,topAll;
    static int margin(int[] v,boolean train){
        if(train)return Math.min(v[9]-v[8],v[10]-v[9]);
        return Math.min(Math.min(v[2]-v[1],Math.min(v[3]-v[2],v[4]-v[3])),Math.min(v[6]-v[5],v[7]-v[6]));
    }
    static int later(int[] v){return v[5]+v[6]+v[7];}
    static boolean target(int[] v,boolean train){return v[0]>=(train?77:181)&&margin(v,train)>0;}
    static boolean all(int[] v){return target(v,false)&&later(v)>=104&&v[12]>=190;}
    boolean better(int i,int j,int mode){
        if(j<0)return true;
        int[] x=stats[i],y=stats[j];
        boolean train=mode==1;
        if(mode==3&&all(x)!=all(y))return all(x);
        if(mode!=0&&target(x,train)!=target(y,train))return target(x,train);
        if(x[0]!=y[0])return x[0]>y[0];
        if(margin(x,train)!=margin(y,train))return margin(x,train)>margin(y,train);
        if(x[11]!=y[11])return x[11]>y[11];
        return i<j;
    }
    static void update(int[] v,int r,long path,int y){
        boolean hit=Inputs.kept(path,4,y);
        if(hit)v[12]++;
        if(r<18)return;
        if(hit){v[0]++;for(int k:GROUPS[r])v[1+k]++;}
        int sum=0;
        for(int n=9;n>4;n--)sum+=Inputs.set(path,n)>>y&1;
        v[11]+=sum;
    }
    static void verify(int r,long p,Blend c,Inputs.Draw f){
        int before=1023,recovered=0;
        for(int j=9;j>=4;j--){
            int mask=Inputs.set(p,j);
            int add=Integer.bitCount(mask&~before);
            if(Integer.bitCount(mask)!=j|| (add>0&&j!=c.rescue)||(!c.allowPrevious&&(mask&(1<<f.previous))!=0))
                throw new IllegalStateException("Invalid stage "+c.id+" "+r);
            recovered+=add;before=mask;
        }
        if(recovered>1)throw new IllegalStateException("Multiple restorations");
    }
    void sample(int[] data,int lo,int hi,boolean real){
        for(Blend c:Blend.ALL){
            int i=c.index;
            int[] v=stats[i];
            if(lo==2)Arrays.fill(v,0);
            for(int r=lo;r<=hi;r++){
                Inputs.Draw frame=inputs.draws[r];
                long path=c.generate(frame);
                update(v,r,path,data[r-1]);
                if(real){
                    verify(r,path,c,frame);
                    if(r>=18){
                        int mask=Inputs.set(path,4);
                        h[i]=(h[i]^path)*0x100000001b3L;
                        g[i]=Long.rotateLeft(g[i]+path+0x739b7fa3142b2e21L,19)*0x9e3779b97f4a7c15L;
                        a[i]=(a[i]^mask)*0x100000001b3L;
                        b[i]=Long.rotateLeft(b[i]+mask+0x739b7fa3142b2e21L,19)*0x9e3779b97f4a7c15L;
                    }
                }
            }
        }
    }
    static int id(int i){return Blend.ALL[i].id;}
    void lock(int[] data,boolean real,long[][] archive)throws Exception{
        inputs.fill(data,2,156,EndingSignals.TIE,archive);
        sample(data,2,156,real);
        Arrays.fill(chosen,-1);
        lead=-1;
        for(Blend c:Blend.ALL){
            int k=c.family,i=c.index;
            if(better(i,chosen[k],1))chosen[k]=i;
            if(better(i,lead,1))lead=i;
        }
        for(int k=1;k<=7;k++)winnerHits[k]=stats[chosen[k]][0];
        if(!real)return;
        try(var out=EndingLab.create("locked.csv")){
            out.write(Blend.HEADER+",training,first,second,third,overall\n");
            for(int k=1;k<=7;k++){
                int i=chosen[k];int[] v=stats[i];
                out.write(Blend.ALL[i].description()+","+v[0]+","+v[8]+","+v[9]+","+v[10]+","+(i==lead?1:0)+"\n");
            }
        }
        var sign=new StringBuilder();
        for(String path:List.of("plan.json","Inputs.java","Blend.java","Trial.java","locked.csv",EndingLab.HISTORY))
            sign.append(EndingLab.digest(path)).append("  ").append(path).append('\n');
        for(String s:Inputs.SOURCES)sign.append(EndingLab.digest(Inputs.OLD+s)).append("  ").append(Inputs.OLD+s).append('\n');
        Files.writeString(Path.of("lock.sha256"),sign,StandardOpenOption.CREATE_NEW);
        System.out.println("Locked "+id(lead)+" at "+Instant.now());
    }
    static String joined(int[] v){
        var a=new StringJoiner(",");for(int x:v)a.add(""+x);return a.toString();
    }
    record Pair(long x,long y){}
    final int[] counts=new int[12];
    void finish(int[] data,boolean real,long[][] archive)throws Exception{
        inputs.fill(data,157,345,EndingSignals.TIE,archive);
        sample(data,157,345,real);
        Arrays.fill(best,-1);Arrays.fill(highest,-1);Arrays.fill(bestAll,-1);
        Arrays.fill(counts,0);
        top=topAll=-1;
        for(Blend c:Blend.ALL){
            int i=c.index,k=c.family;int[] v=stats[i];
            if(better(i,best[k],2))best[k]=i;
            if(better(i,highest[k],0))highest[k]=i;
            if(better(i,bestAll[k],3))bestAll[k]=i;
            if(better(i,top,2))top=i;
            if(better(i,topAll,3))topAll=i;
            if(!real)count(counts,v,true,true);
        }
        if(!real)return;
        Set<Pair> paths=new HashSet<>(),finals=new HashSet<>();
        try(var out=EndingLab.create("families.csv");var audit=new BufferedWriter(new OutputStreamWriter(
                new GZIPOutputStream(Files.newOutputStream(Path.of("scores.csv.gz"),StandardOpenOption.CREATE_NEW))))){
            out.write("family,anchor,locked,post,bestAll,maxID,"+COUNT+"\n");
            audit.write("id,"+SCORE+",path1,path2,final1,final2\n");
            for(int k=1;k<=7;k++){
                Set<Pair> stages=new HashSet<>(),four=new HashSet<>();
                int[] sums=new int[counts.length];
                for(Blend c:Blend.ALL)if(c.family==k){
                    int i=c.index;int[] v=stats[i];
                    var stepKey=new Pair(h[i],g[i]);var endKey=new Pair(a[i],b[i]);
                    count(sums,v,stages.add(stepKey),four.add(endKey));
                    count(counts,v,paths.add(stepKey),finals.add(endKey));
                    audit.write(id(i)+","+joined(v)+","+Long.toHexString(h[i])+","+Long.toHexString(g[i])+","+
                        Long.toHexString(a[i])+","+Long.toHexString(b[i])+"\n");
                }
                out.write(k+","+id(Blend.anchor[k])+","+id(chosen[k])+","+id(best[k])+","+id(bestAll[k])+","+id(highest[k])+","+joined(sums)+"\n");
            }
        }
        Files.writeString(Path.of("overall.csv"),"locked,post,bestAll,"+COUNT+"\n"+id(lead)+","+id(top)+","+id(topAll)+","+joined(counts)+"\n",StandardOpenOption.CREATE_NEW);
        var roster=new TreeSet<Integer>();
        for(int k=1;k<=7;k++)for(int[] set:List.of(Blend.anchor,chosen,best,highest,bestAll))roster.add(set[k]);
        try(var out=EndingLab.create("roster.csv")){
            out.write(Blend.HEADER+","+SCORE+"\n");
            for(int i:roster)out.write(Blend.ALL[i].description()+","+joined(stats[i])+"\n");
        }
        System.out.println("Search "+joined(counts)+" top "+id(top)+" "+joined(stats[top])+" all "+id(topAll)+" "+joined(stats[topAll]));
    }
    static void count(int[] t,int[] v,boolean step,boolean four){
        t[0]++;
        if(four){t[2]++;if(target(v,false))t[6]++;}
        if(!step)return;
        t[1]++;
        if(v[0]>=181)t[3]++;
        if(margin(v,false)>0)t[4]++;
        t[10]=Math.max(t[10],v[0]);
        if(target(v,false)){
            t[5]++;t[11]=Math.max(t[11],v[0]);
            if(later(v)>=104)t[7]++;
            if(v[12]>=190)t[8]++;
            if(all(v))t[9]++;
        }
    }
    void simulate(Instant deadline)throws Exception{
        int[] data=new int[345];
        var rngBase=2026121710000L;
        int k=0;long start=System.nanoTime(),report=start+120000000000L;
        try(var out=EndingLab.create("null.csv")){
            out.write("trial,selectedEarly,selectedLater,lockedHigh,peak,peakRising,peakAll,seconds\n");
            while(Instant.now().isBefore(deadline)){
                long begin=System.nanoTime();
                var rng=new SplittableRandom(rngBase+k);
                for(int i=0;i<345;i++)data[i]=rng.nextInt(10);
                lock(data,false,null);finish(data,false,null);
                int lateHigh=0;
                for(int f=1;f<=7;f++)lateHigh=Math.max(lateHigh,later(stats[chosen[f]]));
                long now=System.nanoTime();
                out.write(k+","+winnerHits[Blend.ALL[lead].family]+","+later(stats[lead])+","+lateHigh+","+
                    counts[10]+","+counts[11]+","+(all(stats[topAll])?stats[topAll][0]:0)+","+(now-begin)/1e9+"\n");
                out.flush();k++;
                if(k==1||now>=report){
                    System.out.printf(Locale.ROOT,"Completed %d histories, last %.2fs, %.1fs elapsed%n",k,(now-begin)/1e9,(now-start)/1e9);
                    if(k>1)report=now+240000000000L;
                }
            }
        }
        System.out.println("Finished "+k+" histories "+Instant.now());
    }
    public static void main(String[] args)throws Exception{
        var t=new Trial();
        var archive=Inputs.archived();
        System.out.println("Checking "+N+" strategies "+Arrays.toString(Blend.COUNT));
        t.lock(EndingLab.read(156),true,archive);
        t.finish(EndingLab.read(345),true,archive);
        t.simulate(Instant.parse(args[0]));
    }
}
