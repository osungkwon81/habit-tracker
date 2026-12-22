import java.util.*;
import java.nio.file.*;
import java.time.*;

// Five separate retrospective arms. Match the entire frozen validation seed span without
// reading its metrics or regenerating its reference. Keep 64-seed sums in memory until n is known.
final class Matched {
    static final int START=157,LAST=345,LEN=189,SIZE=64,BINS=6;
    static final int[] ids={17020404,17044980,17069556,17094132,17118708};
    static final Path end=Path.of("validation-timing.txt");
    static final Alternatives[] rules=new Alternatives[ids.length];
    record Hit(int idx,int draw,int seed,int slot){}
    static final List<Hit> hits=new ArrayList<>();
    static final List<byte[]> blocks=new ArrayList<>();
    static final long start=System.nanoTime();
    static int index(int i,int r,int h){return (((i*LEN+r-START)*2)+h)*BINS;}
    static void block(int from){
        byte[] data=new byte[ids.length*LEN*2*BINS];
        long[][] d=new long[2][BINS];
        for(int r=START;r<=LAST;r++){
            int y=Directions.targets[r];
            for(int j=0;j<ids.length;j++){
                var a=rules[j];a.prepare(r);
                Arrays.fill(d[0],0);Arrays.fill(d[1],0);
                for(int s=from;s<from+SIZE;s++){
                    int offset=Math.toIntExact(350000000L+433L*s);
                    int[] p=a.generate(Compare.seed(r,offset));
                    Campaign.check(p,true,a.id,r);
                    if(p[1]%10!=p[2]%10)throw new IllegalStateException("Incorrect pair");
                    Compare.tally(p,y,d[s%2]);
                    for(int pos=0;pos<4;pos++){
                        if(j<4&&!RepeatFilters.allowed(j,p[pos]))throw new IllegalStateException("Wrong filter");
                        if(p[pos]==y)hits.add(new Hit(j,r,s,pos+1));
                    }
                }
                for(int h=0;h<2;h++){
                    int ptr=index(j,r,h);
                    if(d[h][5]!=SIZE/2 || d[h][0]+d[h][1]!=d[h][3]+d[h][4])throw new IllegalStateException();
                    for(int f=0;f<BINS;f++)data[ptr+f]=(byte)d[h][f];
                }
            }
        }
        blocks.add(data);
    }
    static void finish(int n)throws Exception{
        if(n%SIZE!=0 || blocks.size()<n/SIZE)throw new IllegalArgumentException();
        long[] sum=new long[ids.length*LEN*2*BINS];
        for(int b=0;b<n/SIZE;b++){
            byte[] values=blocks.get(b);
            for(int pos=0;pos<values.length;pos++)sum[pos]+=Byte.toUnsignedInt(values[pos]);
        }
        try(var out=Files.newBufferedWriter(Path.of("matched.csv"),StandardOpenOption.CREATE_NEW);
            var events=Files.newBufferedWriter(Path.of("matched-first.csv"),StandardOpenOption.CREATE_NEW)){
            out.write("method,half,round,n,seventh,sixth,first,multi,any,pairs\n");
            events.write("method,round,offset,slot\n");
            for(int j=0;j<ids.length;j++)for(int h=0;h<2;h++)for(int r=START;r<=LAST;r++){
                int ptr=index(j,r,h);
                long[] d=Arrays.copyOfRange(sum,ptr,ptr+BINS);
                if(d[5]!=n/2)throw new IllegalStateException();
                out.write(ids[j]+","+h+","+r+","+(n/2)+","+Compare.join(d).replace(' ',',')+"\n");
            }
            for(Hit e:hits)if(e.seed<n)
                events.write(ids[e.idx]+","+e.draw+","+(350000000L+433L*e.seed)+","+e.slot+"\n");
        }
        System.out.printf(Locale.ROOT,"Matched %d seeds from %d blocks, %.1fs%n",n,blocks.size(),(System.nanoTime()-start)/1e9);
    }
    public static void main(String[] args)throws Exception{
        RepeatFilters.classify();Campaign.load(LAST);
        var proof=new StringBuilder("Exploratory; same offset, rounds and final seed count as Validate. IDs fixed at "+Instant.now()+"\n");
        for(int i=0;i<ids.length;i++){
            var rule=rules[i]=new Alternatives(ids[i]);
            String expected=ids[i]+" 4 32 4 60 100 "+i;
            if(!rule.settings().equals(expected))throw new IllegalStateException("Mismatched setting "+rule.settings());
            proof.append(expected).append('\n');
        }
        for(String file:List.of("Matched.java","widen.json","widen-list.txt","validation-lock.sha256"))
            proof.append(Validate.digest(file)).append("  ").append(file).append('\n');
        Files.writeString(Path.of("matched-plan.txt"),proof,StandardOpenOption.CREATE_NEW);
        int ceiling=468480;
        for(int i=0;i<ceiling;i+=SIZE){
            if(Files.isRegularFile(end))break;
            block(i);
            if((i+SIZE)%65536==0)System.out.printf(Locale.ROOT,"Fresh matched %d, %.1fs%n",i+SIZE,(System.nanoTime()-start)/1e9);
        }
        System.out.println("Waiting for validation sample size, "+(blocks.size()*SIZE)+" cached.");
        while(!Files.isRegularFile(end)){
            if((System.nanoTime()-start)/1e9>1000)throw new IllegalStateException("No final sample size");
            Thread.sleep(1000);
        }
        Thread.sleep(100);
        int n=Integer.parseInt(Files.readString(end).split(" ")[0]);
        for(int i=blocks.size()*SIZE;i<n;i+=SIZE)block(i);
        finish(n);
    }
}
