import java.util.*;
import java.nio.file.*;
import java.time.Instant;
import java.io.*;
import static java.nio.file.StandardOpenOption.CREATE_NEW;

public final class Real {
    static final int N=EndingLab.N,BASE=EndingLab.BASE;
    static final String FORMAT="id,group,window,mode,reverse,second,window2,mode2,reverse2,layout,force";
    static final EndingLab engine=new EndingLab();
    static int[] save(String name,int len,int[] early)throws Exception{
        int[] score=engine.total, winners=EndingLab.leaders(score);
        int[] table=new int[N*2];
        int[] frequency=new int[len+1];int[][] freq=new int[2][len+1];
        int[] unique=new int[2],above=new int[2],best={0,1};
        int both=0;
        for(int i=0;i<N;i++){
            int bucket=(int)(engine.h1[i]^(engine.h2[i]>>>32))&(table.length-1);
            while(table[bucket]!=0){
                int j=table[bucket]-1;
                if(engine.h1[i]==engine.h1[j]&&engine.h2[i]==engine.h2[j]){
                    if(score[i]!=score[j])throw new IllegalStateException("Hash collision");
                    break;
                }
                bucket=(bucket+1)&(table.length-1);
            }
            if(table[bucket]!=0)continue;
            table[bucket]=i+1;
            int arm=i%2, hits=score[i]/10000;
            frequency[hits]++;freq[arm][hits]++;unique[arm]++;
            if(hits*2>len)above[arm]++;
            if(score[i]>score[best[arm]])best[arm]=i;
            if(early!=null&&early[i]*2/10000>=139&&early[i]/10000>=70&&(score[i]-early[i])/10000>=95)both++;
        }
        try(var out=EndingLab.create(name+"-histogram.csv")){
            out.write("hits,unique,forced,free\n");
            for(int j=0;j<=len;j++)out.write(j+","+frequency[j]+","+freq[0][j]+","+freq[1][j]+"\n");
        }
        int top=EndingLab.best(score,winners);
        try(var out=EndingLab.create(name+".csv")){
            out.write(FORMAT+",four,sum5to9,hash1,hash2\n");
            for(int i:winners)out.write(EndingSignals.describe(i)+","+score[i]/10000+","+score[i]%10000+","+
                Long.toHexString(engine.h1[i])+","+Long.toHexString(engine.h2[i])+"\n");
        }
        String data=name+" "+len+" "+(BASE+top)+" "+score[top]/10000+" "+unique[0]+" "+unique[1]+" "+
            above[0]+" "+above[1]+" "+both+" "+Instant.now()+"\n";
        Files.writeString(Path.of(name+"-counts.txt"),data,CREATE_NEW);
        System.out.print(data);
        return winners;
    }
    static void replay(int[] values,int[] first,int[] later)throws Exception{
        var roster=new LinkedHashSet<Integer>();
        for(int i:first)roster.add(i);
        for(int i:later)roster.add(i);
        int[] seen=new int[roster.size()];
        long[] a=new long[seen.length],b=new long[seen.length];
        int[] input=new int[345];Arrays.fill(input,-1);input[0]=values[0];
        var ties=new int[256][seen.length][3];
        try(var out=EndingLab.create("paths.csv")){
            out.write("id,round,previous,actual,removed,final4,alive\n");
            for(int r=2;r<=345;r++){
                var f=engine.signals;
                if(input[r-1]!=-1)throw new IllegalStateException();
                f.prepare(input,r);
                int j=0;
                for(int i:roster){
                    int z=engine.one(i),mask=1023;
                    var removed=new StringBuilder();var keep=new StringBuilder();
                    for(int k=0;k<6;k++){
                        int x=(z>>>(k*4))&15;
                        if(x>9||(mask&(1<<x))==0)throw new IllegalStateException("Invalid ranking");
                        mask^=1<<x;removed.append(x);
                    }
                    for(int x=0;x<10;x++)if((mask&(1<<x))!=0)keep.append(x);
                    if((i%2==0&&(z&15)!=f.last)||keep.length()!=4)throw new IllegalStateException("Invalid set");
                    int y=values[r-1],alive=EndingLab.survived(z,y);
                    if((alive==6)!=((mask&(1<<y))!=0))throw new IllegalStateException();
                    out.write((BASE+i)+","+r+","+f.last+","+y+","+removed+","+keep+","+alive+"\n");
                    if(r>=18){
                        seen[j]+=EndingLab.S[alive];
                        a[j]=(a[j]^z)*0x100000001b3L;
                        b[j]=Long.rotateLeft(b[j]+z+0x739b7fa3142b2e21L,19)*0x9e3779b97f4a7c15L;
                    }
                    j++;
                }
                if(r>=18)for(int t=0;t<ties.length;t++){
                    f.tie(r,400000000L+1013L*t);
                    int slot=0;
                    for(int i:roster){
                        int z=engine.one(i);
                        if(EndingLab.survived(z,values[r-1])==6){
                            ties[t][slot][0]++;ties[t][slot][r<=156?1:2]++;
                        }
                        slot++;
                    }
                }
                input[r-1]=values[r-1];
            }
        }
        try(var out=EndingLab.create("ties.csv")){
            out.write("id,seedIndex,all,early,later\n");
            int j=0;
            for(int i:roster){
                if(seen[j]!=engine.total[i]||a[j]!=engine.h1[i]||b[j]!=engine.h2[i])throw new IllegalStateException("Replay mismatch");
                for(int s=0;s<ties.length;s++){
                    int[] v=ties[s][j];
                    out.write((BASE+i)+","+s+","+v[0]+","+v[1]+","+v[2]+"\n");
                }
                j++;
            }
        }
    }
    public static void main(String[] args)throws Exception{
        long start=System.nanoTime();
        int[] past=EndingLab.read(156);
        engine.start(past);engine.through(past,18,156,true);
        int[] first=save("locked",139,null);
        int[] early=engine.total.clone();
        var hashes=new StringBuilder();
        for(String file:EndingLab.FILES)hashes.append(EndingLab.digest(file)).append("  ").append(file).append('\n');
        for(String file:List.of("locked.csv","locked-counts.txt","locked-histogram.csv"))
            hashes.append(EndingLab.digest(file)).append("  ").append(file).append('\n');
        Files.writeString(Path.of("selection.sha256"),hashes,CREATE_NEW);
        int[] values=EndingLab.read(345);
        engine.through(values,157,345,true);
        int[] later=save("retrospective",328,early);
        replay(values,first,later);
        System.out.printf(Locale.ROOT,"Completed in %.2fs%n",(System.nanoTime()-start)/1e9);
    }
}
