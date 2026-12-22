import java.util.*;
import java.nio.file.*;
import java.security.MessageDigest;
import java.io.*;

final class EndingLab {
    static final int N=EndingSignals.COUNT,BASE=EndingSignals.FIRST;
    static final String HISTORY="../unified-500-345/history.txt";
    static final String SHA="f90e90deada800422683b48f0ed8438b9e4edb76736454834a6cfaff66717c73";
    static final int[] A={1,0,1,1,3,1,1,1}, B={0,1,0,1,1,1,-1,3},
                       C={0,1,1,1,3,1,1,1}, D={1,0,1,0,1,1,-1,3};
    static final int[] S={0,1,2,3,4,5,10005};
    static final String[] FILES={"plan.json","EndingSignals.java","EndingLab.java","Real.java","Calibrate.java",HISTORY};
    final EndingSignals signals=new EndingSignals();
    final int[] left=new int[10], right=new int[10];
    final int[] total=new int[N], selected=new int[N], loss=new int[N];
    final long[] h1=new long[N], h2=new long[N];
    final int[] past=new int[345];
    static String digest(String path)throws Exception{
        return HexFormat.of().formatHex(MessageDigest.getInstance("SHA-256").digest(Files.readAllBytes(Path.of(path))));
    }
    static BufferedWriter create(String name)throws IOException{
        return Files.newBufferedWriter(Path.of(name),StandardOpenOption.CREATE_NEW);
    }
    static int[] read(int n)throws Exception{
        int[] values=new int[n];
        if(!digest(HISTORY).equals(SHA))throw new IOException("History mismatch");
        try(var src=Files.newBufferedReader(Path.of(HISTORY))){
            src.readLine();
            for(int i=0;i<n;i++){
                var row=src.readLine().split("\\s+");
                if(Integer.parseInt(row[0])!=i+1||!row[2].matches("[0-9]{6}"))throw new IOException("Bad round");
                values[i]=row[2].charAt(5)-'0';
            }
            if(n==345&&src.readLine()!=null)throw new IOException("Extra round");
        }
        return values;
    }
    static int group(int i){return 2*(i/(N/16))+i%2;}
    static int best(int[] scores,int[] indexes){
        int win=indexes[0];
        for(int x:indexes)if(scores[x]>scores[win]||scores[x]==scores[win]&&x<win)win=x;
        return win;
    }
    static int[] leaders(int[] scores){
        int[] g=new int[32];Arrays.fill(g,-1);
        for(int i=0;i<scores.length;i++){
            int f=group(i);
            if(g[f]<0||scores[i]>scores[g[f]])g[f]=i;
        }
        return g;
    }
    // Low nibble is the first digit removed. First three removals go from 10 to 7,
    // then three more to 4. Tie keys are unique and shared across both layouts.
    void rank(int[] a,int[] b,int mode){
        int u=A[mode],v=B[mode],w=C[mode],z=D[mode];
        for(int x=0;x<10;x++){
            int extra=(signals.order[x]<<4)+x;
            left[x]=((u*a[x]+v*b[x])<<8)+extra;
            if(mode<4)right[x]=((w*a[x]+z*b[x])<<8)+extra;
        }
        Arrays.sort(left);
        if(mode<4)Arrays.sort(right);
    }
    int eliminate(int mode,int forced){
        int first,second,third;
        if(forced<0){
            first=left[0]&15;second=left[1]&15;third=left[2]&15;
        }else{
            first=forced;
            int j=(left[0]&15)==forced?1:0;
            second=left[j++]&15;
            third=left[(left[j]&15)==forced?j+1:j]&15;
        }
        int code=first|(second<<4)|(third<<8);
        int mask=(1<<first)|(1<<second)|(1<<third);
        if(mode>=4&&forced<0)return code|((left[3]&15)<<12)|((left[4]&15)<<16)|((left[5]&15)<<20);
        int[] list=mode<4?right:left;
        int j=mode<4?0:2;
        for(int shift=12;shift<24;){
            int x=list[j++]&15;
            if(((mask>>x)&1)==0){
                code|=x<<shift;
                shift+=4;
            }
        }
        return code;
    }
    int one(int id){
        int p=id/128,j=id/16%8,m=id/2%8;
        rank(signals.score[p],signals.score[EndingSignals.secondary(p,j)],m);
        return eliminate(m,id%2==0?signals.last:-1);
    }
    static int survived(int x,int y){
        for(int pos=0;pos<6;pos++,x>>>=4)if((x&15)==y)return pos;
        return 6;
    }
    void account(int id,int code,int y,boolean audit){
        int alive=survived(code,y);
        total[id]+=S[alive];
        if(audit){
            h1[id]=(h1[id]^code)*0x100000001b3L;
            h2[id]=Long.rotateLeft(h2[id]+code+0x739b7fa3142b2e21L,19)*0x9e3779b97f4a7c15L;
            loss[id]=alive;
        }
    }
    void predict(int y,boolean audit){
        int i=0;
        for(int p=0;p<EndingSignals.FEATURES;p++)for(int j=0;j<8;j++){
            int[] a=signals.score[p],b=signals.score[EndingSignals.secondary(p,j)];
            for(int m=0;m<8;m++){
                rank(a,b,m);
                int forced=eliminate(m,signals.last),free=eliminate(m,-1);
                account(i++,forced,y,audit);
                account(i++,free,y,audit);
            }
        }
    }
    void start(int[] values){
        Arrays.fill(past,-1);System.arraycopy(values,0,past,0,17);
        Arrays.fill(total,0);Arrays.fill(h1,0);Arrays.fill(h2,0);
    }
    void through(int[] values,int lo,int hi,boolean audit){
        for(int r=lo;r<=hi;r++){
            if(past[r-1]!=-1)throw new IllegalStateException("Answer present");
            signals.prepare(past,r);
            predict(values[r-1],audit);
            past[r-1]=values[r-1];
        }
    }
}
