import java.io.*;
import java.nio.file.*;
import java.util.*;
import java.time.*;

final class Search {
    static final int[] GROUPS={1,2,4,2,2,2,2,2},T={1,3,5,10,0};
    static final int BASE=620000001,RULES=10*Signals.M+1,COUNT=1200;
    static final int[] bands={2,18,157,283};
    static final long ALL=-1L;
    static int tag(int layout,int r,int k,int p,int last){
        return switch(layout){
            case 0->0;
            case 1->k/2;
            case 2->k;
            case 3->Data.digit[r][k][0]%2;
            case 4->Data.digit[r][k][0]/5;
            case 5->Data.digit[r][k][0]==Data.digit[r][k][p]?1:0;
            case 6->Signals.ring(last,Data.digit[r][k][p])<=2?1:0;
            case 7->k%2;
            default->throw new IllegalArgumentException();
        };
    }
    static final class Model {
        final int id,layout,bank,guard,threshold,objective;
        final int[][] rules=new int[6][4];
        Model(int number){
            id=number;int a=id-BASE;
            objective=a%2;a/=2;threshold=a%5;a/=5;guard=a%3;a/=3;bank=a%5;layout=a/5;
        }
        int size(){
            int n=0;
            for(int p=1;p<=5;p++)for(int id:rules[p])if(id!=0)n++;
            return n;
        }
        String row(){
            var buf=new StringBuilder(Data.join(id,layout,bank,guard,T[threshold],objective,size()));
            for(int p=1;p<=5;p++)buf.append(",").append(Data.join(rules[p]));
            return buf.toString();
        }
        int issue(Signals f,int[] y,int r,int k,long tie,int shift){
            int x=Data.base[r][k];
            for(int p=1;p<=5;p++){
                int block=tag(layout,r,k,p,y[r-1]/Data.pow[p]%10);
                int rule=rules[p][block];if(rule==0)continue;
                f.bind(r,k,p,tie);
                x+=(f.predict(rule,shift)-f.b)*Data.pow[p];
            }
            return x;
        }
    }
    static boolean inBank(int g,int f){
        return switch(g){
            case 0->true;
            case 1->f<8;
            case 2->(f>=8&&f<=11)||f==17||f==20||f==23;
            case 3->f>=12&&f<=16||f==22;
            case 4->f>=4&&f<=7||f==18||f==19||f==21;
            default->false;
        };
    }
    final int[][][] codes=new int[5][5][];
    final long[][] success=new long[6][3*RULES];
    final long[][][][] groups=new long[8][6][4][3];
    final long[][] protect=new long[6][3],periods=new long[4][3];
    final long[][][] upper=new long[6][6][3];
    final long[] pair=new long[3],train=new long[3];
    final Signals f=new Signals();
    final int[][] base=new int[4][12];
    Search(){
        for(int g=0;g<5;g++)for(int th=0;th<T.length;th++){
            int[] list=new int[RULES];int n=0;
            for(int p=0;p<Signals.M;p++)if(inBank(g,p/48))for(int t=1;t<=10;t++)
                if(T[th]==0||T[th]==t)list[n++]=10*p+t;
            codes[g][th]=Arrays.copyOf(list,n);
        }
        for(int e=0;e<Data.E;e++){
            int r=Data.dates[e],w=e/64;long bit=1L<<(e&63);
            if(Data.slot[r]<2)pair[w]|=bit;
            if(r<=282)train[w]|=bit;
            for(int i=0;i<4;i++)if(r>=bands[i])periods[i][w]|=bit;
            for(int p=1;p<6;p++)if(Data.level[r]>p)protect[p][w]|=bit;
        }
        for(int b=0;b<4;b++){
            for(int r=bands[b];r<Data.N;r++)for(int l=0;l<Data.level[r];l++){
                base[b][6+l]++;if(Data.slot[r]<2)base[b][l]++;
            }
        }
    }
    void reset(){
        for(int p=1;p<6;p++){
            Arrays.fill(success[p],0);
            for(int l=0;l<8;l++)for(long[] a:groups[l][p])Arrays.fill(a,0);
        }
    }
    void build(int[] y,int from,int end){
        f.history(y,end);
        for(int e=0;e<Data.E;e++){
            int r=Data.dates[e];if(r<from||r>end)continue;
            int k=Data.slot[r],w=e/64;long bit=1L<<(e&63);
            for(int p=1;p<6;p++){
                f.bind(r,k,p,Signals.TIE);
                int d=y[r]/Data.pow[p]%10;
                for(int l=0;l<8;l++)groups[l][p][tag(l,r,k,p,f.h[r-1][p])][w]|=bit;
                long[] hit=success[p];
                if(f.b==d)hit[w]|=bit;
                for(int i=0;i<Signals.M;i+=2){
                    f.compute(i,0);
                    for(int j=0;j<2;j++){
                        int info=f.code(j==0?1:-1),first=info%10,limit=10-info/10;
                        if(f.b!=d&&first!=d)continue;
                        int start=first==d?limit:1,last=f.b==d?limit-1:10;
                        if(f.b==d&&first==d){start=1;last=10;}
                        for(int t=start;t<=last;t++)hit[3*(10*(i+j)+t)+w]|=bit;
                    }
                }
            }
        }
        for(int p=1;p<6;p++)for(int j=1;j<6;j++)for(int w=0;w<3;w++)
            upper[p][j][w]=j<=p?ALL:upper[p][j-1][w]&success[j][w];
    }
    static int pop(long a,long b,long c){return Long.bitCount(a)+Long.bitCount(b)+Long.bitCount(c);}
    int score(int p,long a,long b,long c,int obj){
        int v=pop(a,b,c);
        if(obj==1)for(int j=p+1;j<=5;j++){
            long[] t=upper[p][j];v+=pop(a&t[0],b&t[1],c&t[2])*(j==5?4:1);
        }
        return v*256+pop(a&pair[0],b&pair[1],c&pair[2]);
    }
    int choose(Model m,int p,long a,long b,long c){
        if((a|b|c)==0)return 0;
        long[] hit=success[p];
        int idx=0,best=score(p,a&hit[0],b&hit[1],c&hit[2],m.objective);
        long[] pr=protect[m.guard==1?p:5];
        long x=m.guard==0?0:a&pr[0],y=m.guard==0?0:b&pr[1],z=m.guard==0?0:c&pr[2];
        for(int rule:codes[m.bank][m.threshold]){
            int j=3*rule;
            long u=hit[j]&a,v=hit[j+1]&b,w=hit[j+2]&c;
            if(((x&~u)|(y&~v)|(z&~w))!=0)continue;
            int s=score(p,u,v,w,m.objective);
            if(s>best){best=s;idx=rule;}
        }
        return idx;
    }
    int[][] run(Model m,boolean fit,boolean early,boolean detailed){
        long[] alive=(early?train:periods[0]).clone();
        int blocks=detailed?4:2;
        int[][] res=new int[blocks][12];
        for(int p=0;p<=5;p++){
            if(p>0){
                long[] pass=new long[3];
                for(int g=0;g<GROUPS[m.layout];g++){
                    long[] filter=groups[m.layout][p][g];
                    if(fit)m.rules[p][g]=choose(m,p,alive[0]&filter[0],alive[1]&filter[1],alive[2]&filter[2]);
                    int j=m.rules[p][g]*3;
                    for(int w=0;w<3;w++)pass[w]|=filter[w]&success[p][j+w];
                }
                for(int w=0;w<3;w++)alive[w]&=pass[w];
            }
            for(int b=0;b<blocks;b++)for(int w=0;w<3;w++){
                long t=alive[w]&periods[b][w];
                res[b][6+p]+=Long.bitCount(t);res[b][p]+=Long.bitCount(t&pair[w]);
            }
        }
        return res;
    }
    static int[] minus(int[] x,int[] y){
        int[] a=new int[x.length];for(int i=0;i<a.length;i++)a[i]=x[i]-y[i];return a;
    }
    int tier(int[][] res,boolean early){
        boolean all=true,pairUp=true,pairSafe=true;
        for(int b=0;b<2;b++)for(int p=1;p<=5;p++){
            int x=base[b][p]-(early?base[3][p]:0),y=base[b][6+p]-(early?base[3][6+p]:0);
            all&=res[b][6+p]>y;pairUp&=res[b][p]>x;pairSafe&=res[b][p]>=x;
        }
        return !all?0:pairUp?3:pairSafe?2:1;
    }
    static boolean better(int tier,int[] stats,Model m,int old,int[] last,Model prev){
        if(prev==null||tier!=old)return prev==null||tier>old;
        for(int j=11;j>=7;j--)if(stats[j]!=last[j])return stats[j]>last[j];
        return m.size()!=prev.size()?m.size()<prev.size():m.id<prev.id;
    }
    final class Best {
        int tier=-1,num,target,simul;Model best;int[] stat;
        void consider(Model m,int[][] result,boolean early){
            int t=Search.this.tier(result,early);
            if(t>0)target++;if(t==3)simul++;
            if(better(t,result[0],m,tier,stat,best)){
                tier=t;best=m;stat=result[0];
            }
            num++;
        }
        String summary(){return Data.join(best.id,tier,target,simul)+","+Data.join(stat);}
    }
    Best fit(boolean early,Model[] keep)throws Exception{
        var best=new Best();
        for(int i=0;i<COUNT;i++){
            Model m=new Model(i+BASE);
            int[][] res=run(m,true,early,false);
            if(keep!=null)keep[i]=m;
            best.consider(m,res,early);
        }
        return best;
    }
    static String header(){
        var s=new StringBuilder("id,layout,bank,guard,threshold,objective,size");
        for(int p=1;p<=5;p++)for(int j=0;j<4;j++)s.append(",p").append(p).append("g").append(j);
        return s.toString();
    }
    void save(String name,Model[] models)throws Exception{
        try(var out=Data.create(name)){
            out.write(header()+"\n");
            for(Model m:models)out.write(m.row()+"\n");
        }
    }
    void actual()throws Exception{
        reset();Model[] frozen=new Model[COUNT],full=new Model[COUNT];
        build(Arrays.copyOf(Data.real,283),2,282);
        var first=fit(true,frozen);save("frozen.csv",frozen);
        System.out.println("Selected at 282 "+first.summary());
        build(Data.real,283,345);
        var best=fit(false,full);save("full.csv",full);
        System.out.println("Selected at 345 "+best.summary());
        try(var out=Data.create("scores.csv")){
            out.write("id,fit,from,tier,p7,p6,p5,p4,p3,p1,f7,f6,f5,f4,f3,f1\n");
            for(int b=0;b<4;b++)out.write("0,0,"+bands[b]+",0,"+Data.join(base[b])+"\n");
            for(int branch=0;branch<2;branch++)for(Model m:branch==0?frozen:full){
                int[][] result=run(m,false,false,true);
                int tier=branch==0?tier(new int[][]{minus(result[0],result[3]),minus(result[1],result[3])},true):tier(result,false);
                for(int b=0;b<4;b++)out.write(Data.join(m.id,branch==0?282:345,bands[b],tier)+","+Data.join(result[b])+"\n");
            }
        }
        try(var out=Data.create("winners.csv")){
            out.write("cutoff,id,tier,strict4,strictBoth,p7,p6,p5,p4,p3,p1,f7,f6,f5,f4,f3,f1\n282,"+first.summary()+"\n345,"+best.summary()+"\n");
        }
    }
    public static void main(String[]args)throws Exception{
        Data.load();var search=new Search();search.actual();
        int n=0;Instant end=Data.stop();
        try(var out=Data.create("null.csv")){
            out.write("trial,id,tier,strict4,strictBoth,p7,p6,p5,p4,p3,p1,f7,f6,f5,f4,f3,f1,seconds\n");
            while(Instant.now().isBefore(end)){
                long start=System.nanoTime();
                int[] truth=Data.synthetic(n);search.reset();search.build(truth,2,345);
                var best=search.fit(false,null);
                out.write(n+","+best.summary()+","+(System.nanoTime()-start)/1e9+"\n");out.flush();
                if(++n==1||n%1024==0)System.out.println(n+" simulations "+Instant.now());
            }
        }
        System.out.println("Completed "+n+" "+Instant.now());
    }
}
