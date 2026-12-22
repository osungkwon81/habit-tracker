import java.time.*;
import java.util.*;
import java.io.*;

final class Stable {
    final Cascade board=new Cascade();
    final Stress probes=new Stress();
    final int[][] front=new int[8][10],middle=new int[8][10],last=new int[8][10];
    static final int K=Head.K;
    void inputs(int[] y){
        board.prep(y);
        for(int i=0;i<10;i++){
            int r=Head.dates[i];probes.f[i].bind(y,r,Head.suffix[r]);
            for(int p=0;p<K;p++)Arrays.fill(probes.scores[i][p],null);
        }
    }
    boolean corners(int p,int depth,int[][] from,int[][] to){
        for(int i=0;i<10;i++){
            int bit=board.target[i];
            for(int j=0;j<8;j++){
                int[] v=probes.vector(i,p,((j>>depth)&1)*8);
                int m=Head.select(v,probes.keys[i][j],depth==0?1023:from[j][i],6-2*depth);
                if((m&bit)==0)return false;
                to[j][i]=m;
            }
        }
        return true;
    }
    boolean check(int p,int q,int s,int t){
        for(int i=0;i<10;i++){
            int d=Integer.numberOfTrailingZeros(board.target[i]);
            for(int j=0;j<8;j++){
                int[] tie=probes.keys[i][j];
                for(int k=0;k<9;k+=8){
                    int[] v=probes.vector(i,t,k);
                    if(Head.select(v,tie,last[j][i],1)!=board.target[i])return false;
                }
            }
        }
        for(int i=0;i<10;i++){
            int bit=board.target[i],d=Integer.numberOfTrailingZeros(bit);
            int[][] va=new int[9][],vb=new int[9][],vc=new int[9][],vd=new int[9][];
            int[] diff=new int[10];Arrays.fill(diff,Integer.MIN_VALUE);
            for(int k=0;k<9;k++){
                va[k]=probes.vector(i,p,k);vb[k]=probes.vector(i,q,k);
                vc[k]=probes.vector(i,s,k);vd[k]=probes.vector(i,t,k);
                for(int x=0;x<10;x++)diff[x]=Math.max(diff[x],vd[k][x]-vd[k][d]);
            }
            boolean[] relevant=new boolean[1024];
            int tied=0;
            for(int x=0;x<10;x++)if(diff[x]==0)tied|=1<<x;
            for(int k=0;k<9;k++)for(int x=0;x<10;x++)for(int y=0;y<x;y++)
                if(va[k][x]==va[k][y]||vb[k][x]==vb[k][y]||vc[k][x]==vc[k][y])tied|=1<<x|1<<y;
            for(int j=0;j<256;j++){
                int[] tie=probes.keys[i][j];int ahead=0;
                for(int x=0;x<10;x++)if(diff[x]*16+tie[x]>tie[d])ahead|=1<<x;
                for(int u=0;u<9;u++){
                    int a=Head.select(va[u],tie,1023,6);
                    if((a&bit)==0)return false;
                    for(int v=0;v<9;v++){
                        int b=Head.select(vb[v],tie,a,4);
                        if((b&bit)==0)return false;
                        if(relevant[b])continue;
                        for(int w=0;w<9;w++){
                            int c=Head.select(vc[w],tie,b,2);
                            if((c&bit)==0||(c&ahead)!=0)return false;
                        }
                        if(Integer.bitCount(b&tied)<=1)relevant[b]=true;
                    }
                }
                if(Integer.bitCount(tied)<=1)break;
            }
        }
        return true;
    }
    long search(int[] y)throws Exception{
        inputs(y);
        for(int p=0;p<K;p++){
            if(!board.all(p,board.full,board.a,6)||!corners(p,0,null,front))continue;
            for(int q=0;q<K;q++){
                if(!board.all(q,board.a,board.b,4)||!corners(q,1,front,middle))continue;
                for(int s=0;s<K;s++){
                    if(!board.all(s,board.b,board.c,2)||!corners(s,2,middle,last))continue;
                    for(int w=0;w<Cascade.L;w++){
                        long ok=-1L;
                        for(int i=0;i<10&&ok!=0;i++)ok&=board.accept[i][board.c[i]][w];
                        for(long h=ok;h!=0;h&=h-1){
                            int t=w*64+Long.numberOfTrailingZeros(h);
                            if(check(p,q,s,t))return Cascade.id4(p,q,s,t);
                        }
                    }
                }
            }
        }
        return 0;
    }
    public static void main(String[] args)throws Exception{
        Head.init();var test=new Stable();
        long id=test.search(Head.y);
        System.out.println("First robust "+id);
        if(id!=65425947030636L)throw new IOException("Expected first fully stable rule");
        Instant end=Head.end().minusSeconds(90);
        int k=0;
        try(var out=Head.create("stable-null.csv")){
            out.write("trial,witness,seconds\n");
            while(k<512&&Instant.now().isBefore(end)){
                long start=System.nanoTime();
                long winner=test.search(Head.simulation(k));
                out.write(k+","+winner+","+(System.nanoTime()-start)/1e9+"\n");out.flush();
                if(++k==1||k%128==0)System.out.println(k+" "+Instant.now());
            }
        }
        System.out.println("Finished "+k+" "+Instant.now());
    }
}
