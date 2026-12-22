import java.io.*;
import java.nio.file.*;
import java.util.*;
import java.util.zip.GZIPOutputStream;
import java.security.*;

final class Check {
    static final class Rule {
        final long id;
        final int p,q,s,w1,w2,mode,mask;
        final String kind;
        final int[] trials=new int[257*81],allDates=new int[729];
        final MessageDigest hash;
        int kept1,kept2;
        Rule(int id,int z)throws Exception{
            this.id=id;mask=z;
            hash=MessageDigest.getInstance("SHA-256");
            if(id>=Votes.BASE){
                kind="votes";p=Votes.p(id);q=Votes.q(id);s=-1;w1=w2=10;mode=Votes.mode(id);
            }else if(id>=Cascade.BASE){
                kind="cascade";p=Cascade.p(id);q=Cascade.q(id);s=Cascade.s(id);
                w1=Cascade.first(id);w2=Cascade.second(id);mode=-1;
            }else{
                kind=id>=Digits.CUT?"stage":"blend";p=Digits.p(id);q=Digits.q(id);s=-1;
                w1=w2=Digits.width(id);mode=-1;
            }
        }
        Rule(long id,int z)throws Exception{
            if(id<Expanded.BASE)throw new IllegalArgumentException("Expected an expanded panel");
            this.id=id;mask=z;
            hash=MessageDigest.getInstance("SHA-256");
            if(id>=Widths.BASE){
                kind="widths";p=Widths.p(id);q=Widths.q(id);s=Widths.s(id);
                w1=Widths.first(id);w2=Widths.second(id);mode=-1;
            }else if(id>=Cross.BASE){
                kind="cross";p=Cross.p(id);q=Cross.q(id);s=Cross.s(id);
                w1=5+Cross.width(id);w2=2+Cross.width(id);mode=-1;
            }else{
                kind="expanded";p=Expanded.p(id);q=Expanded.q(id);s=Expanded.s(id);
                w1=Expanded.first(id);w2=Expanded.second(id);mode=-1;
            }
        }
        int first(Digits f){
            return w1==10?1023:Cascade.thin(f.s[p],f.keys,1023,w1);
        }
        int second(Digits f,int mid){
            return s<0?mid:Cascade.thin(f.s[q],f.keys,mid,w2);
        }
        int choose(Digits f,int keep){
            if(mode>=0){
                int[] a=Votes.rank(f.s[p]),b=Votes.rank(f.s[q]);
                return f.old.pick(Votes.scores(a,b,mode),a,1,0,1023);
            }
            if(s>=0)return f.old.pick(f.s[s],f.s[s],1,0,keep);
            return f.choose(Math.toIntExact(id),keep);
        }
        void update(Digits f,int pos,int r,int z){
            int d=Four.y[r];
            int[][] x=new int[9][],y=new int[9][],mid=new int[9][];
            for(int k=0;k<9;k++){
                x[k]=f.shift(r,z,p,k-4);
                y[k]=f.shift(r,z,s>=0?s:q,k-4);
                if(s>=0)mid[k]=f.shift(r,z,q,k-4);
                if(mode>=0){x[k]=Votes.rank(x[k]);y[k]=Votes.rank(y[k]);}
            }
            for(int seed=0;seed<=256;seed++){
                f.tie(r,z,seed==0?Digits.TIE:930000000L+(seed-1)*500009L);
                for(int i=0;i<9;i++){
                    int m1=w1==10?1023:f.old.shortlist(x[i],w1);
                    if((m1>>d&1)==0)continue;
                    int a=seed==0&&s>=0?0:4,b=seed==0&&s>=0?8:4;
                    for(int j=a;j<=b;j++){
                        int m2=s<0?m1:Cascade.thin(mid[j],f.keys,m1,w2);
                        if((m2>>d&1)==0)continue;
                        for(int k=0;k<9;k++){
                            int win;
                            if(mode>=0){
                                int own=Votes.merge(x[i][d],y[k][d],mode)*16+f.keys[d];
                                win=d;
                                for(int other=0;other<10;other++){
                                    if(Votes.merge(x[i][other],y[k][other],mode)*16+f.keys[other]>own){win=-1;break;}
                                }
                            }else if(w1==10)win=f.old.pick(x[i],y[k],Digits.u(Math.toIntExact(id)),Digits.v(Math.toIntExact(id)),1023);
                            else win=f.old.pick(y[k],y[k],1,0,m2);
                            if(win==d){
                                if(j==4)trials[seed*81+i*9+k]|=1<<pos;
                                if(seed==0&&s>=0)allDates[i*81+j*9+k]|=1<<pos;
                            }
                        }
                    }
                }
            }
        }
        static int[] summarize(int[] v,int test){
            int n=0,up=0,both=0,min=11,max=0,total=0,pair=0,maxBoth=0,allPairs=0;
            for(int j=0;j<v.length;j++){
                boolean center=j%81==40;
                if(test==0&&(j<81||!center)||test==1&&(j>=81||center)||test==2&&(j<81||center)||test==3&&j==364)continue;
                int z=v[j];n++;
                if(Grid.rise[z])up++;
                if(Grid.good[z])both++;
                if(Grid.twos[z]==4)allPairs++;
                min=Math.min(min,Grid.hits[z]);max=Math.max(max,Grid.hits[z]);total+=Grid.hits[z];pair+=Grid.twos[z];
                if(Grid.good[z])maxBoth=Math.max(maxBoth,Grid.hits[z]);
            }
            if(n!=(new int[]{256,80,20480,728})[test])throw new IllegalStateException("Wrong denominator");
            return new int[]{n,up,both,allPairs,min,max,total,pair,maxBoth};
        }
        String setting(){
            return id+","+kind+","+p+","+q+","+s+","+w1+","+w2+","+mode+","+mask+","+Grid.hits[mask]+","+Grid.twos[mask]+","+kept1+","+kept2+","+HexFormat.of().formatHex(hash.digest());
        }
    }
    static TreeMap<Integer,Rule> roster()throws Exception{
        TreeMap<Integer,Rule> rules=new TreeMap<>();
        for(String name:List.of("blend-candidates","stage-candidates","cascade-candidates","votes-candidates","later")){
            try(var in=Files.newBufferedReader(Path.of(name+".csv"))){
                int pos=Arrays.asList(in.readLine().split(",")).indexOf("bits");
                for(String line;(line=in.readLine())!=null;){
                    String[] a=line.split(",");int id=Integer.parseInt(a[0]),bits=Integer.parseInt(a[pos]);
                    if(rules.containsKey(id)&&rules.get(id).mask!=bits)throw new IOException("Score conflict");
                    rules.put(id,new Rule(id,bits));
                }
            }
        }
        return rules;
    }
    static BufferedWriter zipped(String name)throws Exception{
        return new BufferedWriter(new OutputStreamWriter(new GZIPOutputStream(Files.newOutputStream(Path.of(name),StandardOpenOption.CREATE_NEW)),java.nio.charset.StandardCharsets.UTF_8));
    }
    static void replay(TreeMap<?,Rule> rules,String prefix)throws Exception{
        var f=new Digits();int n=rules.size();
        var all=rules.values().toArray(Rule[]::new);
        int[][] issued=new int[n][4],a=new int[n][4],b=new int[n][4];
        int pos=0;
        try(var out=zipped(prefix+"paths.csv.gz")){
            out.write("id,round,set1,set2,set3,set4,first1,first2,first3,first4,second1,second2,second3,second4,hits2,hits4\n");
            for(int r=2;r<=345;r++){
                f.prefix(Four.y,r);
                for(int k=0;k<4;k++){
                    int z=Four.sets[r][k];f.prepare(r,z);
                    for(int j=0;j<n;j++){
                        var rule=all[j];
                        int mid=a[j][k]=rule.first(f),keep=b[j][k]=rule.second(f,mid);
                        int chosen=rule.choose(f,keep);
                        if(chosen<0||chosen>9||Integer.bitCount(mid)!=rule.w1||Integer.bitCount(keep)!=rule.w2||
                            (keep&mid)!=keep||(keep>>chosen&1)==0)throw new IOException("Invalid digit "+rule.id);
                        issued[j][k]=10000*chosen+z;
                        rule.hash.update((byte)chosen);
                        if(z==Four.truth[r]){
                            if((mid>>Four.y[r]&1)==1)rule.kept1|=1<<pos;
                            if((keep>>Four.y[r]&1)==1)rule.kept2|=1<<pos;
                        }
                    }
                }
                for(int j=0;j<n;j++){
                    int pair=0,total=0;
                    for(int k=0;k<4;k++){
                        int v=issued[j][k];
                        if(v%10000!=Four.sets[r][k])throw new IOException("Four-digit drift");
                        if(v==Four.y[r]*10000+Four.truth[r]){total++;if(k<2)pair++;}
                    }
                    int expected=Four.b[r]==4?(all[j].mask>>pos&1):0;
                    if(total!=expected||pair!=(Four.a[r]==4?expected:0))throw new IOException("Hit mismatch "+all[j].id+" "+r);
                    out.write(all[j].id+","+r+","+Run.join(issued[j])+","+Run.join(a[j])+","+Run.join(b[j])+","+pair+","+total+"\n");
                }
                if(Four.b[r]==4)pos++;
            }
        }
        System.out.println("All "+n+" verified on 344 draws x 4, original order preserved and all hit masks reproduced.");
        for(int i=0;i<10;i++){
            int r=Four.opps[i];f.prefix(Four.y,r);
            for(var rule:all)if(Grid.rise[rule.mask])rule.update(f,i,r,Four.truth[r]);
        }
        try(var out=EndingLab.create(prefix+"audit.csv");var sensitivity=EndingLab.create(prefix+"stress.csv")){
            out.write("id,kind,p,q,s,w1,w2,mode,bits,four,two,kept1,kept2,sha256\n");
            sensitivity.write("id,test,n,up,both,pairFull,lo,hi,sum4,sum2,peakBoth\n");
            for(Rule rule:all){
                out.write(rule.setting()+"\n");
                if(!Grid.rise[rule.mask])continue;
                if(rule.mask!=rule.trials[40]||rule.s>=0&&rule.mask!=rule.allDates[364])throw new IOException("Offset mismatch "+rule.id);
                for(int t=0;t<(rule.s<0?3:4);t++)
                    sensitivity.write(rule.id+","+t+","+Run.join(Rule.summarize(t<3?rule.trials:rule.allDates,t))+"\n");
            }
        }
    }
    public static void main(String[] args)throws Exception{
        Grid.init();
        if(args.length==0){replay(roster(),"");return;}
        if(!List.of("expanded","cross","widths").contains(args[0]))throw new IllegalArgumentException("Unknown roster");
        TreeMap<Long,Rule> extra=new TreeMap<>();
        try(var in=Files.newBufferedReader(Path.of(args[0]+"-candidates.csv"))){
            in.readLine();
            for(String line;(line=in.readLine())!=null;){
                String[] a=line.split(",");long id=Long.parseLong(a[0]);
                extra.put(id,new Rule(id,Integer.parseInt(a[6])));
            }
        }
        replay(extra,args[0]+"-");
    }
}
