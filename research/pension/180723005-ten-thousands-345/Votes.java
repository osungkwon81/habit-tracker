import java.util.*;
import java.nio.file.*;
import java.time.Instant;

final class Votes {
    static final int BASE=2000000001,K=Digits.K;
    static int id(int a,int b,int m){return BASE+3*(a*K+b)+m;}
    static int p(int id){return (id-BASE)/3/K;}
    static int q(int id){return (id-BASE)/3%K;}
    static int mode(int id){return (id-BASE)%3;}
    static int[] rank(int[] score){
        int[] v=new int[10];
        for(int x=0;x<10;x++){
            int sum=0;
            for(int d:score)sum+=score[x]>d?2:score[x]==d?1:0;
            v[x]=sum-1;
        }
        return v;
    }
    static int merge(int a,int b,int m){
        return m==0?a+b:m==1?2*a+b:Math.min(a,b)*64+a+b;
    }
    static int[] scores(int[] a,int[] b,int m){
        int[] out=new int[10];
        for(int x=0;x<10;x++)out[x]=merge(a[x],b[x],m);
        return out;
    }
    int[][][] ranks=new int[10][K][];
    int[][] tie=new int[10][10];
    final Digits f=new Digits();
    final int[] target=new int[10];
    final TreeMap<Integer,Integer> passed=new TreeMap<>();
    int count,both,peak,common;
    boolean wins(int i,int a,int b,int m){
        int[] x=ranks[i][a],y=ranks[i][b],keys=tie[i];int d=target[i];
        int score=merge(x[d],y[d],m)*16+keys[d];
        for(int j=0;j<10;j++)if(merge(x[j],y[j],m)*16+keys[j]>score)return false;
        return true;
    }
    String explore(int[] digits,boolean full){
        count=both=peak=common=0;
        for(int i=0;i<10;i++){
            int r=Four.opps[i];f.prefix(digits,r);f.prepare(r,Four.truth[r]);target[i]=digits[r];
            System.arraycopy(f.keys,0,tie[i],0,10);
            for(int j=0;j<K;j++)ranks[i][j]=rank(f.s[j]);
        }
        for(int mode=0;mode<3;mode++)for(int a=0;a<K;a++)for(int b=mode==1?0:a+1;b<K;b++){
            if(a==b||!wins(0,a,b,mode)||!wins(1,a,b,mode)||!wins(2,a,b,mode))continue;
            int z=7;
            for(int i=3;i<10;i++)if(wins(i,a,b,mode))z|=1<<i;
            if(!Grid.rise[z])continue;
            count++;peak=Math.max(peak,Grid.hits[z]);
            if(Grid.good[z]){both++;common=Math.max(common,Grid.hits[z]);}
            if(full)passed.put(id(a,b,mode),z);
        }
        return count+","+both+","+peak+","+common;
    }
    public static void main(String[] args)throws Exception{
        Grid.init();
        var votes=new Votes();
        System.out.println(2*K*(K-1)+" "+votes.explore(Four.y,true));
        try(var out=EndingLab.create("votes-candidates.csv")){
            out.write("id,p,q,mode,bits,four,two,rise,both\n");
            for(var e:votes.passed.entrySet()){
                int id=e.getKey(),z=e.getValue();
                out.write(id+","+p(id)+","+q(id)+","+mode(id)+","+z+","+Grid.hits[z]+","+Grid.twos[z]+",1,"+(Grid.good[z]?1:0)+"\n");
            }
        }
        int[] y=new int[346];int trial=0;Instant until=Four.end();
        try(var out=EndingLab.create("votes-null.csv")){
            out.write("trial,count,paired,rising,both,seconds\n");
            while(Instant.now().isBefore(until)&&trial<512){
                var rng=new SplittableRandom(Digits.SIM+trial);
                for(int r=1;r<=345;r++)y[r]=rng.nextInt(10);
                long t=System.nanoTime();
                String row=votes.explore(y,false);
                double elapsed=(System.nanoTime()-t)/1e9;
                out.write(trial+","+row+","+elapsed+"\n");out.flush();
                if(++trial==1||trial%128==0)System.out.println("Trial "+trial+" in "+elapsed);
            }
        }
        System.out.println("Completed "+trial+" "+Instant.now());
    }
}
