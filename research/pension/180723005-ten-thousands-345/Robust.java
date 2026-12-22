import java.io.*;
import java.nio.file.*;
import java.time.Instant;
import java.util.*;

final class Robust {
    static final int K=Digits.K,MUST=Cross.MUST,REST=Cross.REST;
    static final int[] order={0,1,2,3,7,5,6,8,9},offset={0,8,2,6,4,1,7,3,5};
    static final int N=256*729;
    final Cross raw=new Cross();
    final int[] front=new int[10],mid=new int[10],target=new int[10];
    final Digits[] f=new Digits[10];
    final int[][][] keys=new int[10][256][10];
    final int[][][][] cache=new int[10][K][9][];
    final int[] missing=new int[N],beat=new int[9];
    final TreeSet<Long> robust=new TreeSet<>();
    Robust(){
        for(int i:order){
            f[i]=new Digits();
            int r=Four.opps[i];
            for(int j=0;j<256;j++){
                f[i].tie(r,Four.truth[r],930000000L+500009L*j);
                System.arraycopy(f[i].keys,0,keys[i][j],0,10);
            }
        }
    }
    void prepare(int[] y){
        raw.prepare(y);
        for(int i:order){
            int r=Four.opps[i];target[i]=y[r];f[i].prefix(y,r);
            for(int j=0;j<K;j++)Arrays.fill(cache[i][j],null);
        }
    }
    int[] vector(int i,int p,int delta){
        int[] v=cache[i][p][delta];
        if(v==null){
            int r=Four.opps[i];
            v=cache[i][p][delta]=f[i].shift(r,Four.truth[r],p,delta-4);
        }
        return v;
    }
    boolean quick(int p,int q,int s){
        for(int l=0;l<4;l++){
            int x=l%2==0?0:8,y=l<2?0:8,z=x==y?0:8;
            int misses=0;
            for(int i:order){
                int[] t=keys[i][l];int bit=1<<target[i];
                int a=Cascade.thin(vector(i,p,x),t,1023,7);
                int b=(a&bit)==0?0:Cascade.thin(vector(i,q,y),t,a,4);
                if((b&bit)==0||Cascade.thin(vector(i,s,z),t,b,1)!=bit){
                    if((MUST>>i&1)!=0||++misses>1)return false;
                }
            }
        }
        return true;
    }
    boolean complete(int p,int q,int s){
        if(!quick(p,q,s))return false;
        for(int i:order){
            int d=target[i],bit=1<<d;
            boolean must=(MUST>>i&1)!=0;
            if(i==5)Arrays.fill(missing,0);
            for(int trial=0;trial<256;trial++){
                int[] tie=keys[i][trial];
                for(int k=0;k<9;k++){
                    int[] v=vector(i,s,k);int m=0;
                    for(int x=0;x<10;x++)if(v[x]*16+tie[x]>v[d]*16+tie[d])m|=1<<x;
                    beat[k]=m;
                }
                for(int a:offset){
                    int h=Cascade.thin(vector(i,p,a),tie,1023,7);
                    if(must&&(h&bit)==0)return false;
                    for(int b:offset){
                        int j=(h&bit)==0?0:Cascade.thin(vector(i,q,b),tie,h,4);
                        if(must&&(j&bit)==0)return false;
                        int start=trial*729+81*a+9*b;
                        for(int c:offset){
                            if(a==4&&b==4&&c==4)continue;
                            if((j&bit)==0||(j&beat[c])!=0){
                                if(must||++missing[start+c]>1)return false;
                            }
                        }
                    }
                }
            }
        }
        return true;
    }
    long search(int[] y,boolean first){
        prepare(y);
        for(int p=0;p<K;p++){
            int ready=0;
            for(int i:order){
                int m=0;int[] rank=raw.raw.ranks[i][p];
                for(int k=0;k<7;k++)m|=rank[k];
                if((m&(1<<target[i]))!=0)ready|=1<<i;
                front[i]=m;
            }
            if((ready&MUST)!=MUST||Integer.bitCount(ready&REST)<3)continue;
            outer:for(int q=0;q<K;q++){
                int active=ready;
                for(int i:order)if((active>>i&1)!=0&&Integer.bitCount(raw.raw.beat[q][i]&front[i])>=4){
                    if((MUST>>i&1)!=0)continue outer;
                    active^=1<<i;
                }
                if(Integer.bitCount(active&REST)<3)continue;
                for(int i:order){
                    int m=0;
                    if((active>>i&1)!=0){
                        int n=4;
                        for(int x:raw.raw.ranks[i][q])if((x&front[i])!=0){m|=x;if(--n==0)break;}
                    }
                    mid[i]=m;
                }
                long[] old=raw.group[p]==raw.group[q]?raw.inGroup[raw.group[p]]:raw.none;
                for(int w=0;w<Cross.L;w++){
                    long common=~old[w];
                    for(int i=0;i<5;i++){
                        int pos=order[i];
                        common&=raw.accept[pos][mid[pos]][w];
                    }
                    if(common==0)continue;
                    long a=raw.accept[5][mid[5]][w],b=raw.accept[6][mid[6]][w],c=raw.accept[8][mid[8]][w],d=raw.accept[9][mid[9]][w];
                    long ok=common&(a&b&(c|d)|c&d&(a|b));
                    for(long h=ok;h!=0;h&=h-1){
                        int s=w*64+Long.numberOfTrailingZeros(h);
                        if(!complete(p,q,s))continue;
                        long id=Cross.id(p,q,s,2);
                        if(first)return id;
                        robust.add(id);
                    }
                }
            }
        }
        return 0;
    }
    public static void main(String[] args)throws Exception{
        Grid.init();var test=new Robust();
        var expected=new TreeSet<Long>();
        try(var in=Files.newBufferedReader(Path.of("joint-all.csv"))){
            in.readLine();
            for(String line;(line=in.readLine())!=null;){
                String[] v=line.split(",");long id=Long.parseLong(v[0]);
                if(id>=Cross.BASE&&Cross.width(id)==2&&v[2].equals(v[5]))expected.add(id);
            }
        }
        test.search(Four.y,false);
        if(!test.robust.equals(expected))throw new IOException("Actual comparison differs "+test.robust);
        System.out.println("Actual matched "+expected);
        Instant until=Four.end().minusSeconds(120);
        int k=0;var y=new int[346];
        try(var out=EndingLab.create("robust-null.csv")){
            out.write("trial,example,seconds\n");
            while(Instant.now().isBefore(until)&&k<256){
                var rnd=new SplittableRandom(Digits.SIM+k);
                for(int r=1;r<=345;r++)y[r]=rnd.nextInt(10);
                long t=System.nanoTime();long found=test.search(y,true);
                double sec=(System.nanoTime()-t)/1e9;
                out.write(k+","+found+","+sec+"\n");out.flush();
                if(++k==1||k%64==0)System.out.println(k+" trial seconds "+sec);
            }
        }
        System.out.println("Finished "+k+" "+Instant.now());
    }
}
