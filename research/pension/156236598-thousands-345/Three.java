import java.util.*;
import java.io.*;
import java.nio.file.*;

final class Three {
    static final String prior="../90621369-hundreds-345/forward.csv";
    static final int[][] sets=new int[346][4];
    static final int[] suffix=new int[346],digits=new int[346],five=new int[346],opps=new int[13],counts=new int[16];
    static void load()throws Exception{
        Fixed.load();
        if(!EndingLab.digest(prior).equals("f8f8fc833c9c2bd45b62e983f785ae330f1f4d0f8cd902d03cfc4f9fcddd8278"))throw new IOException("Changed reference");
        var data=Files.readAllLines(Path.of(EndingLab.HISTORY));
        for(int r=1;r<=345;r++){
            digits[r]=data.get(r).split("\\s+")[2].charAt(2)-48;
            suffix[r]=Fixed.real[r]*100+Fixed.suffix[r];
        }
        var f=new Features();int[] h=new int[346];Arrays.fill(h,-1);h[1]=Fixed.real[1];
        int next=2,n=0;
        for(String line:Files.readAllLines(Path.of(prior)))if(line.startsWith("156236598,")){
            String[] a=line.split(",");int r=Integer.parseInt(a[1]);
            if(next++!=r)throw new IOException("Missing round");
            int seven=0,six=0;
            for(int j=0;j<4;j++){
                int z=Fixed.sets[r][j];f.prepare(h,r,z);
                int cut=f.mask(156236598),d=f.choose(156236598,cut);
                int y=sets[r][j]=100*d+z;
                if(y!=Integer.parseInt(a[2+j])||cut!=Integer.parseInt(a[6+j]))throw new IOException("Triple mismatch "+r);
                if(y==suffix[r])five[r]++;
                if(y%100==Fixed.suffix[r])six++;
                if(y%10==Tens.end[r])seven++;
            }
            h[r]=Fixed.real[r];
            if(seven!=Fixed.seven[r]||six!=Fixed.six[r]||five[r]>six||seven!=Integer.parseInt(a[10])||six!=Integer.parseInt(a[11])||five[r]!=Integer.parseInt(a[12]))throw new IOException("Rank mismatch "+r);
            if(five[r]==1){opps[n++]=r;Run.hit(counts,r);}
        }
        if(next!=346||n!=13||counts[0]!=13||counts[6]+counts[7]+counts[8]!=10)throw new IOException("No baseline");
    }
    public static void main(String[] args)throws Exception{
        load();
        try(var out=EndingLab.create("fixed.csv")){
            out.write("round,triple1,triple2,triple3,triple4,seven,six,five\n");
            for(int r=2;r<=345;r++)out.write(r+","+Run.join(sets[r])+","+Fixed.seven[r]+","+Fixed.six[r]+","+five[r]+"\n");
        }
        System.out.println("1376 triples verified. 7+ "+Run.join(Fixed.base)+" 6+ "+Run.join(Fixed.totals)+" 5+ "+Run.join(counts)+" eligible "+Run.join(opps));
    }
}
