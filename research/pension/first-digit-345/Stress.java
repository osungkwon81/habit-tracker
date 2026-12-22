import java.io.*;
import java.util.*;
import java.nio.file.*;

final class Stress {
    final Head[] f=new Head[10];
    final int[][][] keys=new int[10][257][];
    final int[][][][] scores=new int[10][Head.K][9][];
    final int[][] offsets=new int[1280][4];
    final int[] seed=new int[1280],masks=new int[256*6561],beat=new int[9];
    Stress(){
        for(int i=0;i<10;i++){
            int r=Head.dates[i],z=Head.suffix[r];
            f[i]=new Head();f[i].bind(Head.y,r,z);
            for(int j=0;j<=256;j++)keys[i][j]=Head.tie(r,z,j==256?Head.NORMAL:Head.ALT+j*500009L);
        }
        var rng=new SplittableRandom(202612180123L);
        for(int j=0;j<1280;j++){
            seed[j]=j%256;
            if(j<256){Arrays.fill(offsets[j],4);continue;}
            int[] a=offsets[j];
            do{
                for(int k=0;k<4;k++)a[k]=rng.nextInt(9);
            }while(a[0]==4&&a[1]==4&&a[2]==4);
        }
    }
    int[] vector(int i,int p,int off){
        int[] row=scores[i][p][off];
        if(row==null){
            row=scores[i][p][off]=new int[10];
            f[i].eval(p,off-4,row);
        }
        return row;
    }
    int hit(Cases rule,int i,int[] tie,int[] offset){
        int bit=1<<Head.y[Head.dates[i]],m=1023;
        for(int j=0;j<rule.p.length;j++){
            m=Head.select(vector(i,rule.p[j],offset[j]),tie,m,rule.w[j]);
            if((m&bit)==0)return 0;
        }
        return 1<<i;
    }
    void screen(Cases rule){
        Arrays.fill(masks,0,1280,0);int orig=0;
        for(int i=0;i<10;i++){
            orig|=hit(rule,i,keys[i][256],offsets[0]);
            for(int k=0;k<1280;k++)masks[k]|=hit(rule,i,keys[i][seed[k]],offsets[k]);
        }
        if(orig!=rule.bits)throw new IllegalStateException("Anchor drift "+rule.id);
    }
    int exhaustive(Cases rule){
        int steps=rule.p.length,n=steps==3?729:6561;
        Arrays.fill(masks,0,n*256,0);
        for(int i=0;i<10;i++){
            int d=Head.y[Head.dates[i]],bit=1<<d;
            for(int j=0;j<256;j++){
                int[] tie=keys[i][j];
                for(int z=0;z<9;z++){
                    int[] v=vector(i,rule.p[steps-1],z);
                    int m=0;
                    for(int x=0;x<10;x++)if(v[x]*16+tie[x]>v[d]*16+tie[d])m|=1<<x;
                    beat[z]=m;
                }
                for(int u=0;u<9;u++){
                    int a=Head.select(vector(i,rule.p[0],u),tie,1023,rule.w[0]);
                    if((a&bit)==0)continue;
                    for(int v=0;v<9;v++){
                        int b=Head.select(vector(i,rule.p[1],v),tie,a,rule.w[1]);
                        if((b&bit)==0)continue;
                        if(steps==3){
                            int start=j*n+u*81+v*9;
                            for(int z=0;z<9;z++)if((b&beat[z])==0)masks[start+z]|=1<<i;
                        }else for(int w=0;w<9;w++){
                            int c=Head.select(vector(i,rule.p[2],w),tie,b,2);
                            if((c&bit)==0)continue;
                            int start=j*n+u*729+v*81+w*9;
                            for(int z=0;z<9;z++)if((c&beat[z])==0)masks[start+z]|=1<<i;
                        }
                    }
                }
            }
        }
        return n;
    }
    void save(BufferedWriter out,Cases rule,int test,int span)throws Exception{
        int[] h=new int[1024];
        for(int j=test==1?256:0;j<(test==0?256:test==1?1280:span*256);j++){
            if(test==2&&j%span==span/2)continue;
            h[masks[j]]++;
        }
        int n=0,pair=0,sum2=0,min2=4;
        int[] max={0,0},min={10,8},sum={0,0},full={0,0},good={0,0},near={0,0};
        for(int z=0;z<1024;z++){
            int count=h[z];if(count==0)continue;
            n+=count;
            int p=Integer.bitCount(z&139);sum2+=p*count;min2=Math.min(min2,p);
            if(p==4)pair+=count;
            for(int a=0;a<2;a++){
                int t=Head.hits[a][z],ceiling=a==0?10:8;
                if(t==ceiling)full[a]+=count;
                if(Head.good[a][z]){good[a]+=count;if(t>=ceiling-1)near[a]+=count;}
                sum[a]+=t*count;min[a]=Math.min(min[a],t);max[a]=Math.max(max[a],t);
            }
        }
        if(n!=(test==0?256:test==1?1024:(span-1)*256))throw new IllegalStateException("Span");
        out.write(rule.id+","+Head.join(test,n,pair,sum2,min2,full[0],full[1],good[0],good[1],near[0],near[1],sum[0],sum[1],min[0],min[1],max[0],max[1])+"\n");
    }
    public static void main(String[] args)throws Exception{
        Head.init();var stress=new Stress();
        boolean second=args.length==1&&args[0].equals("confirm");
        var all=Cases.read();
        if(second){
            Set<Long> wanted=new HashSet<>();
            try(var in=Files.newBufferedReader(Path.of("shortlist.csv"))){
                in.readLine();for(String line;(line=in.readLine())!=null;)wanted.add(Long.valueOf(line.split(",")[0]));
            }
            all.keySet().retainAll(wanted);
            if(!all.keySet().equals(wanted))throw new IOException("Unknown candidate");
        }
        try(var out=Head.create(second?"confirmed.csv":"screen.csv")){
            out.write("id,test,n,pair,sum2,min2,fullA,fullB,goodA,goodB,nearA,nearB,sumA,sumB,minA,minB,maxA,maxB\n");
            int k=0;
            for(var rule:all.values()){
                if(second){
                    int n=stress.exhaustive(rule);
                    stress.save(out,rule,2,n);
                }else{
                    stress.screen(rule);stress.save(out,rule,0,0);stress.save(out,rule,1,0);
                }
                if(++k%5000==0){out.flush();System.out.println("Screened "+k);}
            }
            System.out.println("Completed "+k);
        }
    }
}
