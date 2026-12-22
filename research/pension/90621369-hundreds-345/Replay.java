import java.io.*;
import java.util.*;
import java.nio.file.*;

final class Replay {
    final Features standard=new Features(), copy=new Features();
    final int[] h=new int[346];
    final Map<Integer,Long> expected=new TreeMap<>();
    int[] ids;
    void read()throws Exception{
        Explore.init();
        for(String type:List.of("blend","filter")){
            var lines=Files.readAllLines(Path.of(type+"-models.csv"));
            for(String line:lines.subList(1,lines.size())){
                String[] v=line.split(",");int id=Integer.parseInt(v[0]);
                long mask=Long.parseLong(v[v.length-1]);
                if(expected.put(id,mask)!=null||!line.startsWith(Features.settings(id)+",")||
                    !line.endsWith(","+Run.join(Explore.metrics(mask))+","+mask))throw new IOException(line);
            }
        }
        ids=expected.keySet().stream().mapToInt(x->x).toArray();
        Arrays.fill(h,-1);h[1]=Fixed.real[1];
    }
    int[] shifted(int p,int r,int z,int diff){
        int w=Tens.WINDOWS[p/16%8]+diff,n=Math.min(r-1,w);
        if(p>=Tens.K){
            copy.extra(h,r,z,p/2*2,w);
            return copy.s[p].clone();
        }
        var f=copy.f;
        Arrays.fill(f.age,n);
        for(int a=n;a>=1;a--)f.age[h[r-a]]=a-1;
        Arrays.fill(f.t,0);Arrays.fill(f.base,0);
        f.signal(h,r,z%10,n,p/128,p/2%8);
        double mean=0,peak=0;
        for(double x:f.t)mean+=x;
        mean/=10;
        for(double x:f.t)peak=Math.max(peak,Math.abs(x-mean));
        int[] s=new int[10];
        for(int x=0;x<10;x++)s[x]=(p%2==0?1:-1)*(peak<1e-10?0:(int)Math.round((f.t[x]-mean)*1024/peak));
        return s;
    }
    int pick(int id,int[] a,int[] b){
        int mode=(id-Features.BASE)%Features.STEP-1;
        int u=mode<0?1:Features.A[mode%4],v=mode<0?0:Features.B[mode%4];
        int best=-1,score=Integer.MIN_VALUE;
        for(int d=0;d<10;d++){
            int s;
            if(id>=Features.CUT){
                int rank=0;
                for(int x=0;x<10;x++)if(a[x]>a[d]||a[x]==a[d]&&standard.order[x]>standard.order[d])rank++;
                if(rank>=Features.size(id))continue;
                s=b[d];
            }else s=a[d]*u+b[d]*v;
            s=s*16+standard.order[d];
            if(s>score){best=d;score=s;}
        }
        return best;
    }
    void run()throws Exception{
        read();
        int n=ids.length;
        long[][] sens=new long[n][337];
        int roundbit=0;
        try(var out=EndingLab.create("predictions.csv")){
            out.write("id,round,set1,set2,set3,set4,keep1,keep2,keep3,keep4,seven,six,five\n");
            for(int r=2;r<=345;r++){
                int[][] results=new int[n][4],keep=new int[n][4];
                for(int pos=0;pos<4;pos++){
                    int z=Fixed.sets[r][pos];standard.prepare(h,r,z);
                    for(int j=0;j<n;j++){
                        int id=ids[j],mask=keep[j][pos]=standard.mask(id);
                        int d=standard.choose(id,mask);
                        if(d<0||d>9||(mask>>d&1)==0||Integer.bitCount(mask)!=Features.size(id))throw new IOException("Choice");
                        results[j][pos]=100*d+z;
                    }
                    if(Fixed.suffix[r]!=z)continue;
                    for(int j=0;j<n;j++){
                        int id=ids[j];
                        int[][] a=new int[9][],b=new int[9][];
                        for(int k=0;k<9;k++){
                            a[k]=shifted(Features.p(id),r,z,k-4);b[k]=shifted(Features.q(id),r,z,k-4);
                        }
                        for(int k=0;k<81;k++){
                            int d=pick(id,a[k/9],b[k%9]);
                            if(k==40&&d!=results[j][pos]/100)throw new IOException("Baseline changed");
                            if(d==Fixed.real[r])sens[j][k]|=1L<<roundbit;
                        }
                    }
                    for(int s=0;s<256;s++){
                        standard.tie(r,z,910000000L+s*500009L);
                        for(int j=0;j<n;j++)if(standard.pick(ids[j])==Fixed.real[r])sens[j][81+s]|=1L<<roundbit;
                    }
                }
                for(int j=0;j<n;j++){
                    int a=0,b=0,c=0;
                    for(int k=0;k<4;k++){
                        int x=results[j][k];
                        if(x%100!=Fixed.sets[r][k])throw new IOException("Suffix drift");
                        if(x%10==Tens.end[r])a++;
                        if(x%100==Fixed.suffix[r])b++;
                        if(x==100*Fixed.real[r]+Fixed.suffix[r])c++;
                    }
                    if(a!=Fixed.seven[r]||b!=Fixed.six[r]||c!=(b==1?(expected.get(ids[j])>>>roundbit&1):0))throw new IOException("Mismatch "+ids[j]+" "+r);
                    out.write(ids[j]+","+r+","+Run.join(results[j])+","+Run.join(keep[j])+","+a+","+b+","+c+"\n");
                }
                roundbit+=Fixed.six[r];h[r]=Fixed.real[r];
            }
        }
        try(var out=EndingLab.create("sensitivity.csv")){
            out.write("id,trial,bits,all,rising,rate\n");
            for(int j=0;j<n;j++){
                if(sens[j][40]!=expected.get(ids[j]))throw new IOException("Wrong mask");
                for(int k=0;k<337;k++){
                    long z=sens[j][k];
                    out.write(ids[j]+","+k+","+z+","+Explore.mainCount(z)+","+(Explore.rising(z,false)?1:0)+","+(Explore.rising(z,true)?1:0)+"\n");
                }
            }
        }
        System.out.println(n+" models replayed, 7+ and 6+ verified in all rounds, verified 5+ masks, 256 tie and 80 window alternatives");
    }
    public static void main(String[] args)throws Exception{new Replay().run();}
}
