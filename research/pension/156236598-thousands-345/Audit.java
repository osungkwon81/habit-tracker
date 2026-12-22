import java.util.*;
import java.io.*;
import java.nio.file.*;

final class Audit {
    final TreeMap<Integer,Integer> ref=new TreeMap<>();
    final Signals s=new Signals();
    static int pick(int id,int[] a,int[] b,int[] keys){
        int best=-1,value=Integer.MIN_VALUE;
        for(int j=0;j<10;j++){
            int better=0;
            if(id>=Signals.CUT){
                for(int k=0;k<10;k++)if(a[k]>a[j]||a[k]==a[j]&&keys[k]>keys[j])better++;
                if(better>=Signals.width(id))continue;
            }
            int t=(Signals.u(id)*a[j]+Signals.v(id)*b[j])*16+keys[j];
            if(t>value){value=t;best=j;}
        }
        return best;
    }
    static int[][] sensitivity(int[] ids,int[] y){
        var f=new Signals();
        int[][] bits=new int[ids.length][337];
        for(int i=0;i<13;i++){
            int r=Three.opps[i],z=Three.suffix[r];
            f.prefix(y,r);f.prepare(r,z);
            for(int j=0;j<ids.length;j++){
                int id=ids[j];
                int[][] first=new int[9][],second=new int[9][];
                for(int k=0;k<9;k++){
                    first[k]=f.shift(r,z,Signals.p(id),k-4);
                    second[k]=f.shift(r,z,Signals.q(id),k-4);
                }
                for(int k=0;k<81;k++){
                    int choice=pick(id,first[k/9],second[k%9],f.keys);
                    if(k==40&&choice!=f.pick(id))throw new IllegalStateException("Rank mismatch");
                    if(choice==y[r])bits[j][k]|=1<<i;
                }
            }
            for(int k=0;k<256;k++){
                f.core.tie(r,z,920000000L+500009L*k);
                for(int j=0;j<ids.length;j++)if(f.pick(ids[j])==y[r])bits[j][81+k]|=1<<i;
            }
        }
        return bits;
    }
    static int[] stats(int[] v,int from,int to){
        int lo=14,hi=0,rise=0,both=0,total=0;
        for(int j=from;j<to;j++)if(j!=40){
            int k=Integer.bitCount(v[j]);lo=Math.min(lo,k);hi=Math.max(hi,k);
            total+=k;
            if(Search.level[v[j]]>0)rise++;
            if(Search.level[v[j]]>1)both++;
        }
        return new int[]{rise,both,lo,hi,total};
    }
    void run()throws Exception{
        Search.init();
        for(String name:new String[]{"blend-candidates.csv","stage-candidates.csv","later.csv"}){
            try(var in=Files.newBufferedReader(Path.of(name))){
                in.readLine();
                for(String line;(line=in.readLine())!=null;){
                    String[] v=line.split(",");
                    int id=Integer.parseInt(v[0]),mask=Integer.parseInt(v[12]);
                    if(!Search.row(id,mask).equals(line))throw new IOException("Setting mismatch");
                    if(ref.containsKey(id)&&ref.get(id)!=mask)throw new IOException("Mask conflict");
                    ref.put(id,mask);
                }
            }
        }
        int[] ids=ref.keySet().stream().mapToInt(x->x).toArray();
        int[][] paths=new int[ids.length][4],cuts=new int[ids.length][4];
        int[] kept=new int[ids.length],issued=new int[ids.length];
        int slot=0;
        try(var out=new BufferedWriter(new OutputStreamWriter(new java.util.zip.GZIPOutputStream(Files.newOutputStream(Path.of("paths.csv.gz"),StandardOpenOption.CREATE_NEW)),java.nio.charset.StandardCharsets.UTF_8))){
            out.write("id,round,set1,set2,set3,set4,keep1,keep2,keep3,keep4,seven,six,five,four\n");
            for(int r=2;r<=345;r++){
                s.prefix(Three.digits,r);
                for(int k=0;k<4;k++){
                    int z=Three.sets[r][k];s.prepare(r,z);
                    for(int j=0;j<ids.length;j++){
                        int id=ids[j];
                        int[] a=s.scores[Signals.p(id)],b=s.scores[Signals.q(id)];
                        int mask=cuts[j][k]=s.shortlist(a,Signals.width(id));
                        int d=s.pick(a,b,Signals.u(id),Signals.v(id),mask);
                        if(d<0||d>9||(mask>>d&1)==0||Integer.bitCount(mask)!=Signals.width(id))throw new IOException("Invalid digit");
                        paths[j][k]=d*1000+z;
                        if(z==Three.suffix[r]&&(mask>>Three.digits[r]&1)==1)kept[j]|=1<<slot;
                    }
                }
                for(int j=0;j<ids.length;j++){
                    int a=0,b=0,c=0,d=0;
                    for(int k=0;k<4;k++){
                        int v=paths[j][k];
                        if(v%1000!=Three.sets[r][k])throw new IOException("Changed triple");
                        if(v%10==Tens.end[r])a++;
                        if(v%100==Fixed.suffix[r])b++;
                        if(v%1000==Three.suffix[r])c++;
                        if(v==1000*Three.digits[r]+Three.suffix[r])d++;
                    }
                    if(a!=Fixed.seven[r]||b!=Fixed.six[r]||c!=Three.five[r]||d>c)throw new IOException("Rank mismatch");
                    if(d==1)issued[j]|=1<<slot;
                    out.write(ids[j]+","+r+","+Run.join(paths[j])+","+Run.join(cuts[j])+","+a+","+b+","+c+","+d+"\n");
                }
                slot+=Three.five[r];
            }
        }
        int[][] variants=sensitivity(ids,Three.digits);
        try(var out=EndingLab.create("audit.csv")){
            out.write("id,hits,bits,level,kept,shortBits,tieRise,tieBoth,tieLo,tieHi,tieTotal,winRise,winBoth,winLo,winHi,winTotal\n");
            for(int j=0;j<ids.length;j++){
                int id=ids[j],z=ref.get(id);
                if(z!=variants[j][40]||z!=issued[j]||(z&kept[j])!=z)throw new IOException("Mismatched "+id);
                out.write(id+","+Integer.bitCount(z)+","+z+","+Search.level[z]+","+Integer.bitCount(kept[j])+","+kept[j]+","+Run.join(stats(variants[j],81,337))+","+Run.join(stats(variants[j],0,81))+"\n");
            }
        }
        System.out.println(ids.length+" settings, 344 draws, all four sets retained every suffix. All hit masks verified.");
    }
    public static void main(String[] args)throws Exception{new Audit().run();}
}
