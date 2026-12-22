import java.io.*;
import java.nio.file.*;
import java.util.*;
import java.time.Instant;

public final class Cross {
    static final int K=Digits.K, L=K/64, MUST=143, REST=864;
    static final long BASE=20000000001L;
    static long id(int p,int q,int s,int mode){return BASE+(((long)p*K+q)*K+s)*3+mode;}
    static int p(long id){return (int)((id-BASE)/3/K/K);}
    static int q(long id){return (int)((id-BASE)/3/K%K);}
    static int s(long id){return (int)((id-BASE)/3%K);}
    static int width(long id){return (int)((id-BASE)%3);}
    static int panel(int p){return Math.floorMod(p/2%8-3*(p/128)-5*(p/16%8)-1,8);}
    final Expanded raw=new Expanded();
    final int[] bit=new int[10],mid=new int[10],mask=new int[10],group=new int[K];
    final long[][][] accept=new long[10][1024][L];
    final long[][] inGroup=new long[8][L];
    final long[] none=new long[L],counts=new long[11];
    Cross(){
        for(int z=0;z<1024;z++){
            if((Grid.good[z]&&Grid.hits[z]>=8)!=((z&MUST)==MUST&&Integer.bitCount(z&REST)>=3))
                throw new IllegalStateException("Incorrect gate "+z);
        }
        for(int j=0;j<K;j++){
            int g=group[j]=panel(j);inGroup[g][j>>>6]|=1L<<(j&63);
        }
        for(int i=0;i<Cascade.K;i++)for(int j=0;j<8;j++)if(group[Expanded.idx(i,j)]!=j)throw new IllegalStateException("Panel");
    }
    void prepare(int[] y){
        raw.prep(y);Arrays.fill(counts,0);
        for(int i=0;i<10;i++){
            bit[i]=1<<y[Four.opps[i]];
            for(int key=0;key<1024;key++){
                int size=Integer.bitCount(key);
                if((key&bit[i])==0||size<2||size>4)continue;
                long[] passes=accept[i][key];Arrays.fill(passes,0);
                for(int s=0;s<K;s++)if((raw.beat[s][i]&key)==0)passes[s>>>6]|=1L<<(s&63);
            }
        }
    }
    String search(int[] y,BufferedWriter save)throws Exception{
        prepare(y);
        for(int t=0;t<3;t++)for(int p=0;p<K;p++){
            int retained=0;
            for(int i=0;i<10;i++){
                int[] ranked=raw.ranks[i][p];int v=0;
                for(int j=0;j<5+t;j++)v|=ranked[j];
                mask[i]=v;
                if((v&bit[i])!=0)retained|=1<<i;
            }
            if((retained&MUST)!=MUST||Integer.bitCount(retained&REST)<3)continue;
            candidates:for(int q=0;q<K;q++){
                int[] better=raw.beat[q];int alive=retained;
                for(int m=MUST;m!=0;m&=m-1){
                    int i=Integer.numberOfTrailingZeros(m);
                    if(Integer.bitCount(mask[i]&better[i])>=t+2)continue candidates;
                }
                for(int m=retained&REST;m!=0;m&=m-1){
                    int i=Integer.numberOfTrailingZeros(m);
                    if(Integer.bitCount(mask[i]&better[i])>=t+2)alive^=1<<i;
                }
                if(Integer.bitCount(alive&REST)<3)continue;
                if(Integer.bitCount(mask[4]&better[4])>=t+2)alive&=~16;
                Arrays.fill(mid,0);
                for(int m=alive;m!=0;m&=m-1){
                    int i=Integer.numberOfTrailingZeros(m);
                    int[] ranked=raw.ranks[i][q];
                    int v=0,needed=t+2;
                    for(int j=0;needed>0;j++)if((ranked[j]&mask[i])!=0){v|=ranked[j];needed--;}
                    mid[i]=v;
                }
                long[] m0=accept[0][mid[0]],m1=accept[1][mid[1]],m2=accept[2][mid[2]],m3=accept[3][mid[3]],m7=accept[7][mid[7]];
                long[] a=accept[5][mid[5]],b=accept[6][mid[6]],c=accept[8][mid[8]],d=accept[9][mid[9]],extra=accept[4][mid[4]];
                long[] old=group[p]==group[q]?inGroup[group[p]]:none;
                for(int w=0;w<L;w++){
                    long base=m0[w]&m1[w]&m2[w]&m3[w]&m7[w]&~old[w];
                    if(base==0)continue;
                    long more=(a[w]&b[w]&(c[w]|d[w]))|(c[w]&d[w]&(a[w]|b[w]));
                    long ok=base&more;
                    if(ok==0)continue;
                    long allFour=a[w]&b[w]&c[w]&d[w],x=extra[w];
                    counts[8]+=Long.bitCount(ok&~(x|allFour));
                    counts[9]+=Long.bitCount(ok&(x^allFour));
                    counts[10]+=Long.bitCount(ok&x&allFour);
                    if(save!=null)for(long z=ok;z!=0;z&=z-1){
                        int o=Long.numberOfTrailingZeros(z),s=64*w+o,hits=0;
                        for(int j=0;j<10;j++)if((accept[j][mid[j]][w]&(1L<<o))!=0)hits|=1<<j;
                        if(!Grid.good[hits]||Grid.hits[hits]<8)throw new IllegalStateException("Mismatch");
                        save.write(id(p,q,s,t)+","+p+","+q+","+s+","+(5+t)+","+(2+t)+","+hits+","+Grid.hits[hits]+",4,1,1\n");
                    }
                }
            }
        }
        return counts[8]+","+counts[9]+","+counts[10]+","+(counts[10]>0?10:counts[9]>0?9:counts[8]>0?8:0);
    }
    public static void main(String[] args)throws Exception{
        Grid.init();Cross scan=new Cross();
        if(args[0].equals("history")){
            try(var out=EndingLab.create("cross-candidates.csv")){
                out.write(Cascade.HEADER+"\n");
                long t=System.nanoTime();
                System.out.println("8/9/10/peak "+scan.search(Four.y,out)+" in "+(System.nanoTime()-t)/1e9);
            }
        }else if(args[0].equals("null")){
            Instant until=Four.end().minusSeconds(60);
            int k=0;var y=new int[346];
            try(var out=EndingLab.create("cross-null.csv")){
                out.write("trial,n8,n9,n10,both,seconds\n");
                while(Instant.now().isBefore(until)&&k<1024){
                    var rng=new SplittableRandom(Digits.SIM+k);
                    for(int r=1;r<=345;r++)y[r]=rng.nextInt(10);
                    long t=System.nanoTime();
                    var row=scan.search(y,null);
                    double sec=(System.nanoTime()-t)/1e9;
                    out.write(k+","+row+","+sec+"\n");out.flush();
                    if(++k==1||k%128==0)System.out.println("Trial "+k+" "+sec+"s");
                }
            }
            System.out.println("Finished "+k+" "+Instant.now());
        }else throw new IllegalArgumentException("Expected history or null");
    }
}
