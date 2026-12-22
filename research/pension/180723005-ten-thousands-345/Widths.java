import java.io.*;
import java.nio.file.*;
import java.util.*;
import java.time.Instant;

final class Widths {
    static final int K=Digits.K,L=K/64,MUST=143,OPT=1023^MUST;
    static final long BASE=1000000000001L;
    static long id(int p,int q,int s,int first,int second){return BASE+(((long)p*K+q)*K+s)*100+first*10+second;}
    static int p(long id){return (int)((id-BASE)/100/K/K);}
    static int q(long id){return (int)((id-BASE)/100/K%K);}
    static int s(long id){return (int)((id-BASE)/100%K);}
    static int first(long id){return (int)((id-BASE)/10%10);}
    static int second(long id){return (int)((id-BASE)%10);}
    final Expanded raw=new Expanded();
    final long[][][] accept=new long[10][1024][L];
    final int[] target=new int[10],mask=new int[10],mid=new int[10],ptr=new int[10];
    final long[] counts=new long[11];
    final boolean[][] include=new boolean[10][10];
    Widths(){
        int n=0;
        for(int a=3;a<=9;a++)for(int b=2;b<a;b++){
            if(a<=7&&a-b==3)continue;
            include[a][b]=true;n++;
        }
        if(n!=25)throw new IllegalStateException("Shape count "+n);
        for(int z=0;z<1024;z++)if((Grid.good[z]&&Grid.hits[z]>=9)!=((z&MUST)==MUST&&Grid.hits[z]>=9))
            throw new IllegalStateException("Gate "+z);
    }
    void prep(int[] y){
        raw.prep(y);
        Arrays.fill(counts,0);
        for(int i=0;i<10;i++){
            target[i]=1<<y[Four.opps[i]];
            for(int key=1;key<1024;key++){
                if((key&target[i])==0)continue;
                long[] row=accept[i][key];
                Arrays.fill(row,0L);
                for(int s=0;s<K;s++)if((raw.beat[s][i]&key)==0)row[s>>>6]|=1L<<(s&63);
            }
        }
    }
    boolean narrow(int p,int a){
        int retained=0;
        for(int i=0;i<10;i++){
            int[] rank=raw.ranks[i][p];
            int m=0;
            for(int k=0;k<a;k++)m|=rank[k];
            if((m&target[i])!=0){retained|=1<<i;mask[i]=m;}
            else mask[i]=0;
        }
        return (retained&MUST)==MUST&&Integer.bitCount(retained)>=9;
    }
    int minWidth(int q,int a){
        int[] better=raw.beat[q];
        int need=2;
        for(int v=MUST;v!=0;v&=v-1){
            int i=Integer.numberOfTrailingZeros(v);
            need=Math.max(need,Integer.bitCount(mask[i]&better[i])+1);
            if(need>=a)return a;
        }
        int max=0;
        for(int v=OPT;v!=0;v&=v-1){
            int i=Integer.numberOfTrailingZeros(v);
            int k=mask[i]==0?10:Integer.bitCount(mask[i]&better[i])+1;
            need=Math.max(need,Math.min(max,k));
            if(need>=a)return a;
            max=Math.max(max,k);
        }
        return need;
    }
    void check(int p,int q,int a,int b,BufferedWriter save)throws Exception{
        long[] m0=accept[0][mid[0]],m1=accept[1][mid[1]],m2=accept[2][mid[2]],m3=accept[3][mid[3]],m7=accept[7][mid[7]];
        long[] x=accept[4][mid[4]],y=accept[5][mid[5]],z=accept[6][mid[6]],u=accept[8][mid[8]],v=accept[9][mid[9]];
        for(int w=0;w<L;w++){
            long all=m0[w]&m1[w]&m2[w]&m3[w]&m7[w];
            if(all==0)continue;
            long xy=x[w]&y[w],zu=z[w]&u[w],xyz=xy&zu;
            long ok=all&(xyz|v[w]&((x[w]|y[w])&zu|xy&(z[w]|u[w])));
            if(ok==0)continue;
            long ten=ok&xyz&v[w];
            counts[10]+=Long.bitCount(ten);counts[9]+=Long.bitCount(ok^ten);
            if(save!=null)for(long h=ok;h!=0;h&=h-1){
                int bit=Long.numberOfTrailingZeros(h),s=64*w+bit,hits=0;
                for(int i=0;i<10;i++)if((accept[i][mid[i]][w]&(1L<<bit))!=0)hits|=1<<i;
                if(!Grid.good[hits]||Grid.hits[hits]<9)throw new IllegalStateException("Mismatch");
                save.write(id(p,q,s,a,b)+","+p+","+q+","+s+","+a+","+b+","+hits+","+Grid.hits[hits]+",4,1,1\n");
            }
        }
    }
    String search(int[] y,BufferedWriter save)throws Exception{
        prep(y);
        for(int a=3;a<=9;a++)for(int p=0;p<K;p++){
            if(!narrow(p,a))continue;
            for(int q=0;q<K;q++){
                int low=minWidth(q,a);
                if(low>=a)continue;
                Arrays.fill(mid,0);Arrays.fill(ptr,0);
                int prev=0;
                for(int b=low;b<a;b++){
                    if(!include[a][b])continue;
                    for(int i=0;i<10;i++){
                        if(mask[i]==0)continue;
                        int k=ptr[i],m=mid[i],need=b-prev;
                        int[] rank=raw.ranks[i][q];
                        while(need>0)if((mask[i]&rank[k++])!=0){m|=rank[k-1];need--;}
                        ptr[i]=k;mid[i]=m;
                    }
                    prev=b;
                    int missing=-1;
                    for(int i=0;i<10;i++)if((target[i]&mid[i])==0){missing=i;break;}
                    int backup=0;
                    if(missing>=0){backup=mid[missing];mid[missing]=0;}
                    check(p,q,a,b,save);
                    if(missing>=0)mid[missing]=backup;
                }
            }
        }
        return counts[9]+","+counts[10]+","+(counts[10]>0?10:counts[9]>0?9:0);
    }
    public static void main(String[] args)throws Exception{
        Grid.init();Widths w=new Widths();
        if(args[0].equals("history")){
            try(var out=EndingLab.create("widths-candidates.csv")){
                out.write(Cascade.HEADER+"\n");long t=System.nanoTime();
                System.out.println("n9,n10,top="+w.search(Four.y,out)+" in "+(System.nanoTime()-t)/1e9);
            }
        }else if(args[0].equals("null")){
            Instant until=Four.end().minusSeconds(120);
            int j=0;var y=new int[346];
            try(var out=EndingLab.create("widths-null.csv")){
                out.write("trial,n9,n10,both,seconds\n");
                while(Instant.now().isBefore(until)&&j<512){
                    var rng=new SplittableRandom(Digits.SIM+j);
                    for(int r=1;r<=345;r++)y[r]=rng.nextInt(10);
                    long t=System.nanoTime();
                    var row=w.search(y,null);
                    double sec=(System.nanoTime()-t)/1e9;
                    out.write(j+","+row+","+sec+"\n");out.flush();
                    if(++j==1||j%64==0)System.out.println("Trial "+j+" "+sec+"s");
                }
            }
            System.out.println("Finished "+j+" "+Instant.now());
        }else throw new IllegalArgumentException("Expected history or null");
    }
}
