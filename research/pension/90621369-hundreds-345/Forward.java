import java.util.*;
import java.io.*;
import java.nio.file.*;
public class Forward {
    static final int K=Features.K, ONLINE=170000001;
    static final int[] spans={52,156,345};
    public static void main(String[] args)throws Exception{
        Explore.init();
        int[] extra={156236598,156482358,156451638};
        int[] h=new int[346],reg=new int[9];
        int[][] totals=new int[9][K];
        byte[][][] data=new byte[346][3][K];
        long[] masks=new long[12];
        int index=0;
        Arrays.fill(h,-1);h[1]=Fixed.real[1];
        Features f=new Features();
        try(var out=EndingLab.create("forward.csv");var policies=EndingLab.create("selection.csv")){
            out.write("id,round,set1,set2,set3,set4,keep1,keep2,keep3,keep4,seven,six,five\n");
            policies.write("id,round,signal,pastScore\n");
            for(int r=2;r<=345;r++){
                int[][] paths=new int[12][4],kept=new int[12][4],chosen=new int[4][K];
                for(int mode=0;mode<9;mode++){
                    int[] acc=totals[mode];
                    int best=0;
                    for(int p=1;p<K;p++)if(acc[p]>acc[best])best=p;
                    reg[mode]=best;
                    policies.write((ONLINE+mode)+","+r+","+best+","+acc[best]+"\n");
                }
                for(int j=0;j<4;j++){
                    int z=Fixed.sets[r][j];
                    f.prepare(h,r,z);
                    for(int p=0;p<K;p++)chosen[j][p]=f.pick(Features.BASE+p*Features.STEP);
                    for(int k=0;k<12;k++){
                        int d;
                        if(k<9){kept[k][j]=1023;d=chosen[j][reg[k]];}
                        else{int id=extra[k-9];kept[k][j]=f.mask(id);d=f.choose(id,kept[k][j]);}
                        if(d<0||d>9||(kept[k][j]>>d&1)==0)throw new IOException("Invalid digit");
                        paths[k][j]=d*100+z;
                    }
                }
                for(int k=0;k<12;k++){
                    int a=0,b=0,c=0;
                    for(int z:paths[k]){
                        if(z%10==Tens.end[r])a++;
                        if(z%100==Fixed.suffix[r])b++;
                        if(z==100*Fixed.real[r]+Fixed.suffix[r])c++;
                    }
                    if(a!=Fixed.seven[r]||b!=Fixed.six[r]||c>b)throw new IOException("Drift");
                    if(c==1)masks[k]|=1L<<index;
                    int id=k<9?ONLINE+k:extra[k-9];
                    out.write(id+","+r+","+Run.join(paths[k])+","+Run.join(kept[k])+","+a+","+b+","+c+"\n");
                }
                for(int j=0;j<4;j++)for(int p=0;p<K;p++)if(chosen[j][p]==Fixed.real[r]){
                    data[r][0][p]++;
                    if(Fixed.sets[r][j]%10==Tens.end[r])data[r][1][p]++;
                    if(Fixed.sets[r][j]==Fixed.suffix[r])data[r][2][p]++;
                }
                for(int mode=0;mode<9;mode++){
                    int old=r-spans[mode/3];
                    for(int p=0;p<K;p++)totals[mode][p]+=data[r][mode%3][p]-(old>=2?data[old][mode%3][p]:0);
                }
                index+=Fixed.six[r];h[r]=Fixed.real[r];
            }
        }
        try(var out=EndingLab.create("forward-models.csv")){
            out.write(Explore.HEADER+"\n");
            for(int k=0;k<12;k++){
                String settings=k<9?(ONLINE+k)+",24,"+spans[k/3]+","+k%3+",0,24,0,0,0,10,0,0":Features.settings(extra[k-9]);
                String v=Run.join(Explore.metrics(masks[k]));
                if(k>=9&&masks[k]!=70657417808L)throw new IOException("Stress mismatch");
                out.write(settings+",0,0,0,0,"+v+","+masks[k]+"\n");
                System.out.println(settings.split(",")[0]+" "+v);
            }
        }
    }
}
