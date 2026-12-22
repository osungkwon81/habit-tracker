import java.io.*;
import java.nio.file.*;
import java.util.*;
import java.security.*;

final class FourAudit {
    final Digits f=new Digits();
    final TreeMap<Long,int[]> rules=new TreeMap<>();
    final Set<Long> primary=new HashSet<>();
    final short[] masks=new short[6561*257];
    void load()throws Exception{
        var groups=new TreeMap<Long,Long>();
        try(var in=Files.newBufferedReader(Path.of("four-stage-perfect.csv"))){
            in.readLine();
            for(String line;(line=in.readLine())!=null;){
                var cols=line.split(",");long id=Long.parseLong(cols[0]);int[] v=Fourth.spec(id);
                for(int j=0;j<4;j++)if(v[j]!=Integer.parseInt(cols[j+1]))throw new IOException("Code mismatch");
                if(rules.put(id,v)!=null)throw new IOException("Duplicate");
                if(rules.size()<=64)primary.add(id);
                groups.putIfAbsent(idGroup(v),id);
            }
        }
        Long[] ordered=groups.values().toArray(Long[]::new);
        for(int j=0;j<Math.min(ordered.length,64);j++)primary.add(ordered.length<=64?ordered[j]:ordered[j*(ordered.length-1)/63]);
    }
    static long idGroup(int[] v){return (long)v[0]*Digits.K+v[1];}
    void replay()throws Exception{
        var hashes=new TreeMap<Long,MessageDigest>();
        for(long id:rules.keySet())hashes.put(id,MessageDigest.getInstance("SHA-256"));
        int n=rules.size();
        int[][] a=new int[n][4],b=new int[n][4],c=new int[n][4],sets=new int[n][4];
        try(var out=Check.zipped("four-stage-paths.csv.gz")){
            out.write("id,round,set1,set2,set3,set4,first1,first2,first3,first4,second1,second2,second3,second4,third1,third2,third3,third4,hits2,hits4\n");
            for(int r=2;r<=345;r++){
                f.prefix(Four.y,r);
                for(int k=0;k<4;k++){
                    int suffix=Four.sets[r][k];f.prepare(r,suffix);int j=0;
                    for(var e:rules.entrySet()){
                        int[] v=e.getValue();
                        int x=a[j][k]=Cascade.thin(f.s[v[0]],f.keys,1023,6);
                        int y=b[j][k]=Cascade.thin(f.s[v[1]],f.keys,x,4);
                        int z=c[j][k]=Cascade.thin(f.s[v[2]],f.keys,y,2);
                        int d=f.old.pick(f.s[v[3]],f.s[v[3]],1,0,z);
                        sets[j][k]=d*10000+suffix;
                        if((z>>d&1)==0||sets[j][k]%10000!=suffix||(suffix==Four.truth[r]&&d!=Four.y[r]))
                            throw new IOException("Invalid path "+e.getKey()+" "+r);
                        hashes.get(e.getKey()).update((byte)d);
                        j++;
                    }
                }
                int j=0;
                for(long id:rules.keySet()){
                    out.write(id+","+r+","+Run.join(sets[j])+","+Run.join(a[j])+","+Run.join(b[j])+","+Run.join(c[j])+","+(Four.a[r]==4?1:0)+","+(Four.b[r]==4?1:0)+"\n");
                    j++;
                }
            }
        }
        try(var out=EndingLab.create("four-stage-audit.csv")){
            out.write("id,kind,p,q,s,t,w1,w2,w3,mode,bits,four,two,kept1,kept2,kept3,sha256,primary\n");
            for(var e:rules.entrySet()){
                long id=e.getKey();
                out.write(id+",four-stage,"+Run.join(e.getValue())+",6,4,2,-1,1023,10,4,1023,1023,1023,"+
                    HexFormat.of().formatHex(hashes.get(id).digest())+","+(primary.contains(id)?1:0)+"\n");
            }
        }
        System.out.println("Replayed "+n+" on 344 x 4. Primary "+primary.size());
    }
    void stress(int[] v){
        Arrays.fill(masks,(short)0);
        int[][] a=new int[9][],b=new int[9][],c=new int[9][],last=new int[9][];
        int[] beat=new int[9];
        for(int i=0;i<10;i++){
            int r=Four.opps[i],z=Four.truth[r],d=Four.y[r];
            f.prefix(Four.y,r);
            for(int k=0;k<9;k++){
                a[k]=f.shift(r,z,v[0],k-4);b[k]=f.shift(r,z,v[1],k-4);
                c[k]=f.shift(r,z,v[2],k-4);last[k]=f.shift(r,z,v[3],k-4);
            }
            for(int seed=0;seed<=256;seed++){
                f.tie(r,z,seed==0?Digits.TIE:930000000L+500009L*(seed-1));
                for(int k=0;k<9;k++){
                    int m=0;
                    for(int x=0;x<10;x++)if(last[k][x]*16+f.keys[x]>last[k][d]*16+f.keys[d])m|=1<<x;
                    beat[k]=m;
                }
                for(int j=0;j<9;j++){
                    int m1=Cascade.thin(a[j],f.keys,1023,6);
                    if((m1>>d&1)==0)continue;
                    for(int k=0;k<9;k++){
                        int m2=Cascade.thin(b[k],f.keys,m1,4);
                        if((m2>>d&1)==0)continue;
                        for(int l=0;l<9;l++){
                            int m3=Cascade.thin(c[l],f.keys,m2,2);
                            if((m3>>d&1)==0)continue;
                            int start=6561*seed+729*j+81*k+9*l;
                            for(int t=0;t<9;t++)if((m3&beat[t])==0)masks[start+t]|=1<<i;
                        }
                    }
                }
            }
        }
        if(masks[3280]!=1023)throw new IllegalStateException("Origin mismatch");
    }
    void collect(long id,BufferedWriter out)throws Exception{
        int[][] stats=new int[3][13];
        for(int[] s:stats){s[9]=10;s[11]=4;}
        for(int i=0;i<masks.length;i++){
            if(i==3280)continue;
            int[] s=stats[i<6561?1:i%6561==3280?0:2];
            int z=masks[i],h=Grid.hits[z],t=Grid.twos[z];
            s[0]++;if(Grid.rise[z])s[1]++;
            if(Grid.good[z]){s[2]++;if(h>=8)s[3]++;if(h>=9)s[4]++;if(h==10)s[5]++;}
            if(t==4)s[6]++;
            s[7]+=h;s[8]+=t;
            s[9]=Math.min(s[9],h);s[10]=Math.max(s[10],h);
            s[11]=Math.min(s[11],t);s[12]=Math.max(s[12],t);
        }
        if(stats[0][0]!=256||stats[1][0]!=6560||stats[2][0]!=1679360)throw new IllegalStateException("Sample size");
        for(int j=0;j<3;j++)out.write(id+","+j+","+Run.join(stats[j])+"\n");
    }
    public static void main(String[]args)throws Exception{
        Grid.init();
        var x=new FourAudit();x.load();x.replay();
        try(var out=EndingLab.create("four-stage-stress.csv")){
            out.write("id,test,n,up,both,both8,both9,both10,pairFull,sum4,sum2,lo4,hi4,lo2,hi2\n");
            for(var e:x.rules.entrySet()){
                x.stress(e.getValue());x.collect(e.getKey(),out);
            }
        }
        System.out.println("All stress results recorded");
    }
}
