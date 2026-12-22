import java.io.*;
import java.nio.file.*;
import java.util.*;
import java.security.*;

final class Export {
    static final long[] ids={65425947030636L,48186972924L,25235368854L,47404006140L,6698801916L,372080540L};
    public static void main(String[]args)throws Exception{
        Head.init();var all=Cases.read();
        var refs=new HashMap<String,String>();
        try(var in=Files.newBufferedReader(Path.of("audit.csv"))){
            in.readLine();
            for(String line;(line=in.readLine())!=null;){
                String[] a=line.split(",");
                for(long id:ids)if(Long.parseLong(a[1])==id)refs.put(a[0]+"-"+a[1],a[7]);
            }
        }
        int[][] values=new int[Head.K][10];var f=new Head();
        int[] row=new int[4];
        int[][] stages=new int[4][4];
        int[] path=new int[4];
        int n=0;
        try(var out=Head.create("finalists.csv")){
            out.write("arm,id,round,set1,set2,set3,set4,best2,best4,stage11,stage12,stage13,stage14,stage21,stage22,stage23,stage24,stage31,stage32,stage33,stage34,stage41,stage42,stage43,stage44\n");
            for(int arm=0;arm<2;arm++)for(long id:ids){
                var digest=MessageDigest.getInstance("SHA-256");
                var rule=new Policy(id);var old=all.get(id);
                if(old!=null&&(!Arrays.equals(rule.rules,old.p)||!Arrays.equals(rule.width,old.w)))
                    throw new IOException("Code drift "+id);
                int ix=0,hits=0;
                for(int r=2;r<Head.N;r++){
                    for(int k=0;k<4;k++){
                        int suffix=Head.sets[arm][r][k];f.bind(Head.y,r,suffix);
                        Arrays.fill(path,0);
                        int d=rule.predict(f,Head.tie(r,suffix,Head.NORMAL),values,path);
                        row[k]=d*100000+suffix;digest.update((byte)d);
                        int prev=1023;
                        for(int j=0;j<4;j++){
                            if(j<rule.width.length&&((path[j]&prev)!=path[j]||Integer.bitCount(path[j])!=rule.width[j]||(path[j]>>d&1)!=1))
                                throw new IOException("Survivor error "+r);
                            stages[j][k]=prev=path[j];
                        }
                    }
                    int a=Cases.verify(r,arm,row,2),b=Cases.verify(r,arm,row,4);
                    if(b==6)hits|=1<<ix;
                    if(Head.prior[0][r][1]==5)ix++;
                    out.write(arm+","+id+","+r+","+Head.join(row)+","+Head.join(a,b));
                    for(int[] v:stages)out.write(","+Head.join(v));
                    out.write("\n");n++;
                }
                if(hits!=((old==null?719:old.bits)&Head.eligible[arm]))throw new IOException("Mismatch "+id);
                if(old!=null&&!HexFormat.of().formatHex(digest.digest()).equals(refs.get(arm+"-"+id)))throw new IOException("Changed path");
            }
        }
        System.out.println("Matched "+n+" rows with verified output and stage membership");
    }
}
