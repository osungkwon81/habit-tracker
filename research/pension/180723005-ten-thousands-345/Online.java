import java.util.*;
import java.io.*;

final class Online {
    static final int K=Digits.K,BASE=275000001;
    static int[] windows={16,52,156,345},top={1,8,32};
    final Digits f=new Digits();
    final byte[][][] predictions=new byte[346][4][K];
    final int[][] totals=new int[20][K],ranking=new int[20][32],keys=new int[4][10];
    final int[] grade=new int[346];
    final int[] bits=new int[60],vote=new int[10],freq=new int[1380];
    void leaders(int i){
        int[] t=totals[i],out=ranking[i];int cap=0;
        Arrays.fill(freq,0);
        for(int v:t){freq[v]++;cap=Math.max(cap,v);}
        int previous=0;
        for(int j=cap;j>=0;j--){int k=freq[j];freq[j]=previous;previous+=k;}
        for(int j=0;j<K;j++){
            int k=freq[t[j]]++;
            if(k<32)out[k]=j;
        }
    }
    void update(int r,int w,int delta){
        if(r<2)return;
        for(int j=0;j<4;j++){
            int matches=0;
            for(int mod=10;mod<=10000&&Four.sets[r][j]%mod==Four.truth[r]%mod;mod*=10)matches++;
            byte[] picks=predictions[r][j];
            for(int p=0;p<K;p++)if(picks[p]==Four.y[r]){
                for(int k=0;k<=matches;k++)totals[w*5+k][p]+=delta;
            }
        }
    }
    void run()throws Exception{
        int pos=0;
        try(var out=EndingLab.create("online-paths.csv")){
            out.write("id,round,set1,set2,set3,set4,hit2,hit4,leadingRule\n");
            for(int r=2;r<=345;r++){
                f.prefix(Four.y,r);
                for(int i=0;i<20;i++)leaders(i);
                for(int j=0;j<4;j++){
                    int z=Four.sets[r][j];f.prepare(r,z);
                    for(int p=0;p<K;p++)predictions[r][j][p]=(byte)f.old.pick(f.s[p],f.s[p],1,0,1023);
                    System.arraycopy(f.keys,0,keys[j],0,10);
                }
                int[][] paths=new int[60][4];
                for(int i=0;i<20;i++)for(int j=0;j<4;j++){
                    Arrays.fill(vote,0);int start=0;
                    for(int k=0;k<3;k++){
                        while(start<top[k])vote[predictions[r][j][ranking[i][start++]]]++;
                        int best=0;
                        for(int d=1;d<10;d++)if(vote[d]*16+keys[j][d]>vote[best]*16+keys[j][best])best=d;
                        paths[3*i+k][j]=best*10000+Four.sets[r][j];
                    }
                }
                for(int i=0;i<60;i++){
                    int pair=0,full=0;
                    for(int j=0;j<4;j++){
                        int x=paths[i][j];
                        if(x%10000!=Four.sets[r][j])throw new IOException("Changed suffix");
                        if(x==Four.y[r]*10000+Four.truth[r]){if(j<2)pair++;full++;}
                    }
                    if(pair>full||full>1||full==1&&Four.b[r]!=4)throw new IOException("Changed tier");
                    if(full==1)bits[i]|=1<<pos;
                    out.write((BASE+i)+","+r+","+Run.join(paths[i])+","+pair+","+full+","+ranking[i/3][0]+"\n");
                }
                for(int w=0;w<4;w++){update(r,w,1);update(r-windows[w],w,-1);}
                if(Four.b[r]==4)pos++;
            }
        }
        int high=0,rise=0,both=0;
        try(var out=EndingLab.create("online.csv")){
            out.write("id,window,criterion,votes,bits,four,two,rise,both\n");
            for(int i=0;i<60;i++){
                int z=bits[i];high=Math.max(high,Grid.hits[z]);rise+=Grid.rise[z]?1:0;both+=Grid.good[z]?1:0;
                out.write((BASE+i)+","+windows[i/15]+","+(i/3%5)+","+top[i%3]+","+z+","+Grid.hits[z]+","+Grid.twos[z]+","+(Grid.rise[z]?1:0)+","+(Grid.good[z]?1:0)+"\n");
            }
        }
        System.out.println("60 sequential methods. Max "+high+", rise "+rise+", both "+both);
    }
    public static void main(String[] args)throws Exception{Grid.init();new Online().run();}
}
