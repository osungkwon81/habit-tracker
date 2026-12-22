import java.util.*;
import java.nio.file.*;

final class Stress {
    static final int[] ids={90621369,92087369,96461899,99605399,101310392,98169374};
    static int[] signal(Tens.Frame f,int p,int[] prior,int r,int x,int shift) {
        int n=Math.min(r-1,Tens.WINDOWS[p/16%8]+shift);
        Arrays.fill(f.age,n);for(int i=n;i>=1;i--)f.age[prior[r-i]]=i-1;
        Arrays.fill(f.t,0);Arrays.fill(f.base,0);
        f.signal(prior,r,x,n,p/128,p/2%8);
        double mean=0,peak=0;for(double v:f.t)mean+=v;mean/=10;
        for(double v:f.t)peak=Math.max(peak,Math.abs(v-mean));
        int[] s=new int[10];
        for(int d=0;d<10;d++){
            int t=peak<1e-10?0:(int)Math.round((f.t[d]-mean)*1024/peak);
            s[d]=((p%2==0?t:-t)<<8)+(f.order[d]<<4)+d;
        }
        return s;
    }
    public static void main(String[] args)throws Exception{
        Tens.inputs();
        var f=new Tens.Frame();int[] h=new int[346];Arrays.fill(h,-1);h[1]=Tens.tens[1];
        var results=new int[ids.length][9][9][16];
        try(var paths=EndingLab.create("shortlist.csv")){
            paths.write("id,round,unit,shortlist,selected\n");
            for(int r=2;r<=345;r++){
                for(int x:Tens.endings[r]){
                    f.prepare(h,r,x);
                    for(int z=0;z<ids.length;z++){
                        int id=ids[z],idx=id-Cut.BASE,n=Cut.count(idx);
                        int[][] a=new int[9][],b=new int[9][];
                        for(int m=0;m<9;m++){
                            a[m]=signal(f,Cut.first(idx),h,r,x,m-4);
                            b[m]=signal(f,Cut.second(idx),h,r,x,m-4);
                            Arrays.sort(a[m]);
                        }
                        for(int i=0;i<9;i++)for(int j=0;j<9;j++){
                            int best=Integer.MIN_VALUE,mask=0;
                            for(int k=10-n;k<10;k++){
                                int d=a[i][k]&15;
                                mask|=1<<d;best=Math.max(best,b[j][d]);
                            }
                            int digit=best&15;
                            if(i==4&&j==4){
                                if(digit!=Cut.pick(f,idx,new int[10]))throw new IllegalStateException("Signal mismatch");
                                paths.write(id+","+r+","+x+","+mask+","+digit+"\n");
                            }
                            if(x==Tens.end[r]&&digit==Tens.tens[r])Run.hit(results[z][i][j],r);
                        }
                    }
                }
                h[r]=Tens.tens[r];
            }
        }
        try(var out=EndingLab.create("neighbors.csv")){
            out.write("id,first,second,"+Run.METRICS+"\n");
            for(int z=0;z<ids.length;z++)for(int i=0;i<9;i++)for(int j=0;j<9;j++)
                out.write(ids[z]+","+(i-4)+","+(j-4)+","+Run.join(results[z][i][j])+"\n");
        }
    }
}
