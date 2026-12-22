import java.io.*;
import java.util.*;
import java.nio.file.*;

final class Stability {
    static final int K=Features.K;
    final Replay source=new Replay();
    final Features core=source.standard;
    final int[] order=new int[10];
    final int[][] early=new int[265][K*5],late=new int[265][K];
    final int[][] keep=new int[K*5][37],beat=new int[K][37];
    final int[] ids=new int[14038];
    final long[][] all=new long[ids.length][337];
    int n=0;
    void rank(int p,int[] v,int y,int[] keys,int[] a,int[] b){
        for(int x=0;x<10;x++)order[x]=(v[x]*16+keys[x])*16+x;
        Arrays.sort(order);
        int mask=0;
        for(int k=9;k>=0;k--){
            int d=order[k]&15;
            if(d==y)b[p]=mask|1024;
            mask|=1<<d;
            if(k>=4&&k<=8)a[5*p+8-k]=(mask>>y&1)==0?1024:mask;
        }
    }
    void eligible()throws Exception{
        for(int i=0;i<37;i++){
            int r=Fixed.rounds[i],z=Fixed.suffix[r],y=Fixed.real[r];
            Arrays.fill(source.h,-1);System.arraycopy(Fixed.real,1,source.h,1,r-1);
            core.prepare(source.h,r,z);
            for(int p=0;p<K;p++)rank(p,core.s[p],y,core.order,early[4],late[4]);
            for(int j=0;j<K*5;j++)keep[j][i]=early[4][j];
            for(int j=0;j<K;j++)beat[j][i]=late[4][j];
        }
        // Eliminate settings without enough possible hits before evaluating a second ranking.
        for(int p=0;p<K;p++)for(int width=0;width<5;width++){
            int[] a=keep[5*p+width],index=new int[37];int size=0;long potential=0;
            for(int j=0;j<37;j++)if(a[j]!=1024){index[size++]=j;potential|=1L<<j;}
            if(Explore.mainCount(potential)<6)continue;
            for(int q=0;q<K;q++){
                int[] b=beat[q];long bits=0;
                for(int j=0;j<size;j++){
                    int i=index[j];bits|=(long)(((a[i]&b[i])-1)>>>31)<<i;
                }
                if(Explore.mainCount(bits)>=6&&Explore.rising(bits,true)){
                    ids[n]=Features.CUT+(p*K+q)*5+width;
                    all[n++][40]=bits;
                }
            }
        }
        if(n!=ids.length)throw new IOException("Incorrect count "+n);
    }
    void sweep()throws Exception{
        boolean[] used=new boolean[K];
        for(int id:ids){used[Features.p(id)]=true;used[Features.q(id)]=true;}
        for(int i=0;i<37;i++){
            int r=Fixed.rounds[i],z=Fixed.suffix[r],y=Fixed.real[r];
            Arrays.fill(source.h,-1);System.arraycopy(Fixed.real,1,source.h,1,r-1);
            core.prepare(source.h,r,z);
            for(int trial=0;trial<265;trial++){
                if(trial>=9)core.tie(r,z,910000000L+(trial-9)*500009L);
                for(int p=0;p<K;p++)if(used[p]){
                    int[] v=trial<9?source.shifted(p,r,z,trial-4):core.s[p];
                    rank(p,v,y,core.order,early[trial],late[trial]);
                }
            }
            for(int j=0;j<n;j++){
                int id=ids[j],p=Features.p(id)*5+Features.size(id)-2,q=Features.q(id);
                long[] t=all[j];
                for(int a=0;a<9;a++)for(int b=0;b<9;b++){
                    int hit=(early[a][p]&late[b][q])==0?1:0;
                    if(a==4&&b==4){
                        if((t[40]>>i&1)!=hit)throw new IOException("Original result mismatch "+id);
                    }else t[9*a+b]|=(long)hit<<i;
                }
                for(int k=9;k<265;k++)if((early[k][p]&late[k][q])==0)t[k+72]|=1L<<i;
            }
        }
    }
    void save()throws Exception{
        int pass=0,both=0,top=-1,leader=-1;
        try(var out=EndingLab.create("stability.csv")){
            out.write("id,hits,tiesRise,tiesRate,windowsRise,windowsRate,minTies,maxTies,minWindows,maxWindows,bits\n");
            for(int j=0;j<n;j++){
                long[] v=all[j];int t=0,u=0,x=0,y=0,h=Explore.mainCount(v[40]);
                int lo=100,hi=0,lw=100,hw=0;
                for(int k=0;k<v.length;k++)if(k!=40){
                    int a=Explore.rising(v[k],false)?1:0,b=Explore.rising(v[k],true)?1:0,c=Explore.mainCount(v[k]);
                    if(k>80){t+=a;u+=b;lo=Math.min(lo,c);hi=Math.max(hi,c);}
                    else{x+=a;y+=b;lw=Math.min(lw,c);hw=Math.max(hw,c);}
                }
                if(t==256&&x>=40)pass++;
                if(u==256&&y>=40){
                    both++;int score=h*100+y;
                    if(score>top||score==top&&ids[j]<ids[leader]){leader=j;top=score;}
                }
                out.write(ids[j]+","+h+","+t+","+u+","+x+","+y+","+lo+","+hi+","+lw+","+hw+","+v[40]+"\n");
            }
        }
        System.out.println(n+" qualified, "+pass+" count stable, "+both+" conversion and count stable");
        if(leader>=0)System.out.println(Features.settings(ids[leader])+" | "+Run.join(Explore.metrics(all[leader][40])));
    }
    public static void main(String[] args)throws Exception{
        Explore.init();
        var scan=new Stability();scan.eligible();scan.sweep();scan.save();
    }
}
