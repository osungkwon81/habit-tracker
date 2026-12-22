import java.util.*;
import java.io.*;
import java.nio.file.*;
public class Joint {
    public static void main(String[] args)throws Exception{
        Search.init();
        var s=new Signals();
        int[][][] keys=new int[13][256][10];
        for(int j=0;j<13;j++){
            int r=Three.opps[j];
            for(int t=0;t<256;t++){
                s.core.tie(r,Three.suffix[r],920000000L+500009L*t);
                keys[j][t]=s.keys.clone();
            }
        }
        int[] results=new int[256*81];int n=0;
        try(var out=EndingLab.create("joint.csv")){
            out.write("id,rising,conversion,min,max,sum,frequency0,frequency1,frequency2,frequency3,frequency4,frequency5,frequency6,frequency7,frequency8,frequency9,frequency10,frequency11,frequency12,frequency13\n");
            for(String line:Files.readAllLines(Path.of("audit.csv"))){
                if(line.startsWith("id,"))continue;
                String[] row=line.split(",");if(row[3].equals("0"))continue;
                int id=Integer.parseInt(row[0]),u=Signals.u(id),v=Signals.v(id),w=Signals.width(id);
                Arrays.fill(results,0);
                for(int j=0;j<13;j++){
                    int r=Three.opps[j],z=Three.suffix[r],d=Three.digits[r];
                    s.prefix(Three.digits,r);
                    int[][] a=new int[9][],b=new int[9][];
                    for(int k=0;k<9;k++){
                        a[k]=s.shift(r,z,Signals.p(id),k-4);b[k]=s.shift(r,z,Signals.q(id),k-4);
                    }
                    for(int t=0;t<256;t++){
                        System.arraycopy(keys[j][t],0,s.keys,0,10);
                        int[] beat=new int[9];
                        if(w<10)for(int k=0;k<9;k++)for(int x=0;x<10;x++)if(b[k][x]*16+s.keys[x]>b[k][d]*16+s.keys[d])beat[k]|=1<<x;
                        for(int first=0;first<9;first++){
                            int keep=s.shortlist(a[first],w);if((keep>>d&1)==0)continue;
                            for(int k=0;k<9;k++){
                                boolean hit=w<10?(keep&beat[k])==0:s.pick(a[first],b[k],u,v,keep)==d;
                                if(hit)results[t*81+first*9+k]|=1<<j;
                            }
                        }
                    }
                }
                int lo=14,hi=0,up=0,rate=0,total=0,test=0,testRate=0;
                int[] freq=new int[14];
                for(int k=0;k<results.length;k++){
                    int z=results[k],rank=Search.level[z];
                    if(k%81==40){
                        test+=rank>0?1:0;testRate+=rank>1?1:0;
                    }else{
                        int h=Integer.bitCount(z);
                        freq[h]++;total+=h;up+=rank>0?1:0;rate+=rank>1?1:0;
                        lo=Math.min(lo,h);hi=Math.max(hi,h);
                    }
                }
                if(test!=Integer.parseInt(row[6])||testRate!=Integer.parseInt(row[7]))throw new IOException("Tie mismatch "+id);
                out.write(id+","+up+","+rate+","+lo+","+hi+","+total+","+Run.join(freq)+"\n");n++;
            }
        }
        System.out.println("Joint checks "+n+" x 20480");
    }
}
