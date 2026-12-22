import java.io.*;
import java.util.*;
import java.time.*;

final class Cascade extends Board {
    static final int NEED=143,EXTRA=864,L=K/64;
    static final long THREE=1000000001L,FOUR=1000000000001L;
    static long id3(int p,int q,int s,int shape){return THREE+(((long)p*K+q)*K+s)*3+shape;}
    static long id4(int p,int q,int s,int t){return FOUR+(((long)p*K+q)*K+s)*K+t;}
    final long[][][] accept=new long[10][1024][L];
    final int[] full=new int[10],a=new int[10],b=new int[10],c=new int[10];
    final long[] counts=new long[11];
    long perfectB;
    Cascade(){
        Arrays.fill(full,1023);
        for(int z=0;z<1024;z++){
            boolean goal=Head.good[0][z]&&Head.hits[0][z]>=8||Head.hits[1][z]==8;
            if(goal!=((z&NEED)==NEED&&Integer.bitCount(z&EXTRA)>=3))throw new IllegalStateException("Gate "+z);
        }
    }
    void prep(int[] y){
        setup(y,false);
        for(int i=0;i<10;i++){
            for(int m=1;m<1024;m++){
                if((m&target[i])==0||Integer.bitCount(m)>4)continue;
                long[] row=accept[i][m];Arrays.fill(row,0);
                for(int p=0;p<K;p++)if((m&beat[p][i])==0)row[p>>>6]|=1L<<(p&63);
            }
        }
    }
    int keep(int p,int from,int i,int n){
        int m=0;
        for(int x:ranks[i][p])if((x&from)!=0){m|=x;if(--n==0)break;}
        return m;
    }
    boolean all(int p,int[] from,int[] to,int n){
        int[] higher=beat[p];
        for(int i=0;i<10;i++)if(Integer.bitCount(higher[i]&from[i])>=n)return false;
        for(int i=0;i<10;i++)to[i]=keep(p,from[i],i,n);
        return true;
    }
    String triple(BufferedWriter save)throws Exception{
        Arrays.fill(counts,0);perfectB=0;
        for(int m=0;m<3;m++)for(int p=0;p<K;p++){
            int kept=0;
            for(int i=0;i<10;i++){
                a[i]=keep(p,1023,i,5+m);
                if((target[i]&a[i])!=0)kept|=1<<i;
            }
            if((kept&NEED)!=NEED||Integer.bitCount(kept&EXTRA)<3)continue;
            next:for(int q=0;q<K;q++){
                int left=kept;int[] higher=beat[q];
                for(int bits=kept;bits!=0;bits&=bits-1){
                    int i=Integer.numberOfTrailingZeros(bits);
                    if(Integer.bitCount(higher[i]&a[i])>=2+m){
                        if((NEED>>i&1)!=0)continue next;
                        left^=1<<i;
                    }
                }
                if(Integer.bitCount(left&EXTRA)<3)continue;
                for(int i=0;i<10;i++)b[i]=(left>>i&1)==0?0:keep(q,a[i],i,2+m);
                long[] m0=accept[0][b[0]],m1=accept[1][b[1]],m2=accept[2][b[2]],m3=accept[3][b[3]],m7=accept[7][b[7]];
                long[] m4=accept[4][b[4]],m5=accept[5][b[5]],m6=accept[6][b[6]],m8=accept[8][b[8]],m9=accept[9][b[9]];
                for(int w=0;w<L;w++){
                    long base=m0[w]&m1[w]&m2[w]&m3[w]&m7[w];
                    if(base==0)continue;
                    long h=m5[w],j=m6[w],k=m8[w],t=m9[w];
                    long ok=base&(h&j&(k|t)|k&t&(h|j));
                    if(ok==0)continue;
                    long extra=m4[w],rest=h&j&k&t;
                    counts[10]+=Long.bitCount(ok&extra&rest);
                    counts[9]+=Long.bitCount(ok&(extra^rest));
                    counts[8]+=Long.bitCount(ok&~(extra|rest));
                    perfectB+=Long.bitCount(ok&h&j&t);
                    if(save!=null)for(long v=ok;v!=0;v&=v-1){
                        int bit=Long.numberOfTrailingZeros(v),s=w*64+bit,z=0;
                        for(int i=0;i<10;i++)if((accept[i][b[i]][w]&(1L<<bit))!=0)z|=1<<i;
                        if(!Head.good[0][z])throw new IllegalStateException("Candidate "+z);
                        save.write(id3(p,q,s,m)+","+Head.join(p,q,s,-1,5+m,2+m,1,z,Head.hits[0][z],Head.hits[1][z])+"\n");
                    }
                }
            }
        }
        return counts[8]+","+counts[9]+","+counts[10]+","+perfectB;
    }
    long fourth(BufferedWriter save)throws Exception{
        long count=0;
        for(int p=0;p<K;p++){
            if(!all(p,full,a,6))continue;
            for(int q=0;q<K;q++){
                if(!all(q,a,b,4))continue;
                for(int s=0;s<K;s++){
                    if(!all(s,b,c,2))continue;
                    for(int w=0;w<L;w++){
                        long ok=accept[0][c[0]][w]&accept[1][c[1]][w]&accept[2][c[2]][w]&accept[3][c[3]][w];
                        for(int i=4;i<10&&ok!=0;i++)ok&=accept[i][c[i]][w];
                        if(ok==0)continue;
                        if(save==null)return 1;
                        count+=Long.bitCount(ok);
                        for(long h=ok;h!=0;h&=h-1){
                            int t=w*64+Long.numberOfTrailingZeros(h);
                            save.write(id4(p,q,s,t)+","+Head.join(p,q,s,t,6,4,2,1023,10,8)+"\n");
                        }
                    }
                }
            }
        }
        return count;
    }
    public static void main(String[] args)throws Exception{
        Head.init();var scan=new Cascade();scan.prep(Head.y);
        try(var out=Head.create("candidates.csv")){
            out.write("id,p,q,s,t,w1,w2,w3,bits,A,B\n");
            System.out.println("A8 A9 A10 B8 "+scan.triple(out));
            System.out.println("4 stage A10 B8 "+scan.fourth(out));
        }
        Instant until=Head.end().minusSeconds(90);
        int k=0;
        try(var out=Head.create("cascade-null.csv")){
            out.write("trial,n8,n9,n10,b8,fourPerfect,seconds\n");
            while(Instant.now().isBefore(until)&&k<1024){
                long t=System.nanoTime();
                scan.prep(Head.simulation(k));
                String row=scan.triple(null);
                long best=scan.fourth(null);
                out.write(k+","+row+","+best+","+(System.nanoTime()-t)/1e9+"\n");out.flush();
                if(++k==1||k%256==0)System.out.println(k+" "+Instant.now());
            }
        }
        System.out.println("Finished "+k+" "+Instant.now());
    }
}
