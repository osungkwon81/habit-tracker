import java.util.*;
import java.nio.file.*;
import java.io.*;

final class Check {
    static final Map<Integer,int[]> expected=new TreeMap<>();
    static int[] order=new int[10];
    static int pick(Tens.Frame frame,int id){
        return id<Cut.BASE?frame.pick(id-Tens.BASE):Cut.pick(frame,id-Cut.BASE,order);
    }
    public static void main(String[] args)throws Exception{
        Tens.inputs();
        for(String line:Files.readAllLines(Path.of("lock.sha256"))){
            String[] s=line.split("  ");
            if(!EndingLab.digest(s[1]).equals(s[0]))throw new IllegalStateException("Changed source");
        }
        for(String name:List.of("roster.csv","cut-roster.csv")){
            try(var reader=Files.newBufferedReader(Path.of(name))){
                reader.readLine();
                for(String line;(line=reader.readLine())!=null;){
                    String[] v=line.split(",");int id=Integer.parseInt(v[0]);
                    int[] counts=new int[16];
                    for(int j=0;j<16;j++)counts[j]=Integer.parseInt(v[15+j]);
                    expected.put(id,counts);
                }
            }
        }
        int[] ids=expected.keySet().stream().mapToInt(z->z).toArray();
        int[][][] hist=new int[257][ids.length][16];
        int[][] picks=new int[ids.length][4];
        int[] h=new int[346];Arrays.fill(h,-1);h[1]=Tens.tens[1];
        var f=new Tens.Frame();
        try(var raw=EndingLab.create("suffixes.csv")){
            raw.write("id,round,answer,one,two,three,four,hit7,hit6\n");
            for(int r=2;r<=345;r++){
                for(int j=0;j<4;j++){
                    int x=Tens.endings[r][j];
                    f.prepare(h,r,x);
                    for(int i=0;i<ids.length;i++)picks[i][j]=10*pick(f,ids[i])+x;
                    if(x==Tens.end[r]){
                        for(int s=1;s<=256;s++){
                            f.tie(900000000L+(s-1)*500009L,r,x);
                            for(int i=0;i<ids.length;i++)if(pick(f,ids[i])==Tens.tens[r])Run.hit(hist[s][i],r);
                        }
                    }
                }
                int answer=Tens.tens[r]*10+Tens.end[r];h[r]=Tens.tens[r];
                for(int i=0;i<ids.length;i++){
                    int seven=0,six=0,mask=0;
                    for(int y:picks[i]){
                        if(y<0||y>=100)throw new IllegalStateException("Invalid suffix");
                        mask|=1<<(y%10);if(y%10==answer%10)seven++;if(y==answer)six++;
                    }
                    if(mask!=Tens.mask[r]||Integer.bitCount(mask)!=4||seven!=(Tens.mask[r]>>Tens.end[r]&1)||six>seven)throw new IllegalStateException("Drift");
                    if(six==1)Run.hit(hist[0][i],r);
                    raw.write(ids[i]+","+r+","+answer+","+Run.join(picks[i])+","+seven+","+six+"\n");
                }
            }
        }
        try(var out=EndingLab.create("ties.csv")){
            out.write("id,seed,"+Run.METRICS+"\n");
            for(int i=0;i<ids.length;i++){
                if(!Arrays.equals(hist[0][i],expected.get(ids[i])))throw new IllegalStateException("Mismatch for "+ids[i]+" "+Run.join(hist[0][i]));
                for(int j=1;j<=256;j++)out.write(ids[i]+","+(j-1)+","+Run.join(hist[j][i])+"\n");
            }
        }
        System.out.println("All "+ids.length+" finalists matched on every aggregate. Four suffixes and 7+ hit identity verified in every round.");
    }
}
