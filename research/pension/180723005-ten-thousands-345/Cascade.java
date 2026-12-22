import java.util.*;
import java.io.*;
import java.nio.file.*;
import java.time.Instant;

final class Cascade {
    static final int K=768,BASE=600000001;
    static final String HEADER="id,p,q,s,first,second,bits,four,two,rise,both";
    final Digits f=new Digits();
    final int[][][] order=new int[10][K][10];
    final int[][] front=new int[K*3][10],beat=new int[K][10];
    final int[] pass=new int[K*3],mid=new int[10];
    final int[] sort=new int[10];
    int count,paired,top,both,topz,bothz;
    final TreeMap<Integer,Integer> finals=new TreeMap<>();
    static int id(int a,int b,int c,int mode){return BASE+((a*K+b)*K+c)*3+mode;}
    static int idx(int i){int g=i/16,w=i/2%8;return g*128+w*16+((3*g+5*w+1)%8)*2+(i%2);}
    static int p(int id){return idx((id-BASE)/3/K/K);}
    static int q(int id){return idx((id-BASE)/3/K%K);}
    static int s(int id){return idx((id-BASE)/3%K);}
    static int first(int id){return 5+(id-BASE)%3;}
    static int second(int id){return 2+(id-BASE)%3;}
    static int thin(int[] scores,int[] tie,int mask,int count){
        int keep=0;
        for(int i=0;i<count;i++){
            int max=Integer.MIN_VALUE,x=-1;
            for(int b=mask;b!=0;b&=b-1){
                int j=Integer.numberOfTrailingZeros(b),v=scores[j]*16+tie[j];
                if(v>max){max=v;x=j;}
            }
            if(x<0)throw new IllegalArgumentException("No survivor");
            mask^=1<<x;keep|=1<<x;
        }
        return keep;
    }
    static String row(int id,int z){
        return id+","+p(id)+","+q(id)+","+s(id)+","+first(id)+","+second(id)+","+z+","+Grid.hits[z]+","+Grid.twos[z]+",1,"+(Grid.good[z]?1:0);
    }
    void prep(int[] y){
        Arrays.fill(pass,0);
        for(int i=0;i<10;i++){
            int r=Four.opps[i];f.prefix(y,r);f.prepare(r,Four.truth[r]);
            for(int j=0;j<K;j++){
                int[] v=f.s[idx(j)];
                for(int d=0;d<10;d++)sort[d]=v[d]*256+f.keys[d]*16+d;
                Arrays.sort(sort);int mask=0;
                for(int k=9;k>=0;k--){
                    int d=sort[k]&15;
                    order[i][j][9-k]=1<<d;
                    if(d==y[r])beat[j][i]=mask|1024;
                    mask|=1<<d;
                    if(k>=3&&k<=5){
                        int a=3*j+5-k;
                        boolean ok=(mask>>y[r]&1)!=0;
                        front[a][i]=ok?mask:0;
                        if(ok)pass[a]|=1<<i;
                    }
                }
            }
        }
    }
    String search(int[] y,boolean full){
        prep(y);count=paired=top=both=topz=bothz=0;
        for(int j=0;j<3*K;j++){
            if(!Grid.possible[pass[j]])continue;
            int[] a=front[j];int mode=j%3;
            for(int k=0;k<K;k++){
                int mask=0;
                for(int i=0;i<10;i++){
                    if(a[i]==0){mid[i]=1024;continue;}
                    int keep=0,remaining=mode+2;int[] ranking=order[i][k];
                    for(int u=0;remaining>0;u++){
                        int digit=ranking[u];
                        if((a[i]&digit)!=0){keep|=digit;remaining--;}
                    }
                    if((keep>>y[Four.opps[i]]&1)!=0){
                        mid[i]=keep;mask|=1<<i;
                    }else mid[i]=1024;
                }
                if(!Grid.possible[mask])continue;
                for(int l=0;l<K;l++){
                    int z=0;int[] tail=beat[l];
                    for(int i=9;i>=0;i--)z=z*2+(((mid[i]&tail[i])-1)>>>31);
                    if(!Grid.rise[z])continue;
                    count++;
                    int code=id(j/3,k,l,mode);
                    if(full)finals.put(code,z);
                    if(Grid.hits[z]>Grid.hits[topz]||Grid.hits[z]==Grid.hits[topz]&&code<top){top=code;topz=z;}
                    if(Grid.good[z]){
                        paired++;
                        if(Grid.hits[z]>Grid.hits[bothz]||Grid.hits[z]==Grid.hits[bothz]&&code<both){both=code;bothz=z;}
                    }
                }
            }
        }
        return count+","+paired+","+Grid.hits[topz]+","+Grid.hits[bothz];
    }
    public static void main(String[] args)throws Exception{
        Grid.init();
        var c=new Cascade();
        var result=c.search(Four.y,true);
        System.out.println(result+" best "+c.top+" balanced "+c.both);
        try(var out=EndingLab.create("cascade-candidates.csv")){
            out.write(HEADER+"\n");
            for(var e:c.finals.entrySet())out.write(row(e.getKey(),e.getValue())+"\n");
        }
        if(c.top>0)System.out.println(row(c.top,c.topz));
        if(c.both>0)System.out.println(row(c.both,c.bothz));
        int k=0;var until=Four.end();
        var y=new int[346];
        try(var out=EndingLab.create("cascade-null.csv")){
            out.write("trial,count,paired,rising,both,seconds\n");
            while(Instant.now().isBefore(until)&&k<4096){
                var rnd=new SplittableRandom(Digits.SIM+k);
                for(int r=1;r<=345;r++)y[r]=rnd.nextInt(10);
                long t=System.nanoTime();
                var row=c.search(y,false);
                double seconds=(System.nanoTime()-t)/1e9;
                out.write(k+","+row+","+seconds+"\n");out.flush();
                if(++k==1||k%1000==0)System.out.println("Trial "+k+" in "+seconds);
            }
        }
        System.out.println("Completed "+k+" "+Instant.now());
    }
}
