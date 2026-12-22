import java.nio.file.*;
import java.util.*;
import java.io.*;

final class Control {
    final int K=Features.K;
    final Stability work=new Stability();
    final Features f=work.core;
    final int[] h=work.source.h,y=new int[346];
    final int[][] a=new int[K*5][37],b=new int[K][37];
    final ArrayList<Integer> ids=new ArrayList<>();
    final boolean[] used=new boolean[K];
    int peak;
    void prefix(int r){Arrays.fill(h,-1);System.arraycopy(y,1,h,1,r-1);f.prepare(h,r,Fixed.suffix[r]);}
    void select(int trial,int limit)throws Exception{
        var rnd=new SplittableRandom(Features.SIM+trial);
        for(int r=1;r<=345;r++)y[r]=rnd.nextInt(10);
        ids.clear();peak=0;Arrays.fill(used,false);
        if(limit<13)return;
        for(int i=0;i<37;i++){
            int r=Fixed.rounds[i];prefix(r);
            for(int p=0;p<K;p++)work.rank(p,f.s[p],y[r],f.order,work.early[4],work.late[4]);
            for(int j=0;j<K*5;j++)a[j][i]=work.early[4][j];
            for(int j=0;j<K;j++)b[j][i]=work.late[4][j];
        }
        int[] index=new int[37];
        for(int p=0;p<K;p++)for(int u=0;u<5;u++){
            int[] x=a[5*p+u];int n=0;
            for(int i=1;i<37;i++)if(x[i]!=1024)index[n++]=i;
            if(n<13)continue;
            for(int q=0;q<K;q++){
                int[] v=b[q];long mask=0;
                for(int i=0;i<n;i++){
                    int j=index[i];
                    mask|=(long)(((x[j]&v[j])-1)>>>31)<<j;
                }
                int hits=Long.bitCount(mask);
                if(hits<13)continue;
                if((x[0]&v[0])==0)mask|=1;
                if(!Explore.rising(mask,true))continue;
                ids.add(Features.CUT+5*(p*K+q)+u);
                peak=Math.max(peak,hits);used[p]=used[q]=true;
            }
        }
        if(peak!=limit)throw new IOException("Null peak mismatch "+trial+" "+peak+" "+limit);
    }
    int[] check(){
        int[] result=new int[3];
        if(ids.isEmpty())return result;
        int[] pool=new int[K];int n=0;
        for(int j=0;j<K;j++)if(used[j])pool[n++]=j;
        long[][] x=new long[ids.size()][337];
        for(int i=0;i<37;i++){
            int r=Fixed.rounds[i],z=Fixed.suffix[r];prefix(r);
            for(int k=0;k<265;k++){
                if(k>=9)f.tie(r,z,910000000L+(k-9)*500009L);
                for(int j=0;j<n;j++){
                    int p=pool[j];
                    int[] v=k>=9?f.s[p]:work.source.shifted(p,r,z,k-4);
                    work.rank(p,v,y[r],f.order,work.early[k],work.late[k]);
                }
            }
            for(int j=0;j<ids.size();j++){
                int id=ids.get(j),p=Features.p(id)*5+Features.size(id)-2,q=Features.q(id);
                for(int k=0;k<337;k++){
                    int first=k>=81?k-72:k/9,second=k>=81?k-72:k%9;
                    if((work.early[first][p]&work.late[second][q])==0)x[j][k]|=1L<<i;
                }
            }
        }
        outer:for(long[] bits:x){
            if(Explore.mainCount(bits[40])<13||!Explore.rising(bits[40],true))throw new IllegalStateException("Center");
            for(int k=81;k<337;k++)if(!Explore.rising(bits[k],true))continue outer;
            result[0]++;
            int count=-1;
            for(int k=0;k<81;k++)if(Explore.rising(bits[k],true))count++;
            if(count>=40)result[1]++;
            if(count==80)result[2]++;
        }
        return result;
    }
    public static void main(String[] args)throws Exception{
        Explore.init();var test=new Control();
        var source=Files.readAllLines(Path.of("filter-null.csv"));
        int half=0,all=0;
        try(var out=EndingLab.create("stability-null.csv")){
            out.write("trial,conversion,candidates,ties,half,all\n");
            for(int k=0;k<128;k++){
                String[] row=source.get(k+1).split(",");
                if(Integer.parseInt(row[0])!=k)throw new IOException("Order");
                test.select(k,Integer.parseInt(row[3]));
                int[] stats=test.check();
                out.write(k+","+row[3]+","+test.ids.size()+","+Run.join(stats)+"\n");out.flush();
                if(stats[1]>0)half++;
                if(stats[2]>0)all++;
            }
        }
        System.out.println("128 histories, at least half "+half+", all "+all);
    }
}
