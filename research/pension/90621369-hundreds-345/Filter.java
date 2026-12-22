import java.time.Instant;
import java.nio.file.*;
import java.util.*;
public final class Filter extends Explore {
    final int[][] keep=new int[K*5][37],beat=new int[K][37];
    final int[] order=new int[10];
    @Override void search(int[] y,boolean full){
        reset();Arrays.fill(h,-1);
        int start=1;
        for(int i=0;i<37;i++){
            int r=Fixed.rounds[i];
            System.arraycopy(y,start,h,start,r-start);start=r;
            f.prepare(h,r,Fixed.suffix[r]);
            for(int j=0;j<K;j++){
                for(int x=0;x<10;x++)order[x]=(f.s[j][x]<<8)+(f.order[x]<<4)+x;
                Arrays.sort(order);
                int mask=0;
                for(int k=9;k>=0;k--){
                    int d=order[k]&15;
                    if(d==y[r])beat[j][i]=mask|1024;
                    mask|=1<<d;
                    if(k>=4&&k<=8)keep[j*5+8-k][i]=((mask>>y[r]&1)==0?1024:mask);
                }
            }
        }
        for(int p=0;p<K;p++){
            for(int q=0;q<K;q++){
                int[] b=beat[q];
                for(int k=0;k<5;k++){
                    int[] u=keep[p*5+k];
                    long bits=0;
                    for(int j=36;j>=0;j--)bits=bits*2+(((u[j]&b[j])-1)>>>31);
                    accept(Features.CUT+(p*K+q)*5+k,bits,full);
                }
            }
        }
    }
    public static void main(String[] args)throws Exception{
        init();
        Instant stop=Instant.parse(Files.readAllLines(Path.of("times.txt")).get(1));
        new Filter().run("filter",stop);
    }
}
