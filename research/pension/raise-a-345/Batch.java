import java.io.*;
import java.nio.file.*;
import java.util.*;
import java.security.*;

final class Batch {
    static final int VOTE=630000001,LEN=344*4;
    static Search.Model[] load(int cutoff)throws Exception{
        Search.Model[] models=new Search.Model[Search.COUNT];
        var lines=Files.readAllLines(Path.of(cutoff==345?"full.csv":"frozen.csv"));
        for(int i=0;i<models.length;i++){
            int[] x=Arrays.stream(lines.get(i+1).split(",")).mapToInt(Integer::parseInt).toArray();
            var m=models[i]=new Search.Model(x[0]);
            for(int p=1;p<=5;p++)System.arraycopy(x,7+4*(p-1),m.rules[p],0,4);
            if(!m.row().equals(lines.get(i+1))||m.id!=i+Search.BASE)throw new IOException("Configuration mismatch");
        }
        return models;
    }
    static int[] peers(int key){
        int layout=key/30,choice=key%30;
        return new int[]{layout*150+choice,layout*150+choice+30,layout*150+choice+60,layout*150+choice+90,layout*150+choice+120};
    }
    static int mode(int[] v,int original,int minimum,boolean exclude){
        int best=original,n=minimum-1;
        for(int i=0;i<5;i++){
            int x=v[i];if(exclude&&x==original)continue;
            int cnt=0;for(int q=0;q<5;q++)if(v[q]==x)cnt++;
            if(cnt<minimum)continue;
            if(cnt>n||cnt==n&&(x==original||best!=original&&x<best)){best=x;n=cnt;}
        }
        return best;
    }
    static int vote(int method,int[] values,int base,int[] tmp){
        if(method==4||method==5)return mode(values,base,method-2,false);
        if(method>=8){
            for(int p=6;p>=2;p--){
                int mod=Data.pow[p],original=base%mod;
                for(int i=0;i<5;i++)tmp[i]=values[i]%mod;
                int hit=mode(tmp,original,method-6,false),count=0;
                for(int x:tmp)if(x==hit)count++;
                if(count>=method-6)return base-original+hit;
            }
            return base;
        }
        int value=base%10;
        for(int p=1;p<=5;p++){
            int mod=Data.pow[p];
            for(int i=0;i<5;i++)tmp[i]=values[i]/mod%10;
            value+=mod*mode(tmp,base/mod%10,method<4?method+2:method-4,method>=6);
        }
        return value;
    }
    static int idx(int r,int k){return (r-2)*4+k;}
    final Signals f=new Signals();
    final byte[][][] cached=new byte[LEN][6][Signals.M];
    void fill(){
        for(int r=2;r<Data.N;r++){
            f.history(Data.real,r-1);
            for(int k=0;k<4;k++)for(int p=1;p<=5;p++){
                f.bind(r,k,p,Signals.TIE);
                byte[] rec=cached[idx(r,k)][p];
                for(int j=0;j<Signals.M;j+=2){
                    f.compute(j,0);
                    rec[j]=(byte)f.code(1);rec[j+1]=(byte)f.code(-1);
                }
            }
        }
    }
    int predict(Search.Model m,int r,int k){
        int out=Data.base[r][k]%10;
        for(int p=1;p<=5;p++){
            int g=Search.tag(m.layout,r,k,p,Data.real[r-1]/Data.pow[p]%10);
            int rule=m.rules[p][g],d=Data.digit[r][k][p];
            if(rule>0){
                int info=cached[idx(r,k)][p][(rule-1)/10];
                if(info/10>=9-(rule-1)%10)d=info%10;
            }
            out+=Data.pow[p]*d;
        }
        return out;
    }
    static int[] path(Search.Model[] configs,int id,int shift,long seed){
        var f=new Signals();int[] out=new int[LEN],values=new int[5],tmp=new int[5];
        int[] use=id>=VOTE?peers((id-VOTE)/10):new int[]{id-Search.BASE};
        for(int r=2;r<Data.N;r++){
            f.history(Data.real,r-1);
            for(int k=0;k<4;k++){
                for(int i=0;i<use.length;i++)values[i]=configs[use[i]].issue(f,Data.real,r,k,seed,shift);
                out[idx(r,k)]=id<VOTE?values[0]:vote((id-VOTE)%10,values,Data.base[r][k],tmp);
            }
        }
        return out;
    }
    static final class Evaluation {
        final int[][] totals=new int[4][12];
        final int[][] changes=new int[4][6];
        final int[] levels=new int[346];
        int changed=0;
        Evaluation(int[] path){
            for(int r=2;r<Data.N;r++){
                int slot=-1,best=0;
                for(int k=0;k<4;k++){
                    int v=path[idx(r,k)];
                    if(v%10!=Data.base[r][k]%10||v<0||v>=1000000)throw new IllegalStateException("Slot shift");
                    if(v!=Data.base[r][k])changed++;
                    int z=Data.match(v,Data.real[r]);if(z>best){best=z;slot=k;}
                }
                if(slot!=Data.slot[r])throw new IllegalStateException("Eligibility changed "+r);
                levels[r]=best;
                for(int b=0;b<4;b++)if(r>=Search.bands[b]){
                    for(int j=0;j<best;j++){
                        totals[b][6+j]++;if(slot<2)totals[b][j]++;
                    }
                    int[] a=changes[b];
                    a[Integer.compare(best,Data.level[r])+1]++;
                    if(best==6)a[Data.level[r]==6?3:4]++;
                    else if(Data.level[r]==6)a[5]++;
                }
            }
        }
        int[][] part(boolean early){
            return early?new int[][]{Search.minus(totals[0],totals[3]),Search.minus(totals[1],totals[3])}:totals;
        }
    }
    static String digest(int[] path,int stop)throws Exception{
        var hash=MessageDigest.getInstance("SHA-256");
        for(int i=0;i<(stop-1)*4;i++){
            int v=path[i];hash.update((byte)(v>>16));hash.update((byte)(v>>8));hash.update((byte)v);
        }
        return HexFormat.of().formatHex(hash.digest());
    }
    final Search source=new Search();
    final Map<String,Long> canonical=new HashMap<>(),trainNames=new HashMap<>();
    final Map<String,String> expected=new HashMap<>();
    BufferedWriter audit;
    void record(int cutoff,int id,int size,int[] path)throws Exception{
        Evaluation e=new Evaluation(path);
        int tier=source.tier(e.part(cutoff==282),cutoff==282);
        String hash=digest(path,345),prior=cutoff==345?hash:digest(path,282);
        canonical.putIfAbsent(hash,(long)id);trainNames.putIfAbsent(prior,(long)id);
        for(int b=0;b<4;b++){
            int band=Search.bands[b];
            String key=id+","+cutoff+","+band+",";
            String scores=tier+","+Data.join(e.totals[b]);
            if(id<VOTE&&!scores.equals(expected.get(key)))throw new IOException("All slots disagree "+key+scores);
            audit.write(key+scores+","+size+","+e.changed+","+Data.join(e.changes[b])+","+canonical.get(hash)+","+trainNames.get(prior)+","+hash+"\n");
        }
    }
    void run(int cutoff)throws Exception{
        canonical.clear();trainNames.clear();
        Search.Model[] models=load(cutoff);
        int[][] raw=new int[models.length][LEN];
        for(int i=0;i<models.length;i++){
            var m=models[i];
            for(int r=2;r<Data.N;r++)for(int k=0;k<4;k++)raw[i][idx(r,k)]=predict(m,r,k);
            record(cutoff,m.id,m.size(),raw[i]);
        }
        System.out.println(cutoff+" primary unique "+canonical.size()+" training "+trainNames.size());
        int[] values=new int[5],tmp=new int[5],voted=new int[LEN];
        for(int key=0;key<240;key++){
            int[] members=peers(key);int size=0;
            for(int i:members)size+=models[i].size();
            for(int method=0;method<10;method++){
                for(int r=2;r<Data.N;r++)for(int k=0;k<4;k++){
                    int t=idx(r,k);
                    for(int j=0;j<5;j++)values[j]=raw[members[j]][t];
                    voted[t]=vote(method,values,Data.base[r][k],tmp);
                }
                record(cutoff,VOTE+key*10+method,size,voted);
            }
        }
        System.out.println(cutoff+" with votes "+canonical.size()+" training "+trainNames.size());
    }
    public static void main(String[]args)throws Exception{
        Data.load();var x=new Batch();
        try(var in=Files.newBufferedReader(Path.of("scores.csv"))){
            in.readLine();
            for(String line;(line=in.readLine())!=null;){
                int j=line.indexOf(',',line.indexOf(',',line.indexOf(',')+1)+1)+1;
                x.expected.put(line.substring(0,j),line.substring(j));
            }
        }
        x.fill();
        try(var out=Data.create("audit.csv")){
            out.write("id,fit,from,tier,p7,p6,p5,p4,p3,p1,f7,f6,f5,f4,f3,f1,size,edits,down,equal,up,keep1,add1,lose1,canonical,canonicalFit,sha256\n");
            x.audit=out;
            x.run(282);x.run(345);
        }
    }
}
