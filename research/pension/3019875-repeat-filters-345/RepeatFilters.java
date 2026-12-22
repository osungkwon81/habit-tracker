import java.io.*;
import java.nio.file.*;
import java.util.*;

final class RepeatFilters {
    static final int BASE = 3019875, MIN = 18, FIRST = 157, LAST = 345;
    static final int[] N = {20480,24576};
    static final Directions.Player player = new Directions.Player(Directions.Spec.from(BASE));
    static final byte[] shape = new byte[1000000];
    static final long[][][] totals = new long[5][LAST+1][17];
    static final int[][] issued = new int[5][4];
    static final long[] hashes = new long[5];

    // Categories 0, 1, 2, 3 denote exact pairs. Category 4 is a digit repeated at least three times.
    static void classify(){
        int[] bins = new int[5], count = new int[10];
        for(int n=0;n<shape.length;n++){
            Arrays.fill(count,0);
            int v=n;
            for(int j=0;j<6;j++, v/=10) count[v%10]++;
            int pairs=0;
            for(int c:count) {
                if(c>=3){ pairs=4; break; }
                if(c==2) pairs++;
            }
            shape[n]=(byte)pairs;
            bins[pairs]++;
        }
        if(!Arrays.equals(bins,new int[]{151200,453600,226800,10800,157600}) ||
            shape[1234]!=1 || shape[771122]!=3 || shape[777123]!=4)
            throw new IllegalStateException("Invalid shape partition "+Arrays.toString(bins));
    }
    static boolean allowed(int arm,int number) {
        int x=shape[number];
        return switch(arm){
            case 0,4 -> true;
            case 1 -> x!=4;
            case 2 -> x<=2;
            case 3 -> x==1 || x==2;
            default -> throw new IllegalArgumentException();
        };
    }
    static void issue(int r,int arm,long seed){
        var f=Directions.frames[r];
        var model=f.model(player.spec.window(),3,player.spec.mode());
        var rng=new SplittableRandom(seed ^ (arm==4 ? 0x434F4E54524F4C4CL : Directions.DRAW_SALT));
        int[] path=issued[arm];
        for(int slot=0;slot<4;slot++){
            int forced=slot==2 ? path[1]%10 : -1;
            for(int tries=1;;tries++){
                if(tries>4096)throw new IllegalStateException("Incomplete "+r+" arm="+arm+" slot="+slot+" seed="+seed);
                int v=arm==4?player.directNumber(rng,path,slot,forced):player.sampledNumber(model,rng,forced);
                if(forced<0 && PensionPool.used(path,slot,v,10) || PensionPool.used(path,slot,v,100))continue;
                if(slot>0 && !PensionPool.compatible(v,path[slot-1]) || f.previous.get(v))continue;
                if(!allowed(arm,v)){totals[arm][r][16]++;continue;}
                path[slot]=v;
                break;
            }
        }
    }
    static void play(int r,int offset,BufferedWriter hits)throws Exception{
        long seed=Compare.seed(r,offset);
        issued[0]=player.predict(Directions.frames[r],seed,true);
        for(int m=1;m<=4;m++){
            // A stricter nested filter has an identical random stream until its first extra rejection.
            boolean reuse=m<4;
            if(reuse)for(int n:issued[m-1])if(!allowed(m,n)){reuse=false;break;}
            if(reuse){
                System.arraycopy(issued[m-1],0,issued[m],0,4);
            } else issue(r,m,seed);
        }
        int target=Directions.targets[r];
        boolean baseHit=false;
        for(int m=0;m<=4;m++){
            int[] p=issued[m];
            long[] t=totals[m][r];
            Campaign.check(p,true,BASE,r);
            if(p[1]%10!=p[2]%10)throw new IllegalStateException("Wrong pair position");
            boolean hit=false;
            for(int j=0;j<4;j++){
                int n=p[j];
                if(!allowed(m,n)) throw new IllegalStateException("Disallowed "+n);
                if(r>=FIRST)hashes[m]=(hashes[m]^n)*0x100000001B3L;
                t[6+shape[n]]++;
                if(n%10==target%10)hit=true;
                if(n==target)hits.write(r+","+offset+","+m+","+(j+1)+"\n");
            }
            if(m==0)baseHit=hit;
            Compare.tally(p,target,t);
            if(Arrays.equals(p,issued[0]))t[11]++;
            if(hit && !baseHit)t[12]++;
            if(!hit && baseHit)t[13]++;
            if(m>0 && Arrays.equals(p,issued[m-1]))t[14]++;
            if(m>0 && m<4)for(int v:issued[0]) if(!allowed(m,v))t[15]++;
        }
    }
    static void panel(int idx)throws Exception{
        String prefix=idx==0?"reference":"repeat-reference";
        String group=idx==0?"A":"B";
        for(long[][] block:totals)for(long[] row:block)Arrays.fill(row,0);
        Arrays.fill(hashes,0);
        try(var hits=Files.newBufferedWriter(Path.of(group+"-first.csv"),StandardOpenOption.CREATE_NEW)){
            hits.write("round,offset,method,slot\n");
            for(int i=0;i<N[idx];i++){
                int offset=idx==0?1600000000+3011*i:1830000000+3307*i;
                for(int r=MIN;r<=LAST;r++)play(r,offset,hits);
                if((i+1)%8192==0)System.out.println(group+" "+(i+1)+" seeds");
            }
        }
        Path prior=Path.of("../hybrid-346-345");
        String fp=Files.readString(prior.resolve(prefix+"-hashes.txt")).split(",")[1].trim();
        if(hashes[0]!=Long.parseLong(fp)) throw new IllegalStateException("Ordered baseline mismatch "+group);
        long[][] old=new long[346][6];
        for(String line:Files.readAllLines(prior.resolve(prefix+".txt"))){
            String[] f=line.split(" ");
            if(Integer.parseInt(f[0])!=BASE)continue;
            for(int j=0;j<6;j++)old[Integer.parseInt(f[2])][j]+=Long.parseLong(f[j+4]);
        }
        try(var out=Files.newBufferedWriter(Path.of(group+".csv"),StandardOpenOption.CREATE_NEW)){
            out.write("method,round,n,seventh,sixth,first,multi,any,pair_batches,unique,pair1,pair2,pair3,triple,same_base,gained,lost,same_prev,blocked_base,extra_rejections\n");
            for(int m=0;m<5;m++)for(int r=MIN;r<=LAST;r++){
                long[] t=totals[m][r];
                if(m==0 && r>=FIRST && !Arrays.equals(old[r],Arrays.copyOf(t,6)))throw new IllegalStateException("Baseline "+r);
                if(t[0]+t[1]!=t[3]+t[4] || t[2]>t[1] || t[1]>t[4] || t[5]!=N[idx] ||
                    t[6]+t[7]+t[8]+t[9]+t[10]!=4L*N[idx] || t[4]-totals[0][r][4]!=t[12]-t[13])
                    throw new IllegalStateException("Invalid totals "+m+" "+r);
                out.write(m+","+r+","+N[idx]+","+Compare.join(t).replace(' ',',')+"\n");
            }
        }
        Files.writeString(Path.of(group+"-hashes.txt"),Arrays.toString(hashes)+"\n",StandardOpenOption.CREATE_NEW);
        System.out.println(group+" baseline full order and all six counters verified, draws="+(N[idx]*189L));
    }
    public static void main(String[] args)throws Exception{
        long start=System.nanoTime();
        Campaign.load(LAST);
        for(int r=MIN;r<65;r++)Directions.frames[r]=new Directions.Frame(Arrays.copyOfRange(Directions.targets,1,r));
        classify();
        for(int i=0;i<2;i++)panel(i);
        System.out.printf("Completed %.2fs%n",(System.nanoTime()-start)/1e9);
    }
}
