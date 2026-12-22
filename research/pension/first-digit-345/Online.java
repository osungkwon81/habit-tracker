import java.io.*;
import java.util.*;
import java.util.zip.*;
import java.nio.file.*;

final class Online {
    static final int K=Head.K;
    static final int[] windows={16,52,156,345},widths={1,8,32};
    final Head f=new Head();
    final int[] v=new int[10],buckets=new int[4*345+1],lead=new int[32],tally=new int[10];
    final int[][] keys=new int[4][],points=new int[24][K];
    final byte[][][] digits=new byte[346][4][K];
    final int[][] matches=new int[346][4],issued=new int[72][4];
    final int[] hits=new int[72];
    void update(int r,int w,int change){
        if(r<2)return;
        for(int k=0;k<4;k++){
            byte[] picks=digits[r][k];
            for(int p=0;p<K;p++)if(picks[p]==Head.y[r]){
                for(int d=0;d<=matches[r][k];d++)points[6*w+d][p]+=change;
            }
        }
    }
    void winners(int idx){
        int[] score=points[idx];int high=0;
        Arrays.fill(buckets,0);
        for(int x:score){buckets[x]++;high=Math.max(high,x);}
        int n=0;
        for(int i=high;i>=0;i--){int m=buckets[i];buckets[i]=n;n+=m;}
        int total=0;
        for(int p=0;p<K&&total<32;p++){
            int x=score[p];
            if(buckets[x]<32){
                int index=buckets[x]++;
                lead[index]=p;total++;
            }
        }
    }
    void run(int arm,BufferedWriter out,BufferedWriter records)throws Exception{
        int event=0;
        for(int r=2;r<Head.N;r++){
            for(int k=0;k<4;k++){
                int z=Head.sets[arm][r][k];f.bind(Head.y,r,z);
                keys[k]=Head.tie(r,z,Head.NORMAL);
                for(int p=0;p<K;p++){
                    f.eval(p,0,v);
                    digits[r][k][p]=(byte)Integer.numberOfTrailingZeros(Head.select(v,keys[k],1023,1));
                }
            }
            for(int j=0;j<24;j++){
                winners(j);
                for(int k=0;k<4;k++){
                    Arrays.fill(tally,0);int prev=0;
                    for(int l=0;l<3;l++){
                        for(int i=prev;i<widths[l];i++)tally[digits[r][k][lead[i]]]++;
                        prev=widths[l];
                        int d=Integer.numberOfTrailingZeros(Head.select(tally,keys[k],1023,1));
                        issued[3*j+l][k]=d*100000+Head.sets[arm][r][k];
                    }
                }
            }
            for(int p=0;p<72;p++){
                int a=Cases.verify(r,arm,issued[p],2),b=Cases.verify(r,arm,issued[p],4);
                if(b==6)hits[p]|=1<<event;
                records.write(Head.join(arm,500000001+p,r)+","+Head.join(issued[p])+","+Head.join(a,b)+"\n");
            }
            if(Head.prior[0][r][1]==5)event++;
            for(int k=0;k<4;k++)matches[r][k]=Math.min(5,Cases.match(Head.sets[arm][r][k],Head.suffix[r]));
            for(int w=0;w<4;w++){
                update(r,w,1);update(r-windows[w],w,-1);
            }
        }
        for(int p=0;p<72;p++){
            int z=hits[p];
            out.write(Head.join(arm,500000001+p,windows[p/18],p/3%6,widths[p%3],z,Integer.bitCount(z&139),Integer.bitCount(z),Head.rise[arm][z]?1:0,Head.good[arm][z]?1:0)+"\n");
        }
    }
    public static void main(String[]args)throws Exception{
        Head.init();
        try(var out=Head.create("online.csv");var rec=new BufferedWriter(new OutputStreamWriter(new GZIPOutputStream(Files.newOutputStream(Path.of("online-paths.csv.gz"),StandardOpenOption.CREATE_NEW))))){
            out.write("arm,id,window,suffix,voters,bits,pair,all,rise,good\n");
            rec.write("arm,id,round,set1,set2,set3,set4,best2,best4\n");
            for(int arm=0;arm<2;arm++)new Online().run(arm,out,rec);
        }
        System.out.println("Online histories complete");
    }
}
