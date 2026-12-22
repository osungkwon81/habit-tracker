import java.nio.file.*;
import java.io.*;
import java.util.*;
final class OriginalWalk {
    static final int[] base={0,10,100,1000,10000,100000},k={0,2048,3072,4096,6144,4096};
    static final long seed=20261218345001L;
    static final int size=1<<20;
    static final int[] frozen={78073164-Fine.BASE,90621369-90000001,156236598-120000001,180723005-180000001,0,0};
    static final int[][] constants={{1392,5225,1402,5499},{937,2133,2814,1131}};
    final int[] h1=new int[346],h2=new int[346],h3=new int[346],h4=new int[346];
    final Tens.Frame ten=new Tens.Frame();
    final Features hundred=new Features();
    final Signals thousand=new Signals();
    final Digits fifth=new Digits();
    final Head head=new Head();
    final int[][] top=new int[Head.K][10];
    final int[] wins=new int[Fine.COUNT],leader=new int[6],peak=new int[6];
    final boolean fixed;
    final short[][] counts=new short[6][];
    final int[][] rules=new int[2][];
    int[][] scores;
    int[] tie;
    int current;
    OriginalWalk(boolean isFixed) {
        fixed=isFixed;
        if(fixed)System.arraycopy(frozen,0,leader,0,6);
        else{
            for(int p=1;p<=3;p++)counts[p]=new short[k[p]*k[p]*(p==1?4:5)];
            for(int p=4;p<=5;p++){
                counts[p]=new short[size];
                var random=new SplittableRandom(seed+500009L*p);
                rules[p-4]=new int[size*4];
                for(int j=0;j<4*size;j++)rules[p-4][j]=random.nextInt(k[p]);
            }
        }
        Arrays.fill(h1,-1);Arrays.fill(h2,-1);Arrays.fill(h3,-1);Arrays.fill(h4,-1);
    }
    void updateHistory(int r,int y,int best,int mask){
        Tens.mask[r]=mask;Tens.end[r]=y%10;Tens.tens[r]=h1[r]=y/10%10;
        Fixed.real[r]=h2[r]=y/100%10;Fixed.six[r]=best>=2?1:0;
        Three.digits[r]=h3[r]=y/1000%10;Three.five[r]=best>=3?1:0;
        Four.truth[r]=y%10000;Four.b[r]=Math.min(4,best);h4[r]=y/10000%10;
        Head.y[r]=y/100000;Head.suffix[r]=y%100000;
        for(int j=0,u=y;j<5;j++,u/=10){
            Head.pos[j][r]=u%10;Head.sum[r]+=u%10;Head.mask[r]|=1<<(u%10);
        }
    }
    void prepare(int p,int z,boolean train){
        int r=current;
        switch(p){
            case 1 -> {ten.prepare(h1,r,z);scores=ten.score;tie=ten.order;}
            case 2 -> {hundred.prepare(h2,r,z);scores=hundred.s;tie=hundred.order;}
            case 3 -> {thousand.prefix(h3,r);thousand.prepare(r,z);scores=thousand.scores;tie=thousand.keys;}
            case 4 -> {fifth.prefix(h4,r);fifth.prepare(r,z);scores=fifth.s;tie=fifth.keys;}
            case 5 -> {
                head.bind(Head.y,r,z);scores=top;tie=Head.tie(r,z,Head.NORMAL);
                if(train)for(int j=0;j<k[p];j++)head.eval(j,0,top[j]);
                else for(int j=0;j<4;j++){int f=nth(p,leader[p],j);head.eval(f,0,top[f]);}
            }
        }
    }
    int nth(int p,int id,int j){return fixed?constants[p-4][j]:rules[p-4][id*4+j];}
    int predict(int p,int id){
        if(p<=3){
            int w=p==1?4:5,m=Head.select(scores[id/w/k[p]],tie,1023,id%w+7-w);
            return Integer.numberOfTrailingZeros(Head.select(scores[id/w%k[p]],tie,m,1));
        }
        int mask=1023;
        for(int j=0;j<4;j++)mask=Head.select(scores[nth(p,id,j)],tie,mask,j==3?1:6-2*j);
        return Integer.numberOfTrailingZeros(mask);
    }
    void credit(int p,int id){
        int x=++counts[p][id];
        if(x>peak[p]||x==peak[p]&&id<leader[p]){leader[p]=id;peak[p]=x;}
    }
    void update(int p,int y){
        int count=k[p];
        int[] better=new int[count];
        for(int q=0;q<count;q++){
            int u=scores[q][y]*16+tie[y],b=0;
            for(int j=0;j<10;j++)if(scores[q][j]*16+tie[j]>u)b|=1<<j;
            better[q]=b;
        }
        if(p<=3){
            int w=p==1?4:5;
            for(int h=0;h<count;h++){
                int min=Integer.bitCount(better[h])+1;
                for(int n=Math.max(min,7-w);n<=6;n++){
                    int mask=Head.select(scores[h],tie,1023,n),offset=h*count*w+n-(7-w);
                    for(int q=0;q<count;q++)if((better[q]&mask)==0)credit(p,offset+q*w);
                }
            }
        }else{
            int[] top6=new int[count];for(int j=0;j<count;j++)top6[j]=Head.select(scores[j],tie,1023,6);
            int[] pool=rules[p-4];
            for(int i=0;i<size;i++){
                int x=i*4,m=top6[pool[x]];
                if((m&(1<<y))==0||Integer.bitCount(m&better[pool[x+1]])>3)continue;
                m=Head.select(scores[pool[x+1]],tie,m,4);
                if(Integer.bitCount(m&better[pool[x+2]])>1)continue;
                m=Head.select(scores[pool[x+2]],tie,m,2);
                if((m&better[pool[x+3]])==0)credit(p,i);
            }
        }
        for(int id=0;id<64;id++){
            int check=(int)((id*10000019L+p*1009+current)%counts[p].length);
            if(p<=3){
                int w=p==1?4:5,lim=check%w+7-w,h=check/w/count,q=check/w%count;
                boolean yes=Integer.bitCount(better[h])<lim&&(Head.select(scores[h],tie,1023,lim)&better[q])==0;
                if(yes!=(predict(p,check)==y))throw new IllegalStateException("Mask mismatch");
            }
        }
    }
    void run(int until,String file)throws Exception{
        Fine.enroll();
        List<String> raw=Files.readAllLines(Path.of("history.dat"));
        int[] last=new int[345];Arrays.fill(last,-1);
        int first=Integer.parseInt(raw.get(0).split(" ")[1]);last[0]=first%10;updateHistory(1,first,0,0);
        var inputs=new Inputs();
        try(var out=Files.newBufferedWriter(Path.of(file),StandardOpenOption.CREATE_NEW)){
            out.write("round,set1,set2,set3,set4,unit,tens,hundred,thousand,tenThousand,hundredThousand\n");
            for(int r=2;r<=until;r++){
                current=r;
                // At this point last[r-1] is still unknown. Derive the current end grid before revealing y.
                int[] forFrame=last.clone();forFrame[r-1]=0;
                int[] savePast=inputs.past.clone();
                inputs.fill(forFrame,r,r,EndingSignals.TIE,null);
                Fine.Round unit=new Fine.Round(inputs.draws[r]);
                System.arraycopy(savePast,0,inputs.past,0,savePast.length);
                int mask=Inputs.set(unit.predict(Fine.rules[leader[0]]),4);
                int[] chosen=new int[4];int bits=mask;
                for(int i=0;i<4;i++){
                    int x=Integer.numberOfTrailingZeros(bits);bits&=bits-1;
                    for(int p=1;p<=5;p++){
                        prepare(p,x,false);
                        x+=base[p]*predict(p,leader[p]);
                    }
                    chosen[i]=x;
                }
                out.write(""+r);for(int v:chosen)out.write(","+v);
                for(int j:leader)out.write(","+j);out.write("\n");
                int y=Integer.parseInt(raw.get(r-1).split(" ")[1]);last[r-1]=y%10;
                inputs.fill(last,r,r,EndingSignals.TIE,null);
                int depth=0;
                for(int v:chosen)for(int j=1,pow=10;j<=6;j++,pow*=10)if(v%pow==y%pow)depth=Math.max(depth,j);
                if(!fixed){
                    for(int i=0;i<Fine.COUNT;i++){
                        int m=Inputs.set(unit.predict(Fine.rules[i]),4);
                        if((m&(1<<last[r-1]))==0)continue;
                        int n=++wins[i];
                        if(n>peak[0]||n==peak[0]&&i<leader[0]){leader[0]=i;peak[0]=n;}
                    }
                    for(int p=1;p<=5&&p<=depth;p++){
                        prepare(p,y%base[p],true);update(p,y/base[p]%10);
                    }
                }
                updateHistory(r,y,depth,mask);
                if(r%63==30){out.flush();System.out.println(r+" "+Arrays.toString(peak));}
            }
        }
    }
    public static void main(String[] a)throws Exception{
        new OriginalWalk(a[0].equals("fixed")).run(Integer.parseInt(a[1]),a[2]);
    }
}
