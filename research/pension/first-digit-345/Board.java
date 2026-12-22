import java.util.*;
import java.io.*;
import java.time.*;

class Board {
    static final int K=Head.K,ONE=100000001,MIX=200000001,TWO=300000001;
    static final int[] U={3,1,1,1},V={1,1,3,-1};
    static int other(int p,int j){
        return (p/128+j+1)%32*128+(p/16+1+j%7)%8*16+(p/2+j*3+1)%8*2+((p%2)^(j/16));
    }
    final Head f=new Head();
    final int[][] val=new int[K][10],beat=new int[K][10];
    final int[][][] ranks=new int[10][K][10];
    final int[] sort=new int[10],target=new int[10];
    void setup(int[] y,boolean blended){
        for(int i=0;i<10;i++){
            int r=Head.dates[i],suffix=Head.suffix[r],aim=y[r];
            f.bind(y,r,suffix);
            int[] keys=Head.tie(r,suffix,Head.NORMAL);
            target[i]=1<<aim;
            for(int p=0;p<K;p+=2){
                f.eval(p,0,val[p]);
                for(int x=0;x<10;x++)val[p+1][x]=-val[p][x];
            }
            for(int p=0;p<K;p++){
                for(int x=0;x<10;x++)sort[x]=val[p][x]*256+keys[x]*16+x;
                Arrays.sort(sort);int mask=0;
                for(int j=9;j>=0;j--){
                    int d=sort[j]&15;
                    if(d==aim)beat[p][i]=mask|1024;
                    ranks[i][p][9-j]=1<<d;
                    mask|=1<<d;
                }
            }
            if(blended)blend(i,keys,aim);
        }
    }
    void blend(int i,int[] keys,int aim){}
}
final class Sweep extends Board {
    final int[] combo=new int[K*128],front=new int[10];
    final int[][] number=new int[3][1024],count=new int[3][1024];
    void blend(int i,int[] keys,int aim){
        for(int p=0;p<K;p++){
            int[] a=val[p];
            for(int j=0;j<32;j++){
                int[] b=val[other(p,j)];
                modes:for(int k=0;k<4;k++){
                    int top=(U[k]*a[aim]+V[k]*b[aim])*16+keys[aim];
                    for(int x=0;x<10;x++)if((U[k]*a[x]+V[k]*b[x])*16+keys[x]>top)continue modes;
                    combo[p*128+4*j+k]|=1<<i;
                }
            }
        }
    }
    static int ahead(int arm,int z,int mask){
        return 16*Head.hits[arm][z&mask]+Integer.bitCount(z&mask&Head.pair[arm]);
    }
    String score(int[] y,boolean actual)throws Exception{
        Arrays.fill(combo,0);
        for(int[] v:count)Arrays.fill(v,0);
        for(int[] v:number)Arrays.fill(v,0);
        setup(y,true);
        for(int p=0;p<K;p++){
            int z=0;
            for(int i=0;i<10;i++)if(ranks[i][p][0]==target[i])z|=1<<i;
            if(count[0][z]++==0)number[0][z]=ONE+p;
        }
        for(int i=0;i<combo.length;i++){
            int z=combo[i];
            if(count[1][z]++==0)number[1][z]=MIX+i;
        }
        for(int p=0;p<K;p++){
            for(int i=0;i<10;i++)front[i]=ranks[i][p][0];
            for(int j=0;j<6;j++){
                int[] a=new int[10];
                for(int i=0;i<10;i++){
                    front[i]|=ranks[i][p][j+1];
                    a[i]=(front[i]&target[i])==0?1024:front[i];
                }
                for(int q=0;q<K;q++){
                    int[] b=beat[q];int z=0;
                    for(int i=9;i>=0;i--)z=z*2+(((a[i]&b[i])-1)>>>31);
                    count[2][z]++;
                    int id=TWO+(p*K+q)*6+j;
                    if(number[2][z]==0||id<number[2][z])number[2][z]=id;
                }
            }
        }
        if(actual){
            try(var out=Head.create("patterns.csv")){
                out.write("stage,bits,count,firstId,hitA,hitB,pair,goodA,goodB\n");
                for(int k=0;k<3;k++){
                    int sum=0;
                    for(int z=0;z<1024;z++)if(count[k][z]>0){
                        out.write(Head.join(k,z,count[k][z],number[k][z],Head.hits[0][z],Head.hits[1][z],Integer.bitCount(z&139),Head.good[0][z]?1:0,Head.good[1][z]?1:0)+"\n");
                        sum+=count[k][z];
                    }
                    if(sum!=(new int[]{K,K*128,K*K*6})[k])throw new IOException("Coverage");
                }
            }
        }
        var result=new StringJoiner(",");
        for(int arm=0;arm<2;arm++){
            for(int k=0;k<3;k++){
                int best=0,goal=0,locked=0,id=0,represent=0;
                for(int z=0;z<1024;z++)if(count[k][z]>0){
                    best=Math.max(best,Head.hits[arm][z]);
                    if(Head.good[arm][z]&&(goal<Head.hits[arm][z]||goal==Head.hits[arm][z]&&number[k][z]<represent)){
                        goal=Head.hits[arm][z];represent=number[k][z];
                    }
                    if(id==0||ahead(arm,z,31)>ahead(arm,locked,31)||ahead(arm,z,31)==ahead(arm,locked,31)&&number[k][z]<id){
                        id=number[k][z];locked=z;
                    }
                }
                result.add(Head.join(best,goal,Head.hits[arm][locked&992]));
                if(actual)System.out.println("Arm "+arm+" tier "+k+" best "+best+" gated "+goal+" id "+represent+" train-id "+id+" bits "+locked);
            }
        }
        return result.toString();
    }
    public static void main(String[]args)throws Exception{
        Head.init();Sweep x=new Sweep();System.out.println(x.score(Head.y,true));
        int i=0;Instant stop=Head.end();
        try(var out=Head.create("sweep-null.csv")){
            out.write("trial,oneA,gOneA,lateOneA,mixA,gMixA,lateMixA,twoA,gTwoA,lateTwoA,oneB,gOneB,lateOneB,mixB,gMixB,lateMixB,twoB,gTwoB,lateTwoB,seconds\n");
            while(Instant.now().isBefore(stop)){
                long t=System.nanoTime();
                var line=x.score(Head.simulation(i),false);
                out.write(i+","+line+","+(System.nanoTime()-t)/1e9+"\n");out.flush();
                if(++i==1||i%1024==0)System.out.println("Trial "+i+" "+Instant.now());
            }
        }
        System.out.println("Finished "+i+" "+Instant.now());
    }
}
