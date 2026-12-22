import java.util.*;
import java.nio.file.*;
import java.io.*;
import java.util.zip.GZIPInputStream;

// Reconstruct remaining strict candidates, without changing the chosen history group.
final class Qualifiers {
    public static void main(String[] args)throws Exception{
        Fine.enroll();
        int best=Integer.parseInt(Files.readAllLines(Path.of("fine-summary.csv")).get(1).split(",")[4]);
        var extra=new TreeMap<Integer,int[]>();
        try(var file=new BufferedReader(new InputStreamReader(new GZIPInputStream(Files.newInputStream(Path.of("fine-scores.csv.gz")))))){
            file.readLine();
            for(String line;(line=file.readLine())!=null;){
                var u=line.split(",");
                if(Integer.parseInt(u[1])<=180)continue;
                int[] v=new int[17];for(int j=0;j<17;j++)v[j]=Integer.parseInt(u[j+1]);
                int i=Integer.parseInt(u[0])-Fine.BASE;
                if(Fine.enough(v)&&i/8!=(best-Fine.BASE)/8)extra.put(i,v);
            }
        }
        var h=new Inputs();int[] draws=EndingLab.read(345);
        try(var out=EndingLab.create("extra-paths.csv");var cfg=EndingLab.create("extra-checked.csv");var ties=EndingLab.create("extra-ties.csv")){
            out.write("id,round,prev,y,s9,s8,s7,s6,s5,s4\n");
            cfg.write(Fine.HEADER+","+Trial.SCORE+",q1,q2,q3,q4\n");
            ties.write("id,seed,"+Trial.SCORE+",q1,q2,q3,q4\n");
            for(int k=-1;k<256;k++){
                h.fill(draws,2,345,k<0?EndingSignals.TIE:400000000L+1013L*k,null);
                int[][] scores=new int[extra.size()][17];
                for(int r=2;r<=345;r++){
                    var d=new Fine.Round(h.draws[r]);int j=0;
                    for(int i:extra.keySet()){
                        long p=d.predict(Fine.rules[i]);Fine.record(scores[j++],r,p,draws[r-1]);
                        if(k==-1){
                            out.write((Fine.BASE+i)+","+r+","+draws[r-2]+","+draws[r-1]);
                            for(int n=9;n>=4;n--)out.write(","+Inputs.set(p,n));
                            out.write("\n");
                        }
                    }
                }
                int j=0;
                for(int i:extra.keySet()){
                    int[] v=scores[j++];
                    if(k==-1){
                        if(!Arrays.equals(v,extra.get(i)))throw new IllegalStateException("Path mismatch");
                        cfg.write(Fine.rules[i].settings()+","+Trial.joined(v)+"\n");
                    }else ties.write((Fine.BASE+i)+","+k+","+Trial.joined(v)+"\n");
                }
            }
        }
        System.out.println("Checked "+extra.size()+" additional strict settings");
    }
}
