import java.util.*;
import java.io.*;
import java.nio.file.*;
import java.time.Instant;

final class Four {
    static final String PRIOR="../156236598-thousands-345/rounds.csv";
    static final int[][] sets=new int[346][4];
    static final int[] truth=new int[346],y=new int[346],opps=new int[10],slot=new int[346],
        a=new int[346],b=new int[346];
    static int pairBits;
    static void load()throws Exception{
        Three.load();
        if(!EndingLab.digest(PRIOR).equals("ecefe14a38a7211d52243f0d4f95ca7874e34c8da9cfd86027b8c1a43278743b"))throw new IOException("Reference changed");
        var data=Files.readAllLines(Path.of(EndingLab.HISTORY));
        for(int r=1;r<=345;r++){
            String z=data.get(r).split("\\s+")[2];
            truth[r]=Integer.parseInt(z.substring(2));y[r]=z.charAt(1)-48;
        }
        int next=2,n=0;pairBits=0;
        var previous=new Signals();
        for(String line:Files.readAllLines(Path.of(PRIOR)))if(line.startsWith("180723005,")){
            var v=line.split(",");
            int r=Integer.parseInt(v[1]);
            if(r!=next++||truth[r]!=Integer.parseInt(v[2]))throw new IOException("Input mismatch "+r);
            previous.prefix(Three.digits,r);
            for(int j=0;j<4;j++){
                int z=Three.sets[r][j];
                previous.prepare(r,z);
                int d=previous.pick(180723005);
                int x=sets[r][j]=1000*d+z;
                if(x!=Integer.parseInt(v[3+j])||j>0&&sets[r][j-1]%10>=x%10)throw new IOException("Set mismatch "+r);
            }
            a[r]=matches(r,2);b[r]=matches(r,4);
            for(int j=0;j<4;j++)if((b[r]>j?1:0)!=Integer.parseInt(v[7+j]))throw new IOException("Grade mismatch "+r);
            if(b[r]==4){
                slot[r]=index(r);
                if(a[r]==4)pairBits|=1<<n;
                opps[n++]=r;
            }
        }
        if(n!=10||next!=346||Integer.bitCount(pairBits)!=4)throw new IOException("Missing eligible draws");
    }
    static int index(int r){
        for(int j=0;j<4;j++)if(sets[r][j]==truth[r])return j+1;
        throw new IllegalStateException("No eligible position");
    }
    static int matches(int r,int size){
        int best=0;
        for(int j=0;j<size;j++){
            int hits=0;
            for(int mod=10;mod<=10000&&sets[r][j]%mod==truth[r]%mod;mod*=10)hits++;
            best=Math.max(best,hits);
        }
        return best;
    }
    static Instant end()throws Exception{return Instant.parse(Files.readAllLines(Path.of("times.txt")).get(1));}
    public static void main(String[] args)throws Exception{
        Instant start=Instant.now();
        load();
        try(var out=EndingLab.create("fixed.csv")){
            out.write("round,suffix1,suffix2,suffix3,suffix4,first2,first4,eligibleSlot\n");
            for(int r=2;r<=345;r++)out.write(r+","+Run.join(sets[r])+","+a[r]+","+b[r]+","+slot[r]+"\n");
        }
        for(int startRound:new int[]{2,18,157,264}){
            for(int[] rank:new int[][]{a,b}){
                int[] hit=new int[4];for(int r=startRound;r<=345;r++)for(int j=0;j<rank[r];j++)hit[j]++;
                System.out.println(startRound+"..345    "+(rank==a?2:4)+"  "+Run.join(hit));
            }
        }
        System.out.println("Opportunities "+Run.join(opps)+" first pair mask "+pairBits);
        Files.writeString(Path.of("times.txt"),start+"\n"+start.plusSeconds(3600)+"\n",StandardOpenOption.CREATE_NEW);
        System.out.println("Start "+start+" stop "+end());
    }
}
