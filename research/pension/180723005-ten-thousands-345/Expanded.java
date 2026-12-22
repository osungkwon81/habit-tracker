import java.io.*;
import java.nio.file.*;
import java.time.Instant;
import java.util.*;

final class Expanded {
    static final int K=Cascade.K,PER=K*K*K*3;
    static final long BASE=3000000001L;
    static long id(int block,int a,int b,int c,int m){
        return BASE+(long)(block-1)*PER+((a*K+b)*K+c)*3+m;
    }
    static int idx(int i,int mode){
        int p=Cascade.idx(i);
        return p/16*16+(p+mode*2)%16;
    }
    static int sub(long id){return (int)((id-BASE)%PER);}
    static int panel(long id){return 1+(int)((id-BASE)/PER);}
    static int p(long id){return idx(sub(id)/3/K/K,panel(id));}
    static int q(long id){return idx(sub(id)/3/K%K,panel(id));}
    static int s(long id){return idx(sub(id)/3%K,panel(id));}
    static int first(long id){return 5+sub(id)%3;}
    static int second(long id){return 2+sub(id)%3;}
    final Digits f=new Digits();
    final int[][][] ranks=new int[10][Digits.K][10];
    final int[][] beat=new int[Digits.K][10];
    final int[] sort=new int[10],mid=new int[10];
    final TreeMap<Long,Integer> passed=new TreeMap<>();
    int count,paired,top,best;
    void prep(int[] y){
        for(int i=0;i<10;i++){
            int r=Four.opps[i];f.prefix(y,r);f.prepare(r,Four.truth[r]);
            for(int j=0;j<Digits.K;j++){
                for(int x=0;x<10;x++)sort[x]=f.s[j][x]*256+f.keys[x]*16+x;
                Arrays.sort(sort);int mask=0;
                for(int k=9;k>=0;k--){
                    int digit=sort[k]&15;
                    ranks[i][j][9-k]=1<<digit;
                    if(digit==y[r])beat[j][i]=mask|1024;
                    mask|=1<<digit;
                }
            }
        }
    }
    void panel(int group,int[] y,boolean real){
        int[] ix=new int[K],target=new int[10],a=new int[10];
        for(int i=0;i<K;i++)ix[i]=idx(i,group);
        for(int i=0;i<10;i++)target[i]=1<<y[Four.opps[i]];
        for(int mode=0;mode<3;mode++)for(int j=0;j<K;j++){
            int pass=0;
            for(int h=0;h<10;h++){
                int[] rank=ranks[h][ix[j]];int mask=0;
                for(int k=0;k<5+mode;k++)mask|=rank[k];
                if((target[h]&mask)!=0){pass|=1<<h;a[h]=mask;}else a[h]=0;
            }
            if(!Grid.possible[pass])continue;
            candidates:for(int k=0;k<K;k++){
                int q=ix[k],eligible=0;
                for(int h=0;h<10;h++){
                    if(a[h]==0||Integer.bitCount(a[h]&beat[q][h])>=2+mode){
                        if(h<3)continue candidates;
                        mid[h]=1024;continue;
                    }
                    eligible|=1<<h;
                }
                if(!Grid.possible[eligible])continue;
                for(int mask=eligible;mask!=0;mask&=mask-1){
                    int h=Integer.numberOfTrailingZeros(mask),keep=0,remaining=2+mode;
                    int[] rank=ranks[h][q];
                    for(int i=0;remaining>0;i++)if((rank[i]&a[h])!=0){keep|=rank[i];remaining--;}
                    mid[h]=keep;
                }
                for(int l=0;l<K;l++){
                    int[] third=beat[ix[l]];
                    if((mid[0]&third[0])!=0||(mid[1]&third[1])!=0||(mid[2]&third[2])!=0)continue;
                    int z=7;
                    for(int i=3;i<10;i++)if((mid[i]&third[i])==0)z|=1<<i;
                    if(!Grid.rise[z])continue;
                    count++;
                    top=Math.max(top,Grid.hits[z]);
                    if(Grid.good[z]){paired++;best=Math.max(best,Grid.hits[z]);}
                    if(real)passed.put(id(group,j,k,l,mode),z);
                }
            }
        }
    }
    String search(int[] y,boolean real){
        prep(y);count=paired=top=best=0;
        for(int j=1;j<=7;j++)panel(j,y,real);
        return count+","+paired+","+top+","+best;
    }
    void real()throws Exception{
        System.out.println("Extra panels: "+search(Four.y,true));
        try(var out=EndingLab.create("expanded-candidates.csv")){
            out.write(Cascade.HEADER+"\n");
            for(var row:passed.entrySet()){
                long id=row.getKey();int z=row.getValue();
                out.write(id+","+p(id)+","+q(id)+","+s(id)+","+first(id)+","+second(id)+","+z+","+Grid.hits[z]+","+Grid.twos[z]+",1,"+(Grid.good[z]?1:0)+"\n");
            }
        }
    }
    void calibrate()throws Exception{
        int[] y=new int[346];int n=0;
        Instant stop=Four.end().minusSeconds(45);
        try(var out=EndingLab.create("expanded-null.csv")){
            out.write("trial,count,paired,rising,both,seconds\n");
            while(Instant.now().isBefore(stop)&&n<1024){
                var rng=new SplittableRandom(Digits.SIM+n);
                for(int r=1;r<=345;r++)y[r]=rng.nextInt(10);
                long start=System.nanoTime();var row=search(y,false);double elapsed=(System.nanoTime()-start)/1e9;
                out.write(n+","+row+","+elapsed+"\n");out.flush();
                if(++n==1||n%256==0)System.out.println("Trial "+n+" in "+elapsed+"s");
            }
        }
        System.out.println("Completed "+n+" "+Instant.now());
    }
    public static void main(String[] args)throws Exception{
        Grid.init();var grid=new Expanded();
        if(args[0].equals("history"))grid.real();else if(args[0].equals("null"))grid.calibrate();
        else throw new IllegalArgumentException("Unknown experiment");
    }
}
