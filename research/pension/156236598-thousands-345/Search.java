import java.util.*;
import java.nio.file.*;
import java.io.*;
import java.time.*;
public class Search {
    static final int K=Signals.K;
    static final String HEAD="id,group,window,mode,reverse,other,window2,mode2,reverse2,keep,w1,w2,bits,"+Run.METRICS;
    static final int[][] metric=new int[8192][16];
    static final int[] quality=new int[8192],level=new int[8192];
    static final int[][] groups={{2,3,4,5},{6,7,8},{9,10,11,12}};
    final Signals f=new Signals();
    final int[] plain=new int[Signals.N],order=new int[10];
    final int[][] a=new int[K*5][13],b=new int[K][13];
    static void init()throws Exception{
        Three.load();
        for(int mask=0;mask<8192;mask++){
            int[] d=metric[mask];
            for(int i=0;i<13;i++)if((mask>>i&1)==1)Run.hit(d,Three.opps[i]);
            boolean up=true,rat=true;
            for(int[] g:groups)for(int j=1;j<g.length;j++){
                int x=g[j-1],y=g[j];
                up&=d[y]>d[x];
                rat&=d[y]*Three.counts[x]>d[x]*Three.counts[y];
            }
            level[mask]=!up?0:rat?2:1;
            quality[mask]=d[0]*32+d[6]+d[7]+d[8];
        }
    }
    static String row(int id,int z){return Signals.spec(id)+","+z+","+Run.join(metric[z]);}
    static final class Stats{
        final boolean real;
        final int[] best=new int[3],bits=new int[3],counts=new int[3],distribution=new int[8192];
        final String name;
        final TreeMap<Integer,Integer> passed=new TreeMap<>();
        Stats(boolean full,String label){real=full;name=label;}
        void consider(int id,int z){
            if(real)distribution[z]++;
            if(quality[z]>quality[bits[0]]||best[0]==0||quality[z]==quality[bits[0]]&&id<best[0]){best[0]=id;bits[0]=z;}
            if(level[z]==0)return;
            if(real)passed.put(id,z);
            for(int j=1;j<=level[z];j++){
                counts[j]++;
                if(quality[z]>quality[bits[j]]||quality[z]==quality[bits[j]]&&id<best[j]){best[j]=id;bits[j]=z;}
            }
        }
        String scores(){return metric[bits[0]][0]+","+metric[bits[1]][0]+","+metric[bits[2]][0];}
        void save()throws Exception{
            int[] unique=new int[3];
            try(var out=EndingLab.create(name+"-patterns.csv")){
                out.write("bits,frequency,tier\n");
                for(int z=0;z<8192;z++)if(distribution[z]>0){
                    counts[0]+=distribution[z];
                    for(int j=0;j<=level[z];j++)unique[j]++;
                    out.write(z+","+distribution[z]+","+level[z]+"\n");
                }
            }
            String msg=name+","+Run.join(counts)+","+Run.join(unique)+","+Run.join(best);
            Files.writeString(Path.of(name+"-summary.csv"),"type,n,rising,rate,distinct,distinctUp,distinctRate,top,upTop,rateTop\n"+msg+"\n",StandardOpenOption.CREATE_NEW);
            System.out.println(msg);
            try(var out=EndingLab.create(name+"-candidates.csv")){
                out.write(HEAD+"\n");
                for(int j=0;j<3;j++)if(best[j]!=0){passed.put(best[j],bits[j]);System.out.println(row(best[j],bits[j]));}
                for(var e:passed.entrySet())out.write(row(e.getKey(),e.getValue())+"\n");
            }
        }
    }
    void freeze()throws Exception{
        try(var out=EndingLab.create("locked.csv")){
            out.write("group,id,bits\n");
            for(int g=0;g<32;g++){
                int first=g*128*Signals.STEP,best=first;
                for(int j=first+1;j<first+128*Signals.STEP;j++)if(Integer.bitCount(plain[j])>Integer.bitCount(plain[best]))best=j;
                out.write(g+","+(Signals.BASE+best)+","+plain[best]+"\n");
            }
        }
    }
    String solve(int[] y,boolean full)throws Exception{
        Stats blend=new Stats(full,"blend"),stage=new Stats(full,"stage");
        Arrays.fill(plain,0);
        for(int i=0;i<13;i++){
            if(i==3&&full)freeze();
            int r=Three.opps[i];f.prefix(y,r);f.prepare(r,Three.suffix[r]);
            for(int j=0;j<Signals.N;j++)if(f.pick(Signals.BASE+j)==y[r])plain[j]|=1<<i;
            for(int p=0;p<K;p++){
                for(int d=0;d<10;d++)order[d]=f.scores[p][d]*256+f.keys[d]*16+d;
                Arrays.sort(order);int mask=0;
                for(int k=9;k>=0;k--){
                    int d=order[k]&15;
                    if(d==y[r])b[p][i]=mask|1024;
                    mask|=1<<d;
                    if(k>=4&&k<=8)a[5*p+8-k][i]=(mask>>y[r]&1)==1?mask:1024;
                }
            }
        }
        for(int i=0;i<Signals.N;i++)blend.consider(Signals.BASE+i,plain[i]);
        if(full){
            blend.save();
            try(var out=EndingLab.create("later.csv")){
                out.write(HEAD+"\n");
                for(String line:Files.readAllLines(Path.of("locked.csv")).subList(1,33)){
                    int id=Integer.parseInt(line.split(",")[1]);out.write(row(id,plain[id-Signals.BASE])+"\n");
                }
            }
        }
        for(int p=0;p<K;p++)for(int k=0;k<5;k++){
            int[] keep=a[5*p+k];
            for(int q=0;q<K;q++){
                int[] beat=b[q];int z=0;
                for(int j=12;j>=0;j--)z=2*z+(((keep[j]&beat[j])-1)>>>31);
                stage.consider(Signals.CUT+(p*K+q)*5+k,z);
            }
        }
        if(full)stage.save();
        return blend.scores()+","+stage.scores();
    }
    public static void main(String[] args)throws Exception{
        init();var search=new Search();
        Instant start=Instant.now(),end=start.plusSeconds(300);
        Files.writeString(Path.of("times.txt"),start+"\n"+end+"\n",StandardOpenOption.CREATE_NEW);
        System.out.println("Search "+start+" to "+end);
        search.solve(Three.digits,true);
        int trial=0;int[] y=new int[346];
        try(var out=EndingLab.create("null.csv")){
            out.write("trial,blend,blendUp,blendRate,stage,stageUp,stageRate\n");
            while(Instant.now().isBefore(end)){
                var rng=new SplittableRandom(Signals.NULL+trial);
                for(int r=1;r<=345;r++)y[r]=rng.nextInt(10);
                out.write(trial+","+search.solve(y,false)+"\n");out.flush();
                if(++trial%100==0)System.out.println("Simulated "+trial);
            }
        }
        System.out.println(trial+" complete at "+Instant.now());
    }
}
