import java.util.*;
import java.nio.file.*;
import java.io.*;
import java.time.Instant;
import java.time.Duration;

// Change scoring once, at 8, 7, 6, or 5 survivors. Both rankings are made before
// reading an outcome. The masks below only accelerate grading those fixed rankings.
public final class Trend {
    static final int BASE=30000001,F=EndingSignals.FEATURES, COUNT=F*F*8;
    static final int[] L={18,100,182,264,157,220,283};
    static int index(int p,int q,int s){return (p*F+q)*8+s;}
    static int first(int i){return i/8/F;}
    static int second(int i){return i/8%F;}
    static int switchAt(int i){return 8-i%8/2;}
    static int group(int i){return first(i)/128*2+i%2;}
    static final String FORMAT="id,group,window,mode,reverse,second,window2,mode2,reverse2,remain,force";
    static String info(int i){
        int p=first(i),q=second(i);
        return (i+BASE)+","+(p/128)+","+EndingSignals.WINDOWS[EndingSignals.win(p)]+","+EndingSignals.mode(p)+","+(p%2)+","+(q/128)+","+
           EndingSignals.WINDOWS[EndingSignals.win(q)]+","+EndingSignals.mode(q)+","+(q%2)+","+switchAt(i)+","+(1-i%2);
    }
    final int[][] fronts=new int[F*8][346],tails=new int[F][346];
    final byte[] first82=new byte[COUNT],rest57=new byte[COUNT];
    final int[] past=new int[345],sorted=new int[10],top=new int[32],points=new int[32],hits=new int[32];
    final int[] winnerScores=new int[32],winnerIds=new int[32];
    final EndingSignals signals=new EndingSignals();
    int overall,eligible,bestTotal,bestStrict,bestStrictPts,bestIndex,lateHigh,above,bothAbove,up63,up82,peak4,peak3;
    final List<Integer> passing=new ArrayList<>();
    void prep(int[] values,int lo,int hi){
        for(int r=lo;r<=hi;r++){
            if(past[r-1]!=-1)throw new IllegalStateException("Answer present");
            signals.prepare(past,r);
            for(int j=0;j<F;j++){
                int[] s=signals.score[j];
                for(int x=0;x<10;x++)sorted[x]=(s[x]<<8)+(signals.order[x]<<4)+x;
                Arrays.sort(sorted);
                int mask=1023,a=1023^(1<<signals.last),pos=0;
                for(int rank=0;rank<10;rank++){
                    int v=sorted[rank]&15;
                    mask^=1<<v;
                    if(v!=signals.last){
                        a^=1<<v;
                        if(pos<4)fronts[8*j+pos*2][r]=a;
                        pos++;
                    }
                    if(rank>=1&&rank<=4)fronts[8*j+(rank-1)*2+1][r]=mask;
                    if(v==values[r-1])tails[j][r]=mask|0x3c00;
                }
                for(int k=0;k<8;k++){
                    int[] row=fronts[8*j+k];
                    if((row[r]&(1<<values[r-1]))==0)row[r]=0x3c00;
                }
            }
            past[r-1]=values[r-1];
        }
    }
    // If the winner survived the first cut, it must have at most 3 remaining
    // competitors above it in the second ranking. A failed first cut always scores 4.
    static int sum(int[] a,int[] b,int lo,int hi){
        int n=0;
        for(int r=lo;r<=hi;r++)n+=(Integer.bitCount(a[r]&b[r])-4)>>>31;
        return n;
    }
    static boolean better(int score,int id,int best,int other){return score>best||score==best&&id<other;}
    void lock(int[] data){
        passing.clear();Arrays.fill(past,-1);System.arraycopy(data,0,past,0,17);
        Arrays.fill(points,-1);
        prep(data,18,156);
        for(int j=0;j<fronts.length;j++){
            int[] a=fronts[j];
            int g=(j/8/128)*2+j%2;
            for(int q=0;q<F;q++){
                int[] b=tails[q];
                int i=index(j/8,q,j%8),k=j*F+q;
                int first=sum(a,b,19,64),mid1=sum(a,b,65,99),mid2=sum(a,b,100,110),last=sum(a,b,111,156);
                int n1=sum(a,b,18,18)+first+mid1,n2=mid2+last;
                first82[k]=(byte)n1;rest57[k]=(byte)n2;
                int gap=Math.min(mid1+mid2-first,last-mid1-mid2);
                int pts=(n1+n2>=70&&gap>0?1000000:0)+(n1+n2)*256+gap+128;
                if(better(pts,i,points[g],top[g])){
                    points[g]=pts;top[g]=i;hits[g]=n1+n2;
                }
            }
        }
        overall=0;
        for(int g=1;g<32;g++)if(better(points[g],top[g],points[overall],top[overall]))overall=g;
    }
    int sumId(int id,int lo,int hi){
        return sum(fronts[first(id)*8+id%8],tails[second(id)],lo,hi);
    }
    void finish(int[] data,boolean save){
        prep(data,157,345);
        eligible=bestTotal=bestStrict=above=bothAbove=up63=up82=lateHigh=peak4=peak3=0;
        bestStrictPts=-1;bestIndex=-1;
        Arrays.fill(winnerScores,-1);
        for(int j=0;j<fronts.length;j++){
            int[] a=fronts[j];
            int g=(j/8/128)*2+j%2;
            for(int q=0;q<F;q++){
                int[] b=tails[q];
                int i=index(j/8,q,j%8),k=j*F+q;
                int x=sum(a,b,157,181),y=sum(a,b,182,219),z=sum(a,b,220,263),u=sum(a,b,264,282),v=sum(a,b,283,345);
                int p1=first82[k],p2=rest57[k]+x,p3=y+z,p4=u+v;
                int q1=x+y,q2=z+u,q3=v,total=p1+p2+p3+p4;
                int margin82=Math.min(p2-p1,Math.min(p3-p2,p4-p3));
                int margin63=Math.min(q2-q1,q3-q2);
                int edge=Math.min(margin82,margin63);
                boolean enough=total>=165&&q1+q2+q3>=95;
                if(total>=165)above++;
                if(enough)bothAbove++;
                if(enough&&margin63>0)up63++;
                if(enough&&margin82>0)up82++;
                if(margin82>0)peak4=Math.max(peak4,total);
                if(margin63>0)peak3=Math.max(peak3,total);
                bestTotal=Math.max(bestTotal,total);
                int pts=total*256+edge+128;
                if(edge>0&&enough){
                    eligible++;
                    if(save)passing.add(i);
                    if(better(pts,i,bestStrictPts,bestIndex)){
                        bestStrictPts=pts;bestIndex=i;bestStrict=total;
                    }
                }
                if(better(pts,i,winnerScores[g],winnerIds[g])){
                    winnerScores[g]=pts;winnerIds[g]=i;
                }
            }
        }
        for(int i:top)lateHigh=Math.max(lateHigh,sumId(i,157,345));
    }
    static final String HEADER=",training,winnerLater,winnerAll,highLater32,highAll,over50,both50,up63,up82,strict,strictHigh,peak4,peak3";
    String summary(){
        int n=sumId(top[overall],157,345);
        return ","+hits[overall]+","+n+","+(hits[overall]+n)+","+lateHigh+","+bestTotal+","+above+","+bothAbove+","+
            up63+","+up82+","+eligible+","+bestStrict+","+peak4+","+peak3;
    }
    void real()throws Exception{
        var t=Instant.now();
        lock(EndingLab.read(156));
        try(var out=EndingLab.create("trend-locked.csv")){
            out.write(FORMAT+",train,early1,early2,early3,champion\n");
            for(int i:top)out.write(info(i)+","+sumId(i,18,156)+","+sumId(i,19,64)+","+sumId(i,65,110)+","+sumId(i,111,156)+","+(
                i==top[overall]?1:0)+"\n");
        }
        StringBuilder sig=new StringBuilder();
        for(String f:List.of("trend-plan.json","selection.sha256","Trend.java","trend-locked.csv","EndingSignals.java","EndingLab.java",EndingLab.HISTORY))
            sig.append(EndingLab.digest(f)).append("  ").append(f).append('\n');
        Files.writeString(Path.of("trend-lock.sha256"),sig,StandardOpenOption.CREATE_NEW);
        System.out.println("Selection at "+Instant.now()+": "+info(top[overall])+" hits="+hits[overall]);
        finish(EndingLab.read(345),true);
        try(var out=EndingLab.create("trend-roster.csv")){
            out.write(FORMAT+",locked,leader,passed,total,later,b1,b2,b3,b4,t1,t2,t3\n");
            var all=new LinkedHashSet<Integer>();var leaders=new HashSet<Integer>();var frozen=new HashSet<Integer>();
            for(int i:top){all.add(i);frozen.add(i);}
            for(int i:winnerIds){all.add(i);leaders.add(i);}
            var pass=new HashSet<>(passing);all.addAll(passing);
            for(int i:all){
                String info=info(i)+","+(frozen.contains(i)?1:0)+","+(leaders.contains(i)?1:0)+","+(pass.contains(i)?1:0)+
                    ","+sumId(i,18,345)+","+sumId(i,157,345);
                for(int j=0;j<7;j++)info+=","+sumId(i,L[j],L[j]+(j<4?81:62));
                out.write(info+"\n");
            }
        }
        Files.writeString(Path.of("trend-main.csv"),"id"+HEADER+"\n"+(bestIndex<0?-1:bestIndex+BASE)+summary()+"\n",StandardOpenOption.CREATE_NEW);
        System.out.println("Real "+summary()+" best "+(bestIndex<0?"none":info(bestIndex))+" in "+Duration.between(t,Instant.now()));
    }
    void simulate(Instant deadline)throws Exception{
        int[] history=new int[345];int i=0;long began=System.nanoTime(),next=began+120000000000L;
        try(var out=EndingLab.create("trend-null.csv")){
            out.write("trial"+HEADER+",seconds\n");
            while(Instant.now().isBefore(deadline)){
                long start=System.nanoTime();
                var r=new SplittableRandom(202612170000L+i);
                for(int j=0;j<345;j++)history[j]=r.nextInt(10);
                lock(history);finish(history,false);
                long now=System.nanoTime();
                out.write(i+summary()+","+(now-start)/1e9+"\n");out.flush();i++;
                if(now>=next||i==1){
                    System.out.printf(Locale.ROOT,"%d exhaustive simulations in %.1fs, last %.2fs%n",i,(now-began)/1e9,(now-start)/1e9);
                    if(i>1)next=now+300000000000L;
                }
            }
        }
        System.out.println("Trend simulation finished at "+Instant.now());
    }
    public static void main(String[] args)throws Exception{
        Trend t=new Trend();
        t.real();
        t.simulate(Instant.parse(args[0]));
    }
}
