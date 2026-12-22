import java.io.*;
import java.nio.file.*;
import java.util.*;

final class Forward {
    static final int K=Head.K,L=K/64;
    static final class Past {
        final Head f=new Head();
        final int digit,bit;
        final int[][] keys=new int[257][],ranks=new int[K][10];
        final int[][][] cache=new int[K][9][];
        final int[] better=new int[K];
        final long[][] accept=new long[1024][L];
        Past(int r,int z,int[] history){
            if(history.length!=r+1||z!=Head.suffix[r])throw new IllegalStateException("Bad prior draw");
            f.bind(history,r,z);
            digit=history[r];bit=1<<digit;
            keys[256]=Head.tie(r,z,Head.NORMAL);
            for(int j=0;j<256;j++)keys[j]=Head.tie(r,z,Head.ALT+500009L*j);
            int[] order=new int[10];
            for(int p=0;p<K;p++){
                int[] v=vector(p,4);
                for(int x=0;x<10;x++)order[x]=v[x]*256+keys[256][x]*16+x;
                Arrays.sort(order);int m=0;
                for(int x=9;x>=0;x--){
                    int d=order[x]&15;
                    if(d==digit)better[p]=m;
                    m|=ranks[p][9-x]=1<<d;
                }
            }
            for(int x=0;x<10;x++)if(x!=digit){
                int m=bit|(1<<x);
                for(int p=0;p<K;p++)if((better[p]&m)==0)accept[m][p>>>6]|=1L<<(p&63);
            }
        }
        int[] vector(int p,int k){
            int[] v=cache[p][k];
            if(v==null){v=cache[p][k]=new int[10];f.eval(p,k-4,v);}
            return v;
        }
        boolean pass(int p,int depth,int[] from,int[] to){
            int width=6-2*depth;
            if(Integer.bitCount(better[p]&from[8])>=width)return false;
            int n=width,m=0;
            for(int x:ranks[p])if((x&from[8])!=0){m|=x;if(--n==0)break;}
            to[8]=m;
            for(int j=0;j<8;j++){
                int[] v=vector(p,(j>>depth&1)*8);
                to[j]=Head.select(v,keys[j],from[j],width);
                if((to[j]&bit)==0)return false;
            }
            return true;
        }
        boolean complete(int p,int q,int s,int t,int[] last){
            for(int j=0;j<8;j++)for(int k=0;k<=8;k+=8)
                if(Head.select(vector(t,k),keys[j],last[j],1)!=bit)return false;
            int[] delta=new int[10];Arrays.fill(delta,-100000);
            int ties=0;
            for(int k=0;k<9;k++){
                int[] d=vector(t,k),a=vector(p,k),b=vector(q,k),c=vector(s,k);
                for(int x=0;x<10;x++){
                    delta[x]=Math.max(delta[x],d[x]-d[digit]);
                    for(int y=0;y<x;y++)if(a[x]==a[y]||b[x]==b[y]||c[x]==c[y])ties|=1<<x|1<<y;
                }
            }
            for(int x=0;x<10;x++)if(delta[x]==0)ties|=1<<x;
            for(int j=0;j<256;j++){
                int[] tie=keys[j];
                for(int u=0;u<9;u++){
                    int a=Head.select(vector(p,u),tie,1023,6);if((a&bit)==0)return false;
                    for(int v=0;v<9;v++){
                        int b=Head.select(vector(q,v),tie,a,4);if((b&bit)==0)return false;
                        for(int w=0;w<9;w++){
                            int c=Head.select(vector(s,w),tie,b,2);if((c&bit)==0)return false;
                            int other=Integer.numberOfTrailingZeros(c^bit);
                            if(delta[other]*16+tie[other]>tie[digit])return false;
                        }
                    }
                }
                if(Integer.bitCount(ties)==1)break;
            }
            return true;
        }
    }
    final List<Past> past=new ArrayList<>();
    final int[][][] mask=new int[4][10][9];
    void add(int arm,int r)throws Exception{
        int z=-1;
        for(int x:Head.sets[arm][r])if(x==Head.suffix[r])z=x;
        if(z<0)throw new IOException("Incorrect prior draw");
        past.add(new Past(r,z,Arrays.copyOf(Head.y,r+1)));
    }
    boolean pass(int p,int depth){
        for(int i=0;i<past.size();i++)if(!past.get(i).pass(p,depth,mask[depth][i],mask[depth+1][i]))return false;
        return true;
    }
    long search(){
        for(int[] v:mask[0])Arrays.fill(v,1023);
        for(int p=0;p<K;p++)if(pass(p,0))for(int q=0;q<K;q++)if(pass(q,1))for(int s=0;s<K;s++)if(pass(s,2)){
            for(int w=0;w<L;w++){
                long ok=-1L;
                for(int i=0;i<past.size()&&ok!=0;i++)ok&=past.get(i).accept[mask[3][i][8]][w];
                next:for(long h=ok;h!=0;h&=h-1){
                    int t=w*64+Long.numberOfTrailingZeros(h);
                    for(int i=0;i<past.size();i++)if(!past.get(i).complete(p,q,s,t,mask[3][i]))continue next;
                    return Cascade.id4(p,q,s,t);
                }
            }
        }
        return 0;
    }
    void run(int arm,BufferedWriter log,BufferedWriter paths)throws Exception{
        Head f=new Head();int[][] values=new int[K][10];
        for(int r=2;r<=282;r++)if(Head.prior[arm][r][1]==5)add(arm,r);
        long frozen=0,current=0;
        int[][] result=new int[2][2];
        boolean refresh=true;
        for(int r=283;r<Head.N;r++){
            if(refresh){
                long chosen=search();
                if(chosen!=0)current=chosen;
                if(current==0){
                    for(String line:Files.readAllLines(Path.of("frozen.csv")))if(line.startsWith(arm+",4,")){
                        long id=Long.parseLong(line.split(",")[3]);
                        if(id>0){current=id;break;}
                    }
                }
                if(current==0)throw new IOException("No frozen rule");
                if(frozen==0)frozen=current;
                log.write(Head.join(arm,r-1,r,past.size())+","+chosen+","+current+","+frozen+"\n");
                refresh=false;
            }
            var issued=new int[2][4];
            for(int j=0;j<2;j++){
                Policy rule=new Policy(j==0?frozen:current);
                for(int k=0;k<4;k++){
                    int z=Head.sets[arm][r][k];f.bind(Arrays.copyOf(Head.y,r),r,z);
                    issued[j][k]=100000*rule.predict(f,Head.tie(r,z,Head.NORMAL),values,null)+z;
                }
            }
            for(int j=0;j<2;j++){
                int a=Cases.verify(r,arm,issued[j],2),b=Cases.verify(r,arm,issued[j],4);
                result[j][0]+=a==6?1:0;result[j][1]+=b==6?1:0;
                paths.write(Head.join(arm,j,r)+","+(j==0?frozen:current)+","+Head.join(issued[j])+","+Head.join(a,b)+"\n");
            }
            if(Head.prior[arm][r][1]==5){add(arm,r);refresh=true;}
        }
        System.out.println(arm+" first "+frozen+" frozen "+Head.join(result[0])+" updated "+Head.join(result[1]));
    }
    public static void main(String[] args)throws Exception{
        Head.init();
        try(var log=Head.create("forward-selection.csv");var out=Head.create("forward.csv")){
            log.write("arm,cutoff,target,n,chosen,active,frozen\n");
            out.write("arm,updated,round,id,set1,set2,set3,set4,best2,best4\n");
            for(int arm=0;arm<2;arm++)new Forward().run(arm,log,out);
        }
    }
}
