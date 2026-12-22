import java.io.*;
import java.nio.file.*;
import java.util.*;

final class Exact {
    static final int ID=660002719;
    static int[] calculate(Trend tree,int shift){
        int[] path=new int[Batch.LEN];
        var model=tree.rules.get(ID);int cut=tree.cutoff.get(ID);
        if(cut!=2||model.layout!=2)throw new IllegalArgumentException("Unexpected recipe");
        Agreement a=tree.a;
        for(int i=0;i<9;i++)a.offsets[i]=shift+i-4;
        for(int r=2;r<346;r++){
            a.f.history(Data.real,r-1);
            for(int k=0;k<4;k++){
                int idx=Batch.idx(r,k);
                for(int p=1;p<=5;p++){
                    int rule=model.rules[p][k];if(rule==0)continue;
                    int j=(rule-1)/10;
                    a.f.bind(r,k,p,Signals.TIE);
                    a.compute(j&~1);
                    a.encode((j&1)==0?a.up:a.down,j,a.cells[idx][p]);
                }
                path[idx]=tree.predict(ID,r,k);
            }
        }
        return path;
    }
    public static void main(String[] args)throws Exception{
        Data.load();
        var hashes=new HashMap<Integer,String>();
        for(String line:Files.readAllLines(Path.of("agreement.csv"))){
            String[] c=line.split(",");
            if(c[0].equals(""+ID)&&c[2].equals("2"))hashes.put(Integer.valueOf(c[1]),c[26]);
        }
        try(var path=Data.create("exact-paths.csv");var diag=Data.create("exact-sensitivity.csv")){
            path.write("fit,id,round,set1,set2,set3,set4,pair,all\n");
            diag.write("fit,id,shift,p7,p6,p5,p4,p3,p1,f7,f6,f5,f4,f3,f1\n");
            for(int fit:new int[]{282,345}){
                var model=new Trend(fit);
                for(int shift:new int[]{0,-3,-2,-1,1,2,3}){
                    if(fit==282&&shift!=0)continue;
                    var x=calculate(model,shift);var e=new Batch.Evaluation(x);
                    if(shift==0){
                        if(!Batch.digest(x,345).equals(hashes.get(fit)))throw new IOException("Unexpected exact path "+fit);
                        for(int r=2;r<346;r++){
                            int j=Batch.idx(r,0);
                            path.write(Data.join(fit,ID,r,x[j],x[j+1],x[j+2],x[j+3],Data.slot[r]<2?e.levels[r]:0,e.levels[r])+"\n");
                        }
                    }
                    String line=Data.join(fit,ID,shift)+","+Data.join(e.totals[fit==282?3:0]);
                    System.out.println(line);diag.write(line+"\n");
                }
            }
        }
    }
}
