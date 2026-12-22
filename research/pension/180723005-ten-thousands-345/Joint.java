import java.io.*;
import java.nio.file.*;
import java.util.*;

final class Joint {
    final Digits f=new Digits();
    final int[] masks=new int[256*729];
    final Map<Long,int[]> overlap=new HashMap<>();
    void run(PrintWriter out,String[] v) throws Exception{
        long id=Long.parseLong(v[0]);
        int p=Integer.parseInt(v[2]),q=Integer.parseInt(v[3]),s=Integer.parseInt(v[4]);
        int w1=Integer.parseInt(v[5]),w2=Integer.parseInt(v[6]),orig=Integer.parseInt(v[8]);
        if(s<0||!Grid.good[orig])return;
        Arrays.fill(masks,0);
        int[][] a=new int[9][],b=new int[9][],c=new int[9][];
        int[] beat=new int[9];
        for(int i=0;i<10;i++){
            int r=Four.opps[i],z=Four.truth[r],d=Four.y[r];
            f.prefix(Four.y,r);
            for(int k=0;k<9;k++){
                a[k]=f.shift(r,z,p,k-4);
                b[k]=f.shift(r,z,q,k-4);
                c[k]=f.shift(r,z,s,k-4);
            }
            for(int trial=0;trial<256;trial++){
                f.tie(r,z,930000000L+500009L*trial);
                for(int k=0;k<9;k++){
                    int rivals=0;
                    for(int x=0;x<10;x++)
                        if(c[k][x]*16+f.keys[x]>c[k][d]*16+f.keys[d])rivals|=1<<x;
                    beat[k]=rivals;
                }
                for(int j=0;j<9;j++){
                    int m1=Cascade.thin(a[j],f.keys,1023,w1);
                    if((m1>>d&1)==0)continue;
                    for(int l=0;l<9;l++){
                        int m2=Cascade.thin(b[l],f.keys,m1,w2);
                        if((m2>>d&1)==0)continue;
                        int start=trial*729+81*j+9*l;
                        for(int k=0;k<9;k++)if((m2&beat[k])==0)masks[start+k]|=1<<i;
                    }
                }
            }
        }
        int n=0,up=0,both=0,b8=0,b9=0,pair=0,sum=0,sum2=0,lo=10,hi=0,lo2=4,hi2=0;
        int controlUp=0,controlBoth=0,controlSum=0,controlSum2=0;
        for(int j=0;j<masks.length;j++){
            if(j%729==364)continue;
            int z=masks[j],h=Grid.hits[z],t=Grid.twos[z];
            n++;sum+=h;sum2+=t;
            lo=Math.min(lo,h);hi=Math.max(hi,h);lo2=Math.min(lo2,t);hi2=Math.max(hi2,t);
            if(t==4)pair++;
            if(Grid.rise[z])up++;
            if(Grid.good[z]){both++;if(h>=8)b8++;if(h>=9)b9++;}
            if(j/9%9==4){
                if(Grid.rise[z])controlUp++;
                if(Grid.good[z])controlBoth++;
                controlSum+=h;controlSum2+=t;
            }
        }
        if(n!=186368||!Arrays.equals(overlap.get(id),new int[]{controlUp,controlBoth,controlSum,controlSum2}))
            throw new IOException("Overlap mismatch "+id);
        out.println(id+","+Grid.hits[orig]+","+n+","+up+","+both+","+b8+","+b9+","+pair+","+sum+","+sum2+","+lo+","+hi+","+lo2+","+hi2);
    }
    public static void main(String[] args)throws Exception{
        Grid.init();
        var calc=new Joint();
        boolean wide=args.length==1&&args[0].equals("widths");
        try(var out=new PrintWriter(EndingLab.create(wide?"joint-widths.csv":"joint-all.csv"))){
            out.println("id,original,n,up,both,both8,both9,pairFull,sum4,sum2,lo4,hi4,lo2,hi2");
            for(String prefix:wide?List.of("widths-"):List.of("","expanded-","cross-")){
                try(var in=Files.newBufferedReader(Path.of(prefix+"stress.csv"))){
                    in.readLine();
                    for(String line;(line=in.readLine())!=null;){
                        String[] a=line.split(",");
                        if(a[1].equals("2"))calc.overlap.put(Long.parseLong(a[0]),new int[]{Integer.parseInt(a[3]),Integer.parseInt(a[4]),Integer.parseInt(a[8]),Integer.parseInt(a[9])});
                    }
                }
                try(var in=Files.newBufferedReader(Path.of(prefix+"audit.csv"))){
                    in.readLine();
                    for(String line;(line=in.readLine())!=null;)calc.run(out,line.split(","));
                }
                out.flush();
                System.out.println(prefix+"done");
            }
            if(out.checkError())throw new IOException("Write failure");
        }
    }
}
