import java.nio.file.*;
import java.util.*;

// Reconstruct all the actual removal steps from rankings, independently of the
// fast bit-count comparison used in the search. Only grade a finished ranking.
public final class TrendReplay {
    static final int[] a=new int[10],b=new int[10];
    static void order(EndingSignals f,int p,int[] result){
        for(int j=0;j<10;j++)result[j]=(f.score[p][j]<<8)+(f.order[j]<<4)+j;
        Arrays.sort(result);
    }
    static int path(EndingSignals f,int idx){
        order(f,Trend.first(idx),a);
        order(f,Trend.second(idx),b);
        int z=0,mask=0,count=0;
        if(idx%2==0){z=f.last;mask=1<<f.last;count=1;}
        for(int step=0;step<2;step++){
            int until=step==0?10-Trend.switchAt(idx):6;
            for(int k=0;count<until;k++){
                int digit=(step==0?a:b)[k]&15;
                if((mask&(1<<digit))==0){
                    z|=digit<<(4*count++);
                    mask|=1<<digit;
                }
            }
        }
        return z;
    }
    public static void main(String[] args)throws Exception{
        for(String line:Files.readAllLines(Path.of("trend-lock.sha256"))){
            String[] parts=line.split("  ");
            if(!EndingLab.digest(parts[1]).equals(parts[0]))throw new IllegalStateException("Source changed");
        }
        var ids=new LinkedHashMap<Integer,int[]>();
        var passing=new HashSet<Integer>();
        var table=Files.readAllLines(Path.of("trend-roster.csv"));
        for(int k=1;k<table.size();k++){
            String[] s=table.get(k).split(",");
            int id=Integer.parseInt(s[0])-Trend.BASE;
            if(!table.get(k).startsWith(Trend.info(id)+","))throw new IllegalStateException("Unknown config");
            int[] stats=new int[9];for(int j=0;j<9;j++)stats[j]=Integer.parseInt(s[14+j]);
            ids.put(id,stats);if("1".equals(s[13]))passing.add(id);
        }
        int n=ids.size();
        int[][] hits=new int[n][9];int[][][] sensitivity=new int[256][n][9];
        int[] draws=EndingLab.read(345),past=new int[345];Arrays.fill(past,-1);past[0]=draws[0];
        EndingSignals f=new EndingSignals();
        Map<Integer,StringBuilder> paths=new HashMap<>(),sets=new HashMap<>();
        for(int id:passing){paths.put(id,new StringBuilder());sets.put(id,new StringBuilder());}
        try(var out=EndingLab.create("trend-paths.csv")){
            out.write("id,round,previous,actual,removed,final4,alive\n");
            for(int r=2;r<=345;r++){
                f.prepare(past,r);int j=0;
                for(int id:ids.keySet()){
                    int code=path(f,id);
                    var removed=new StringBuilder();var keep=new StringBuilder();
                    int mask=0;
                    for(int z=0;z<6;z++){
                        int digit=(code>>>(4*z))&15;mask|=1<<digit;removed.append(digit);
                    }
                    for(int x=0;x<10;x++)if((mask&(1<<x))==0)keep.append(x);
                    if(keep.length()!=4||id%2==0&&(code&15)!=f.last)throw new IllegalStateException("Bad path");
                    int y=draws[r-1];
                    int where=removed.indexOf(""+y);
                    if(where<0)where=6;
                    if(r>=18&&where==6)increment(hits[j],r);
                    if(r>=18&&passing.contains(id)){
                        paths.get(id).append(removed);
                        sets.get(id).append(keep);
                    }
                    out.write((Trend.BASE+id)+","+r+","+f.last+","+y+","+removed+","+keep+","+where+"\n");
                    j++;
                }
                if(r>=18)for(int t=0;t<256;t++){
                    f.tie(r,400000000L+1013L*t);
                    int pos=0;
                    for(int id:ids.keySet()){
                        int z=path(f,id);
                        if(EndingLab.survived(z,draws[r-1])==6)increment(sensitivity[t][pos],r);
                        pos++;
                    }
                }
                past[r-1]=draws[r-1];
            }
        }
        try(var out=EndingLab.create("trend-ties.csv")){
            int j=0;
            out.write("id,seedIndex,all,later,b1,b2,b3,b4,t1,t2,t3\n");
            for(var item:ids.entrySet()){
                if(!Arrays.equals(hits[j],item.getValue()))throw new IllegalStateException("Reconstruction "+item.getKey());
                for(int s=0;s<256;s++){
                    out.write((Trend.BASE+item.getKey())+","+s);
                    for(int v:sensitivity[s][j])out.write(","+v);
                    out.write("\n");
                }
                j++;
            }
        }
        System.out.println(n+" verified paths, "+passing.size()+" meet trend rule; "+
            paths.values().stream().map(Object::toString).distinct().count()+" unique stage paths and "+
            sets.values().stream().map(Object::toString).distinct().count()+" unique final sequences");
    }
    static void increment(int[] z,int r){
        z[0]++;
        z[2+(r-18)/82]++;
        if(r>=157){z[1]++;z[6+(r-157)/63]++;}
    }
}
