import java.util.*;
import java.nio.file.*;

// Separate diagnostic. Only remove the forced pair in the third position.
final class Coverage {
    static int[] distinct(Alternatives a,long seed){
        var rng=new SplittableRandom(seed ^ Directions.DRAW_SALT);
        for(int slot=0;slot<4;slot++)for(int j=1;;j++){
            if(j>4096)throw new IllegalStateException("Incomplete coverage");
            boolean alt=rng.nextInt(100)<a.mix;
            int end=alt&&rng.nextInt(100)<a.weight?Alternatives.lookup(a.cdf[0],rng):a.ref.sample(0,0,0,90,rng);
            int ten=alt&&rng.nextInt(100)<a.weight?Alternatives.lookup(a.cdf[1],rng):a.ref.sample(1,end,end,90,rng);
            int n=10*ten+end;
            if(PensionPool.used(a.path,slot,n,10)||PensionPool.used(a.path,slot,n,100))continue;
            for(int pos=2;pos<6;pos++)n+=a.ref.sample(pos,0,0,45,rng)*Alternatives.pow[pos];
            if(!a.permit(n,rng)||a.frame.previous.get(n)||slot>0&&!PensionPool.compatible(n,a.path[slot-1]))continue;
            a.path[slot]=n;
            break;
        }
        return a.path;
    }
    public static void main(String[] args)throws Exception{
        RepeatFilters.classify();Campaign.load(345);
        for(int r=18;r<65;r++)Directions.frames[r]=new Directions.Frame(Arrays.copyOfRange(Directions.targets,1,r));
        var cases=new Alternatives[]{null,new Alternatives(17118708),new Alternatives(17069556)};
        try(var out=Files.newBufferedWriter(Path.of("coverage.csv"),StandardOpenOption.CREATE_NEW)){
            out.write("method,panel,round,n,seventh,sixth,first,multi,any,pairs\n");
            for(int r=18;r<=345;r++)for(var a:cases){
                int id=a==null?0:a.id;
                if(a!=null){
                    if(a.family!=3||a.mode!=4||a.mix!=100)throw new IllegalArgumentException();
                    a.prepare(r);
                }
                for(int h=0;h<2;h++){
                    long[] d=new long[6];
                    int n=RepeatFilters.N[h];
                    for(int i=0;i<n;i++){
                        long seed=Compare.seed(r,h==0?1600000000+i*3011:1830000000+i*3307);
                        int[] p=a==null?RepeatFilters.player.predict(Directions.frames[r],seed,false):distinct(a,seed);
                        Campaign.check(p,false,id==0?3019875:id,r);
                        Compare.tally(p,Directions.targets[r],d);
                    }
                    if(d[3]!=0||d[5]!=0||d[4]!=d[0]+d[1])throw new IllegalStateException();
                    out.write(id+","+h+","+r+","+n+","+Compare.join(d).replace(' ',',')+"\n");
                }
            }
        }
        System.out.println("Completed 18..345, three distinct-end alternatives");
    }
}
