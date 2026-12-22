import java.util.*;
import java.io.*;
import java.nio.file.*;
import java.security.*;

final class Cases {
    final long id;
    final int[] p,w;
    final int bits;
    Cases(long id,int[] p,int[] w,int bits){this.id=id;this.p=p;this.w=w;this.bits=bits;}
    static TreeMap<Long,Cases> read()throws Exception{
        TreeMap<Long,Cases> map=new TreeMap<>();
        try(var in=Files.newBufferedReader(Path.of("candidates.csv"))){
            in.readLine();
            for(String line;(line=in.readLine())!=null;){
                var a=line.split(",");long id=Long.parseLong(a[0]);
                int n=a[4].equals("-1")?3:4;
                int[] p=new int[n],w=new int[n];
                for(int j=0;j<n;j++){
                    p[j]=Integer.parseInt(a[j+1]);
                    w[j]=j==n-1?1:Integer.parseInt(a[5+j]);
                }
                long check=n==4?Cascade.id4(p[0],p[1],p[2],p[3]):Cascade.id3(p[0],p[1],p[2],w[0]-5);
                if(id!=check||map.put(id,new Cases(id,p,w,Integer.parseInt(a[8])))!=null)throw new IOException("Invalid identifier");
            }
        }
        return map;
    }
    static int score(int[] rule,int[] width,int[][] vals,int[] tie,int[] path){
        int mask=1023;
        for(int j=0;j<rule.length;j++){
            mask=Head.select(vals[rule[j]],tie,mask,width[j]);
            if(path!=null)path[j]=mask;
        }
        return Integer.numberOfTrailingZeros(mask);
    }
    static int match(int guess,int actual){
        int length=0;
        for(int n=10;n<=1000000&&guess%n==actual%n;n*=10)length++;
        return length;
    }
    static int verify(int r,int arm,int[] row,int n)throws Exception{
        int best=0;
        for(int k=0;k<n;k++){
            if(row[k]%100000!=Head.sets[arm][r][k]||row[k]<0||row[k]>999999)throw new IOException("Suffix drift");
            best=Math.max(best,match(row[k],Head.y[r]*100000+Head.suffix[r]));
        }
        if(Math.min(5,best)!=Head.prior[arm][r][n/2-1])throw new IOException("Grade drift");
        return best;
    }
}
final class Audit {
    static final int K=Head.K;
    final Head f=new Head();
    final int[][] score=new int[K][10],rank=new int[K][10],top=new int[K][8];
    final int[] sorted=new int[10];
    final boolean[] use=new boolean[K];
    void order(int r,int tail){
        f.bind(Head.y,r,tail);
        int[] tie=Head.tie(r,tail,Head.NORMAL);
        for(int p=0;p<K;p++){
            if(!use[p])continue;
            f.eval(p,0,score[p]);
            for(int d=0;d<10;d++)sorted[d]=score[p][d]*256+tie[d]*16+d;
            Arrays.sort(sorted);int mask=0;
            for(int j=0;j<10;j++){
                mask|=rank[p][j]=1<<(sorted[9-j]&15);
                if(j<7)top[p][j+1]=mask;
            }
        }
    }
    int issue(Cases rule){
        int m=top[rule.p[0]][rule.w[0]];
        for(int i=1;i<rule.p.length;i++){
            int left=rule.w[i],keep=0;
            for(int bit:rank[rule.p[i]])if((m&bit)!=0){
                keep|=bit;if(--left==0)break;
            }
            m=keep;
        }
        return Integer.numberOfTrailingZeros(m);
    }
    void audit(Cases[] rules)throws Exception{
        for(var rule:rules)for(int p:rule.p)use[p]=true;
        var digest=MessageDigest.getInstance("SHA-256");
        int[] indexes=new int[Head.N];Arrays.fill(indexes,-1);
        for(int j=0;j<10;j++)indexes[Head.dates[j]]=j;
        int n=rules.length;
        byte[][] paths=new byte[n][344*4];
        int[][] issued=new int[n][4];
        try(var out=Head.create("audit.csv")){
            out.write("arm,id,depth,bits,hits,pair,canonical,sha256\n");
            for(int arm=0;arm<2;arm++){
                for(int r=2;r<Head.N;r++){
                    int ix=indexes[r];
                    for(int k=0;k<4;k++){
                        int tail=Head.sets[arm][r][k];order(r,tail);
                        for(int j=0;j<n;j++){
                            int d=issue(rules[j]);paths[j][4*(r-2)+k]=(byte)d;
                            issued[j][k]=d*100000+tail;
                        }
                    }
                    for(int j=0;j<n;j++){
                        int pair=Cases.verify(r,arm,issued[j],2),all=Cases.verify(r,arm,issued[j],4);
                        if((pair==6)!=(ix>=0&&(rules[j].bits&Head.pair[arm]&(1<<ix))!=0)||
                           (all==6)!=(ix>=0&&(rules[j].bits&Head.eligible[arm]&(1<<ix))!=0))
                            throw new IOException("Replay mismatch "+rules[j].id+" "+r);
                    }
                }
                var seen=new HashMap<String,Long>();
                for(int j=0;j<n;j++){
                    var rule=rules[j];
                    String sha=HexFormat.of().formatHex(digest.digest(paths[j]));
                    seen.putIfAbsent(sha,rule.id);
                    out.write(arm+","+rule.id+","+Head.join(rule.p.length,rule.bits&Head.eligible[arm],Head.hits[arm][rule.bits],Integer.bitCount(rule.bits&Head.pair[arm]))+","+seen.get(sha)+","+sha+"\n");
                }
                out.flush();System.out.println(arm+" verified "+n+" x 344 x 4, distinct "+seen.size());
            }
        }
    }
    public static void main(String[]args)throws Exception{
        Head.init();new Audit().audit(Cases.read().values().toArray(Cases[]::new));
    }
}
