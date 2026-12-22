import java.io.*;
import java.util.*;
import java.time.Instant;

final class Fourth{
    static final int K=Digits.K,L=K/64;
    static final long BASE=100000000000001L;
    static long id(int p,int q,int s,int t){return BASE+(((long)p*K+q)*K+s)*K+t;}
    static int[] spec(long id){
        int[] rule=new int[4];long n=id-BASE;
        for(int i=3;i>=0;i--){rule[i]=(int)(n%K);n/=K;}
        if(n!=0||id(rule[0],rule[1],rule[2],rule[3])!=id)throw new IllegalArgumentException("Invalid rule");
        return rule;
    }
    final Expanded raw=new Expanded();
    final long[][][] accept=new long[10][1024][L];
    final int[] target=new int[10],m1=new int[10],m2=new int[10],m3=new int[10];
    void prep(int[] y){
        raw.prep(y);
        for(int i=0;i<10;i++){
            target[i]=1<<y[Four.opps[i]];
            for(int d=0;d<10;d++){
                if((1<<d)==target[i])continue;
                int m=target[i]|(1<<d);
                long[] row=accept[i][m];Arrays.fill(row,0L);
                for(int t=0;t<K;t++)if((raw.beat[t][i]&m)==0)row[t>>>6]|=1L<<(t&63);
            }
        }
    }
    boolean retain(int k,int[] from,int[] into,int width){
        int[] better=raw.beat[k];
        for(int i=0;i<10;i++)if(Integer.bitCount(better[i]&from[i])>=width)return false;
        for(int i=0;i<10;i++){
            int[] rank=raw.ranks[i][k];int m=0,need=width;
            for(int j=0;need>0;j++)if((rank[j]&from[i])!=0){m|=rank[j];need--;}
            if((m&target[i])==0)throw new IllegalStateException("Elimination error");
            into[i]=m;
        }
        return true;
    }
    long count(int[] y,BufferedWriter out)throws Exception{
        prep(y);
        int[] all=new int[10];Arrays.fill(all,1023);
        long total=0;
        for(int p=0;p<K;p++){
            if(!retain(p,all,m1,6))continue;
            for(int q=0;q<K;q++){
                if(!retain(q,m1,m2,4))continue;
                for(int s=0;s<K;s++){
                    if(!retain(s,m2,m3,2))continue;
                    for(int k=0;k<L;k++){
                        long ok=accept[0][m3[0]][k]&accept[1][m3[1]][k]&accept[2][m3[2]][k]&accept[3][m3[3]][k];
                        for(int i=4;ok!=0&&i<10;i++)ok&=accept[i][m3[i]][k];
                        if(ok==0)continue;
                        if(out==null)return 1;
                        total+=Long.bitCount(ok);
                        for(long h=ok;h!=0;h&=h-1){
                            int t=64*k+Long.numberOfTrailingZeros(h);
                            out.write(id(p,q,s,t)+","+p+","+q+","+s+","+t+"\n");
                        }
                    }
                }
            }
        }
        return total;
    }
    public static void main(String[] args)throws Exception{
        Grid.init();Fourth scan=new Fourth();
        if(args[0].equals("history")){
            try(var out=EndingLab.create("four-stage-perfect.csv")){
                out.write("id,p,q,s,t\n");long t=System.nanoTime();
                System.out.println("All ten "+scan.count(Four.y,out)+" seconds "+(System.nanoTime()-t)/1e9);
            }
        }else if(args[0].equals("null")){
            Instant until=Four.end().minusSeconds(120);
            int j=0;var y=new int[346];
            try(var out=EndingLab.create("four-stage-null.csv")){
                out.write("trial,perfect,seconds\n");
                while(Instant.now().isBefore(until)&&j<512){
                    var rng=new SplittableRandom(Digits.SIM+j);
                    for(int r=1;r<=345;r++)y[r]=rng.nextInt(10);
                    long t=System.nanoTime(),yes=scan.count(y,null);
                    double sec=(System.nanoTime()-t)/1e9;
                    out.write(j+","+yes+","+sec+"\n");out.flush();
                    if(++j==1||j%64==0)System.out.println("Trial "+j+" "+sec+"s");
                }
            }
            System.out.println("Finished "+j+" "+Instant.now());
        }else throw new IllegalArgumentException("Expected history or null");
    }
}
