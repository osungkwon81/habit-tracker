import java.nio.file.*;
import java.util.*;
import java.io.*;

final class Fixed {
    static final String SOURCE="../78073164-tens-345/suffixes.csv";
    static final int[][] sets=new int[346][4];
    static final int[] seven=new int[346],six=new int[346],real=new int[346],suffix=new int[346];
    static final int[] rounds=new int[37], totals=new int[16], base=new int[16];
    static void load()throws Exception{
        Tens.inputs();
        if(!EndingLab.digest(SOURCE).equals("28df48caa36c52c85a23741ac5f3b59614f9edb2f2835ec7931acdfffdfe1936"))throw new IOException("History changed");
        var data=Files.readAllLines(Path.of(EndingLab.HISTORY));
        var f=new Tens.Frame();
        int[] h=new int[346],order=new int[10];
        Arrays.fill(h,-1);h[1]=Tens.tens[1];
        real[1]=data.get(1).split("\\s+")[2].charAt(3)-48;
        suffix[1]=Tens.tens[1]*10+Tens.end[1];
        int count=0,expected=2;
        for(var line:Files.readAllLines(Path.of(SOURCE)))if(line.startsWith("90621369,")){
            String[] a=line.split(",");
            int r=Integer.parseInt(a[1]);
            if(r!=expected++)throw new IOException("Round order");
            for(int j=0;j<4;j++){
                int x=Tens.endings[r][j];
                f.prepare(h,r,x);
                int y=10*Cut.pick(f,90621369-Cut.BASE,order)+x;
                if(y!=Integer.parseInt(a[3+j]))throw new IOException("Fixed suffix mismatch "+r);
                sets[r][j]=y;
            }
            h[r]=Tens.tens[r];
            int target=suffix[r]=Tens.tens[r]*10+Tens.end[r];
            real[r]=data.get(r).split("\\s+")[2].charAt(3)-48;
            for(int y:sets[r]){
                if(y==target)six[r]++;
                if(y%10==target%10)seven[r]++;
            }
            if(target!=Integer.parseInt(a[2])||seven[r]!=Integer.parseInt(a[7])||six[r]!=Integer.parseInt(a[8])||seven[r]>1||six[r]>seven[r])throw new IOException("Tier mismatch "+r);
            if(seven[r]==1)Run.hit(base,r);
            if(six[r]==1){Run.hit(totals,r);rounds[count++]=r;}
        }
        if(count!=37||expected!=346||totals[0]!=36||base[0]!=186||base[1]!=192)throw new IOException("Count mismatch");
    }
    public static void main(String[] args)throws Exception{
        load();
        try(var out=EndingLab.create("fixed.csv")){
            out.write("round,suffix1,suffix2,suffix3,suffix4,seven,six\n");
            for(int r=2;r<=345;r++)out.write(r+","+Run.join(sets[r])+","+seven[r]+","+six[r]+"\n");
        }
        System.out.println(Cut.settings(90621369-Cut.BASE));
        System.out.println("Replayed 1376 suffixes. 7+ "+Run.join(base)+" 6+ "+Run.join(totals));
    }
}
