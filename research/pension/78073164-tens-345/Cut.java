import java.util.*;
import java.time.Instant;
import java.nio.file.*;
import java.io.*;

final class Cut {
    static final int BASE=90000001,K=Tens.K;
    static int first(int i){return i/4/K;}
    static int second(int i){return i/4%K;}
    static int count(int i){return i%4+3;}
    static String settings(int i){
        int p=first(i),q=second(i);
        return (BASE+i)+","+p/128+","+Tens.WINDOWS[p/16%8]+","+p/2%8+","+p%2+","+q/128+","+Tens.WINDOWS[q/16%8]+","+q/2%8+","+q%2+","+count(i)+",0";
    }
    static void order(Tens.Frame f,int p,int[] order){
        for(int j=0;j<10;j++)order[j]=(f.score[p][j]<<8)+(f.order[j]<<4)+j;
        Arrays.sort(order);
    }
    static int pick(Tens.Frame f,int i,int[] order){
        order(f,first(i),order);
        int best=-1,score=Integer.MIN_VALUE;
        for(int j=9;j>=10-count(i);j--){
            int x=order[j]&15;
            int s=(f.score[second(i)][x]<<4)+f.order[x];
            if(s>score){score=s;best=x;}
        }
        return best;
    }
    final int[][] early=new int[4*K][346],late=new int[K][346];
    final int[] all=new int[16],rate=new int[16],scores=new int[16],values=new int[16],h=new int[346],order=new int[10];
    final Tens.Frame f=new Tens.Frame();
    static final int[] limits={2,18,88,100,157,174,182,220,260,264,283,346};
    int peak,up,both,top,topValue,rateTop,rateValue,maxId;
    void setup(int[] y){
        Arrays.fill(h,-1);h[1]=y[1];
        for(int r=2;r<=345;r++){
            int x=Tens.end[r];
            if((Tens.mask[r]&(1<<x))!=0){
                f.prepare(h,r,x);
                for(int j=0;j<K;j++){
                    order(f,j,order);
                    int mask=0;
                    for(int pos=9;pos>=0;pos--){
                        int d=order[pos]&15;
                        if(d==y[r])late[j][r]=mask|1024;
                        mask|=1<<d;
                        if(pos>=4&&pos<=7)early[4*j+7-pos][r]=((mask>>y[r]&1)!=0?mask:1024);
                    }
                }
            }else{
                for(int[] e:early)e[r]=1024;
                for(int[] l:late)l[r]=1024;
            }
            h[r]=y[r];
        }
    }
    static int sum(int[] a,int[] b,int lo,int end){
        int s=0;
        for(int j=lo;j<end;j++)s+=((a[j]&b[j])-1)>>>31;
        return s;
    }
    static boolean better(int v,int i,int best,int id){return v>best||v==best&&i<id;}
    void search(int[] y){
        setup(y);
        Arrays.fill(scores,-1);Arrays.fill(values,-1);
        Arrays.fill(all,-1);Arrays.fill(rate,-1);
        up=both=peak=0;top=rateTop=topValue=rateValue=maxId=-1;
        for(int p=0;p<early.length;p++){
            int[] a=early[p];int group=p/512;
            for(int q=0;q<K;q++){
                int[] b=late[q];
                int idx=(p/4*K+q)*4+(p%4);
                int a1=sum(a,b,18,88),a2=sum(a,b,88,100);
                int a3=sum(a,b,100,157),a4=sum(a,b,157,174),a5=sum(a,b,174,182);
                int a6=sum(a,b,182,220),a7=sum(a,b,220,260),a8=sum(a,b,260,264);
                int a9=sum(a,b,264,283),a10=sum(a,b,283,346);
                int b1=a1+a2,b2=a3+a4+a5,b3=a6+a7+a8,b4=a9+a10;
                int total=b1+b2+b3+b4;
                if(total>peak||total==peak&&idx<maxId){peak=total;maxId=idx;}
                if(total<19||!(b1<b2&&b2<b3&&b3<b4))continue;
                int t1=a4+a5+a6,t2=a7+a8+a9,t3=a10;
                if(!(t1<t2&&t2<t3))continue;
                int a0=sum(a,b,2,18);
                int c1=a0+a1,c2=a2+a3+a4,c3=a5+a6+a7,c4=a8+a9+a10;
                if(total+a0<20||!(c1<c2&&c2<c3&&c3<c4))continue;
                up++;int value=total*256+t1+t2+t3;
                if(better(value,idx,topValue,top)){topValue=value;top=idx;}
                if(better(value,idx,scores[group],all[group])){scores[group]=value;all[group]=idx;}
                if(!(b1*45<b2*40&&b2*47<b3*45&&b3*54<b4*47&&t1*40<t2*32&&t2*41<t3*40&&
                  c1*44<c2*42&&c2*51<c3*44&&c3*55<c4*51))continue;
                both++;
                if(better(value,idx,rateValue,rateTop)){rateValue=value;rateTop=idx;}
                if(better(value,idx,values[group],rate[group])){values[group]=value;rate[group]=idx;}
            }
        }
    }
    int[] stats(int i){
        var v=new int[16];
        for(int r=2;r<=345;r++)if((early[first(i)*4+i%4][r]&late[second(i)][r])==0)Run.hit(v,r);
        return v;
    }
    void save()throws Exception{
        var set=new TreeSet<Integer>();set.add(maxId);
        for(int i:all)if(i>=0)set.add(i);
        for(int i:rate)if(i>=0)set.add(i);
        try(var out=EndingLab.create("cut-roster.csv")){
            out.write(Run.LABEL+",locked,post,three,peak,"+Run.METRICS+"\n");
            for(int i:set){
                int j=first(i)/128;
                out.write(settings(i)+",0,"+(all[j]==i?1:0)+","+(rate[j]==i?1:0)+","+(maxId==i?1:0)+","+Run.join(stats(i))+"\n");
            }
        }
        String summary=Run.join(new int[]{K*K*4,up,both,top+BASE,rateTop+BASE,maxId+BASE});
        Files.writeString(Path.of("cut-results.csv"),"count,up,both,top,rate,peak\n"+summary+"\n",StandardOpenOption.CREATE_NEW);
        System.out.println(summary);
        for(int i:new int[]{top,rateTop,maxId})if(i>=0)System.out.println(settings(i)+" | "+Run.join(stats(i)));
    }
    public static void main(String[] args)throws Exception{
        Tens.inputs();
        var c=new Cut();c.search(Tens.tens);c.save();
        int[] d=new int[346];Instant end=Instant.parse(args[0]);
        int k=0;long next=System.nanoTime()+90000000000L;
        try(var out=EndingLab.create("cut-null.csv")){
            out.write("trial,peak,top,rate,seconds\n");
            while(Instant.now().isBefore(end)){
                var random=new SplittableRandom(2026121720000L+k);
                for(int r=1;r<=345;r++)d[r]=random.nextInt(10);
                long from=System.nanoTime();c.search(d);
                long now=System.nanoTime();
                out.write(k+","+c.peak+","+c.topValue/256+","+c.rateValue/256+","+(now-from)/1e9+"\n");out.flush();k++;
                if(k==1||now>=next){
                    System.out.println("Cut "+k+" histories, last "+(now-from)/1e9);
                    if(k!=1)next=now+120000000000L;
                }
            }
        }
        System.out.println(k+" done "+Instant.now());
    }
}
