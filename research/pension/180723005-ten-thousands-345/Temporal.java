import java.io.*;
import java.util.*;
import java.nio.file.*;

final class Temporal {
    static final int K=Digits.K,N=5,TRAIN=282;
    final Digits f=new Digits();
    final int[][][] ranks=new int[N][K][10];
    final int[][] beat=new int[K][N];
    final int[] target=new int[N],all=new int[N],m1=new int[N],m2=new int[N],m3=new int[N];
    final long[][][] valid=new long[N][1024][K/64];
    final long[][] panels=new long[8][K/64];
    final int[] group=new int[K];
    void prepare(int[] before){
        Arrays.fill(all,1023);
        for(int p=0;p<K;p++){
            int g=group[p]=Cross.panel(p);panels[g][p>>>6]|=1L<<(p&63);
        }
        int[] sort=new int[10];int i=0;
        for(int r=2;r<=TRAIN;r++)if(Four.b[r]==4){
            int z=Four.truth[r];
            f.prefix(before,r);f.prepare(r,z);
            target[i]=1<<before[r];
            for(int p=0;p<K;p++){
                for(int d=0;d<10;d++)sort[d]=f.s[p][d]*256+f.keys[d]*16+d;
                Arrays.sort(sort);
                int mask=0;
                for(int j=9;j>=0;j--){
                    int d=sort[j]&15;
                    if(d==before[r])beat[p][i]=mask;
                    ranks[i][p][9-j]=1<<d;
                    mask|=1<<d;
                }
            }
            for(int m=1;m<1024;m++){
                int n=Integer.bitCount(m);
                if((m&target[i])==0||n!=2&&n!=4)continue;
                for(int p=0;p<K;p++)if((beat[p][i]&m)==0)valid[i][m][p>>>6]|=1L<<(p&63);
            }
            i++;
        }
        if(i!=N)throw new IllegalStateException("Wrong training size");
    }
    boolean pass(int p,int[] from,int[] to,int width){
        for(int i=0;i<N;i++)if(Integer.bitCount(beat[p][i]&from[i])>=width)return false;
        for(int i=0;i<N;i++){
            int m=0,need=width;
            for(int x:ranks[i][p])if((x&from[i])!=0){m|=x;if(--need==0)break;}
            if((m&target[i])==0)throw new IllegalStateException("Pruning mismatch");
            to[i]=m;
        }
        return true;
    }
    int first(int[] m,int excluded){
        for(int w=0;w<K/64;w++){
            long ok=excluded<0?-1L:~panels[excluded][w];
            for(int i=0;i<N&&ok!=0;i++)ok&=valid[i][m[i]][w];
            if(ok!=0)return 64*w+Long.numberOfTrailingZeros(ok);
        }
        return -1;
    }
    long choose(int g,int stage){
        for(int p=g*128;p<(g+1)*128;p++){
            if(!pass(p,all,m1,stage==3?7:6))continue;
            for(int q=0;q<K;q++){
                if(!pass(q,m1,m2,4))continue;
                if(stage==3){
                    int s=first(m2,group[p]==group[q]?group[p]:-1);
                    if(s>=0)return Cross.id(p,q,s,2);
                }else for(int s=0;s<K;s++){
                    if(!pass(s,m2,m3,2))continue;
                    int t=first(m3,-1);
                    if(t>=0)return Fourth.id(p,q,s,t);
                }
            }
        }
        return 0L;
    }
    static int[] spec(long id){
        return id>=Fourth.BASE?Fourth.spec(id):new int[]{Cross.p(id),Cross.q(id),Cross.s(id)};
    }
    int generate(int[] rule){
        int mask=Cascade.thin(f.s[rule[0]],f.keys,1023,rule.length==3?7:6);
        mask=Cascade.thin(f.s[rule[1]],f.keys,mask,4);
        if(rule.length==4)mask=Cascade.thin(f.s[rule[2]],f.keys,mask,2);
        int[] a=f.s[rule[rule.length-1]];
        return f.old.pick(a,a,1,0,mask);
    }
    void run()throws Exception{
        prepare(Arrays.copyOf(Four.y,TRAIN+1));
        Map<Long,int[]> fixed=new TreeMap<>();
        try(var out=EndingLab.create("temporal-locked.csv")){
            out.write("stage,group,id\n");
            for(int stage=3;stage<=4;stage++)for(int g=0;g<Digits.F;g++){
                long id=choose(g,stage);
                out.write(stage+","+g+","+id+"\n");
                if(id!=0)fixed.put(id,spec(id));
            }
        }
        int n=fixed.size();int[][] pred=new int[n][4];
        int[] hits=new int[n],pairs=new int[n];int total=0,pair=0;
        try(var out=EndingLab.create("temporal-paths.csv")){
            out.write("stage,id,round,set1,set2,set3,set4,hit2,hit4\n");
            for(int r=2;r<=345;r++){
                if(r<=TRAIN&&Four.b[r]!=4)continue;
                f.prefix(Four.y,r);
                for(int k=0;k<4;k++){
                    int z=Four.sets[r][k];f.prepare(r,z);
                    int index=0;
                    for(int[] rule:fixed.values())pred[index++][k]=10000*generate(rule)+z;
                }
                if(r>TRAIN){if(Four.a[r]==4)pair++;if(Four.b[r]==4)total++;}
                int j=0;
                for(var e:fixed.entrySet()){
                    int a=0,b=0;
                    for(int k=0;k<4;k++)if(pred[j][k]==10000*Four.y[r]+Four.truth[r]){b++;if(k<2)a++;}
                    if(r<=TRAIN){
                        if(b!=1)throw new IOException("Training replay mismatch");
                    }else{
                        hits[j]+=b;pairs[j]+=a;
                        out.write(e.getValue().length+","+e.getKey()+","+r+","+Run.join(pred[j])+","+a+","+b+"\n");
                    }
                    j++;
                }
            }
        }
        try(var out=EndingLab.create("temporal.csv")){
            out.write("stage,id,training,first2,first4,opps2,opps4\n");int j=0;
            for(var e:fixed.entrySet()){
                out.write(e.getValue().length+","+e.getKey()+","+N+","+pairs[j]+","+hits[j]+","+pair+","+total+"\n");j++;
            }
        }
        System.out.println(n+" settings picked before review. Later pair opportunities "+pair+" total "+total);
    }
    public static void main(String[]args)throws Exception{Grid.init();new Temporal().run();}
}
