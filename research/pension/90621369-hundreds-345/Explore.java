import java.io.*;
import java.util.*;
import java.time.*;
import java.nio.file.*;
public class Explore {
    static final int K=Features.K;
    static final String HEADER="id,group,window,mode,reverse,other,window2,mode2,reverse2,keep,w1,w2,early,up,rate,peak,"+Run.METRICS+",bits";
    static final long[] m=new long[16];
    static final int[] starts={2,6,9},lens={4,3,4};
    final Features f=new Features();
    final int[] h=new int[346],best=new int[24],rate=new int[24],lock=new int[24];
    final long[] bm=new long[24],rm=new long[24],lm=new long[24];
    int count,total,rates,peak,max,top,ratio;long peakMask,upMask,ratioMask;
    static void init()throws Exception{
        Fixed.load();
        for(int i=0;i<37;i++){
            int[] v=new int[16];Run.hit(v,Fixed.rounds[i]);
            for(int j=0;j<16;j++)m[j]|=(long)v[j]<<i;
        }
    }
    static int[] metrics(long bits){
        int[] v=new int[16];for(int i=0;i<16;i++)v[i]=Long.bitCount(bits&m[i]);return v;
    }
    static boolean rising(long bits,boolean rates){
        for(int g=0;g<3;g++){
            int a=starts[g],prev=Long.bitCount(bits&m[a]);
            for(int j=a+1;j<a+lens[g];j++){
                int curr=Long.bitCount(bits&m[j]);
                if(curr<=prev||rates&&curr*Fixed.totals[j-1]<=prev*Fixed.totals[j])return false;
                prev=curr;
            }
        }
        return true;
    }
    static int score(long bits){return 64*Long.bitCount(bits&m[0])+Long.bitCount(bits&m[6]|bits&m[7]|bits&m[8]);}
    static int mainCount(long bits){return Long.bitCount(bits&m[0]);}
    void reset(){
        count=total=rates=max=peak=top=ratio=0;peakMask=upMask=ratioMask=0;
        for(int[] a:List.of(best,rate,lock))Arrays.fill(a,0);
        for(long[] a:List.of(bm,rm,lm))Arrays.fill(a,0);
    }
    void accept(int id,long bits,boolean full){
        count++;
        int n=mainCount(bits);
        if(n>max){max=n;peak=id;peakMask=bits;}
        if(n<6||!rising(bits,false))return;
        total++;
        int g=Features.p(id)/128,z=score(bits);
        if(z>score(upMask)){upMask=bits;top=id;}
        if(full&&z>score(bm[g])){best[g]=id;bm[g]=bits;}
        if(!rising(bits,true))return;
        rates++;
        if(z>score(ratioMask)){ratioMask=bits;ratio=id;}
        if(full&&z>score(rm[g])){rate[g]=id;rm[g]=bits;}
    }
    void addRow(TreeMap<Integer,Long> map,int id,long bits){if(id>0)map.put(id,bits);}
    void save(String name)throws Exception{
        var ids=new TreeMap<Integer,Long>();
        addRow(ids,peak,peakMask);
        for(int j=0;j<24;j++){
            addRow(ids,lock[j],lm[j]);addRow(ids,best[j],bm[j]);addRow(ids,rate[j],rm[j]);
        }
        try(var out=EndingLab.create(name+"-models.csv")){
            out.write(HEADER+"\n");
            for(int id:ids.keySet()){
                int g=Features.p(id)/128;long z=ids.get(id);
                out.write(Features.settings(id)+","+(lock[g]==id?1:0)+","+(best[g]==id?1:0)+","+(rate[g]==id?1:0)+","+(peak==id?1:0)+","+Run.join(metrics(z))+","+z+"\n");
            }
        }
        var msg=count+","+total+","+rates+","+peak+","+top+","+ratio;
        Files.writeString(Path.of(name+"-results.csv"),"count,rising,conversion,peak,top,ratio\n"+msg+"\n",StandardOpenOption.CREATE_NEW);
        System.out.println(name+" "+msg);
        for(int id:new int[]{peak,top,ratio})if(id>0)System.out.println(Features.settings(id)+" | "+Run.join(metrics(ids.get(id))));
    }
    final long[] masks=new long[Features.N];
    void search(int[] y,boolean full)throws Exception{
        reset();Arrays.fill(h,-1);Arrays.fill(masks,0);int a=1;
        for(int i=0;i<37;i++){
            int r=Fixed.rounds[i];
            if(full&&r>=157&&lock[0]==0){
                try(var out=EndingLab.create("frozen.csv")){
                    out.write("group,id,train,hits\n");
                    for(int j=0;j<24;j++){
                        int x=j*128*Features.STEP;
                        for(int id=x+1;id<(j+1)*128*Features.STEP;id++)if(mainCount(masks[id])>mainCount(masks[x]))x=id;
                        lock[j]=x+Features.BASE;
                        out.write(j+","+lock[j]+","+mainCount(masks[x])+","+masks[x]+"\n");
                    }
                }
            }
            System.arraycopy(y,a,h,a,r-a);a=r;
            f.prepare(h,r,Fixed.suffix[r]);
            for(int j=0;j<Features.N;j++)if(f.choose(Features.BASE+j,1023)==y[r])masks[j]|=1L<<i;
        }
        for(int j=0;j<Features.N;j++)accept(Features.BASE+j,masks[j],full);
        if(full)for(int j=0;j<24;j++)lm[j]=masks[lock[j]-Features.BASE];
    }
    void run(String name,Instant until)throws Exception{
        long begin=System.nanoTime();
        search(Fixed.real,true);save(name);
        int k=0;int[] y=new int[346];long next=60;
        try(var out=EndingLab.create(name+"-null.csv")){
            out.write("trial,peak,rising,conversion,seconds\n");
            while(Instant.now().isBefore(until)){
                var random=new SplittableRandom(Features.SIM+k);
                for(int r=1;r<=345;r++)y[r]=random.nextInt(10);
                long ts=System.nanoTime();search(y,false);long now=System.nanoTime();
                out.write(k+","+max+","+mainCount(upMask)+","+mainCount(ratioMask)+","+(now-ts)/1e9+"\n");
                out.flush();k++;
                double elapsed=(now-begin)/1e9;
                if(k==1||elapsed>=next){System.out.println(k+" simulations, "+elapsed+"s");if(k>1)next+=120;}
            }
        }
        System.out.println(name+" finished "+k+" at "+Instant.now());
    }
    public static void main(String[] args)throws Exception{
        init();
        Instant start=Instant.now(),end=start.plusSeconds(600);
        Files.writeString(Path.of("times.txt"),start+"\n"+end+"\n",StandardOpenOption.CREATE_NEW);
        System.out.println(start+" to "+end);
        new Explore().run("blend",end);
    }
}
