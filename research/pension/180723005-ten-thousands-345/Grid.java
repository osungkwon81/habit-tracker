import java.io.*;
import java.util.*;
import java.time.*;
import java.nio.file.*;

public final class Grid {
    static final int K=Digits.K;
    static final String HEAD="id,group,window,mode,reverse,other,window2,mode2,reverse2,keep,w1,w2,bits,four,two,rise,both";
    static final int[] hits=new int[1024],twos=new int[1024],score=new int[1024];
    static final boolean[] rise=new boolean[1024],good=new boolean[1024],possible=new boolean[1024];
    static final int[] seg82=new int[4],seg63=new int[3],seg86=new int[4];
    static boolean ascending(int bits,int[] seg,boolean strict){
        int prev=-1;
        for(int x:seg){
            int cur=Integer.bitCount(bits&x);
            if(cur<prev||strict&&cur==prev)return false;
            prev=cur;
        }
        return true;
    }
    static void init()throws Exception{
        Four.load();
        for(int i=0;i<10;i++){
            int r=Four.opps[i];
            seg82[(r-18)/82]|=1<<i;
            seg86[(r-2)/86]|=1<<i;
            if(r>=157)seg63[(r-157)/63]|=1<<i;
        }
        for(int z=0;z<1024;z++){
            int y=z&Four.pairBits;
            hits[z]=Integer.bitCount(z);twos[z]=Integer.bitCount(y);
            rise[z]=ascending(z,seg82,true)&&ascending(z,seg63,true)&&ascending(z,seg86,true);
            good[z]=rise[z]&&twos[z]==4&&ascending(y,seg82,false)&&ascending(y,seg63,false)&&ascending(y,seg86,false);
            score[z]=16*hits[z]+twos[z];
            for(int x=z;x>0;x=(x-1)&z)if(rise[x]){possible[z]=true;break;}
        }
    }
    static String row(int id,int bits){return Digits.spec(id)+","+bits+","+hits[bits]+","+twos[bits]+","+(rise[bits]?1:0)+","+(good[bits]?1:0);}
    final Digits f=new Digits();
    final int[] direct=new int[Digits.N],order=new int[10];
    final int[][] keep=new int[K*Digits.WIDTHS][10],beat=new int[K][10];
    static class Summary {
        final int[] ids=new int[3],bits=new int[3],distribution=new int[1024];
        final TreeMap<Integer,Integer> passed=new TreeMap<>();
        void lead(int k,int id,int z){
            int b=bits[k];
            if(hits[z]>hits[b]||hits[z]==hits[b]&&(ids[k]==0||id<ids[k])){ids[k]=id;bits[k]=z;}
        }
        void add(int id,int z,boolean full){
            if(full)distribution[z]++;
            if(hits[z]>=hits[bits[0]])lead(0,id,z);
            if(!rise[z])return;
            if(full)passed.put(id,z);
            lead(1,id,z);
            if(good[z])lead(2,id,z);
        }
        String scores(){return hits[bits[0]]+","+hits[bits[1]]+","+hits[bits[2]];}
        void save(String name)throws Exception{
            int[] counts=new int[3],patterns=new int[3];
            try(var out=EndingLab.create(name+"-patterns.csv")){
                out.write("bits,count,eligible,allPair\n");
                for(int z=0;z<1024;z++)if(distribution[z]>0){
                    int bound=good[z]?2:rise[z]?1:0;
                    for(int k=0;k<=bound;k++){counts[k]+=distribution[z];patterns[k]++;}
                    out.write(z+","+distribution[z]+","+(rise[z]?1:0)+","+(good[z]?1:0)+"\n");
                }
            }
            if(counts[0]!=(name.equals("blend")?Digits.N:K*K*Digits.WIDTHS))throw new IOException("Incomplete grid");
            String line=Run.join(counts)+","+Run.join(patterns)+","+Run.join(ids);
            Files.writeString(Path.of(name+"-summary.csv"),"n,rising,both,patterns,upPatterns,bothPatterns,maxId,upId,bothId\n"+line+"\n",StandardOpenOption.CREATE_NEW);
            System.out.println(name+" "+line);
            for(int i=0;i<3;i++)if(ids[i]!=0){passed.put(ids[i],bits[i]);System.out.println(row(ids[i],bits[i]));}
            try(var out=EndingLab.create(name+"-candidates.csv")){
                out.write(HEAD+"\n");
                for(var e:passed.entrySet())out.write(row(e.getKey(),e.getValue())+"\n");
            }
        }
    }
    final int[] locked=new int[Digits.F];
    void freeze(boolean full)throws Exception{
        int span=Digits.STEP*128;
        for(int g=0;g<Digits.F;g++){
            int best=g*span;
            for(int k=best+1;k<(g+1)*span;k++)if(hits[direct[k]]>hits[direct[best]])best=k;
            locked[g]=best;
        }
        if(full)try(var out=EndingLab.create("locked.csv")){
            out.write("id,trainBits\n");
            for(int j:locked)out.write((Digits.BLEND+j)+","+direct[j]+"\n");
        }
    }
    void features(int[] y,boolean full)throws Exception{
        Arrays.fill(direct,0);
        for(int ix=0;ix<10;ix++){
            if(ix==5)freeze(full);
            int r=Four.opps[ix];f.prefix(y,r);f.prepare(r,Four.truth[r]);
            for(int j=0;j<Digits.N;j++){
                int id=Digits.BLEND+j;
                if(f.choose(id,1023)==y[r])direct[j]|=1<<ix;
            }
            for(int p=0;p<K;p++){
                for(int x=0;x<10;x++)order[x]=f.s[p][x]*256+f.keys[x]*16+x;
                Arrays.sort(order);
                int mask=0;
                for(int k=9;k>=0;k--){
                    int x=order[k]&15;
                    if(x==y[r])beat[p][ix]=mask|1024;
                    mask|=1<<x;
                    if(k>=3&&k<=8)keep[p*Digits.WIDTHS+8-k][ix]=(mask>>y[r]&1)==1?mask:1024;
                }
            }
        }
    }
    String solve(int[] y,boolean full)throws Exception{
        features(y,full);
        var blend=new Summary();var stage=new Summary();
        for(int j=0;j<Digits.N;j++)blend.add(Digits.BLEND+j,direct[j],full);
        int champion=locked[0],total=0;
        for(int j:locked){
            if(hits[direct[j]&31]>hits[direct[champion]&31])champion=j;
            total+=hits[direct[j]>>>5];
        }
        if(full){
            blend.save("blend");
            try(var out=EndingLab.create("later.csv")){
                out.write(HEAD+"\n");
                for(int j:locked)out.write(row(Digits.BLEND+j,direct[j])+"\n");
            }
            System.out.println("first "+(champion+Digits.BLEND)+" later "+hits[direct[champion]>>>5]+" total "+total);
        }
        for(int p=0;p<K;p++)for(int k=0;k<Digits.WIDTHS;k++){
            int[] a=keep[p*Digits.WIDTHS+k];int allowed=0;
            for(int i=0;i<10;i++)if(a[i]!=1024)allowed|=1<<i;
            if(!full&&!possible[allowed]&&hits[allowed]<=hits[stage.bits[0]])continue;
            for(int q=0;q<K;q++){
                int[] b=beat[q];int z=0;
                for(int i=9;i>=0;i--)z=z*2+(((a[i]&b[i])-1)>>>31);
                stage.add(Digits.cutId(p,q,k),z,full);
            }
        }
        if(full)stage.save("stage");
        return blend.scores()+","+stage.scores()+","+hits[direct[champion]>>>5]+","+total;
    }
    public static void main(String[] args)throws Exception{
        init();var grid=new Grid();Instant stop=Four.end();
        long next=System.nanoTime()+300000000000L;
        System.out.println("Real "+grid.solve(Four.y,true)+"; stop "+stop);
        int[] y=new int[346];int k=0;
        try(var out=EndingLab.create("null.csv")){
            out.write("trial,blend,blendUp,blendBoth,stage,stageUp,stageBoth,locked,laterSum,seconds\n");
            while(Instant.now().isBefore(stop)){
                var rnd=new SplittableRandom(Digits.SIM+k);
                for(int r=1;r<=345;r++)y[r]=rnd.nextInt(10);
                long t=System.nanoTime();var result=grid.solve(y,false);
                long now=System.nanoTime();
                out.write(k+","+result+","+(now-t)/1e9+"\n");out.flush();
                if(++k==1||now>=next){
                    System.out.println(k+" synthetic histories "+Instant.now()+" last "+(now-t)/1e9);
                    if(k>1)next=now+600000000000L;
                }
            }
        }
        System.out.println(k+" complete "+Instant.now());
    }
}
