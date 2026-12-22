import java.io.*;
import java.nio.file.*;
import java.util.*;
import java.util.zip.GZIPOutputStream;

// Exploratory neighborhood of 77125197. Always keep all eight history lengths together.
public final class Fine {
    static final int BASE=78000001, COUNT=145152;
    static final String HEADER="id,groupCode,rawA,rawB,front,back,cut,metric,window";
    record Rule(int idx,int rawA,int rawB,int front,int back,int cut,int metric,int w){
        int id(){return BASE+idx;}
        boolean center(){return rawA==12&&rawB==8&&front==24&&back==8&&cut==7&&metric==3&&w==0;}
        String settings(){return id()+","+(idx/8)+","+rawA+","+rawB+","+front+","+back+","+cut+","+metric+","+Inputs.SPANS[w];}
    }
    static final class Round {
        final Inputs.Draw d;
        final int[][] a=new int[7][60],b=new int[9][60];
        Round(Inputs.Draw d){
            this.d=d;
            int[] x=d.scores[0],y=d.scores[8];
            for(int pos=10;pos<60;pos++){
                int other=x[(pos<30?50:10)+pos%10]-1024;
                for(int w=9;w<=15;w++)a[w-9][pos]=1024+((x[pos]-1024)*w+other*(16-w))/16;
                for(int w=4;w<=12;w++)b[w-4][pos]=(y[pos]*w+d.scores[11][pos]*(16-w))/16;
                if(a[3][pos]!=d.scores[7][pos]||b[4][pos]!=d.scores[13][pos])throw new IllegalStateException("Center signal");
            }
        }
        long predict(Rule z){
            int mask=1023^(1<<d.previous);
            long result=mask;
            int[] gap=d.gap[4*z.w+z.metric],p=a[z.rawA-9],q=b[z.rawB-4];
            for(int n=8;n>=4;n--){
                int weight=Math.max(0,Math.min(32,(n>=z.cut?z.front:z.back)+gap[9-n]));
                int gone=Blend.arg(p,q,10*(9-n),mask,weight,0,0,d.ties,false);
                mask^=1<<gone;
                result=Inputs.pack(result,n,mask);
            }
            return result;
        }
    }
    static final int[][] v=new int[COUNT][17];
    static final Rule[] rules=new Rule[COUNT];
    static int best=-1,passGroups=0,pass=0,peak=0;
    static final int[] count=new int[COUNT/8],floor=new int[COUNT/8],total=new int[COUNT/8];
    static void record(int[] row,int r,long path,int y){
        Trial.update(row,r,path,y);
        if(Inputs.kept(path,4,y))row[13+(r-2)/86]++;
    }
    static boolean enough(int[] row){
        return Trial.all(row)&&row[13]<row[14]&&row[14]<row[15]&&row[15]<row[16];
    }
    static boolean better(int i,int j){
        if(j<0)return true;
        int a=i/8,b=j/8;
        if(count[a]!=count[b])return count[a]>count[b];
        if(floor[a]!=floor[b])return floor[a]>floor[b];
        if(total[a]!=total[b])return total[a]>total[b];
        if(a!=b)return a<b;
        if(v[i][0]!=v[j][0])return v[i][0]>v[j][0];
        if(v[i][12]!=v[j][12])return v[i][12]>v[j][12];
        return i<j;
    }
    static void enroll(){
        int j=0;
        for(int a=9;a<=15;a++)for(int b=4;b<=12;b++)for(int f=20;f<=30;f+=2)for(int l=4;l<=14;l+=2)
            for(int c=7;c>=6;c--)for(int m=0;m<4;m++)for(int w=0;w<8;w++){
                rules[j]=new Rule(j,a,b,f,l,c,m,w);j++;
            }
        if(j!=COUNT)throw new IllegalStateException("Grid mismatch");
    }
    static void sensitivity(Inputs hist,int[] data,int first)throws Exception{
        try(var out=EndingLab.create("fine-ties.csv")){
            out.write("id,seed,"+Trial.SCORE+",q1,q2,q3,q4\n");
            for(int k=0;k<256;k++){
                hist.fill(data,2,345,400000000L+1013L*k,null);
                int[][] sums=new int[8][17];
                for(int r=2;r<=345;r++){
                    Round d=new Round(hist.draws[r]);
                    for(int i=0;i<8;i++)record(sums[i],r,d.predict(rules[first+i]),data[r-1]);
                }
                for(int i=0;i<8;i++)out.write(rules[first+i].id()+","+k+","+Trial.joined(sums[i])+"\n");
            }
        }
    }
    public static void main(String[] args)throws Exception{
        int[] data=EndingLab.read(345);
        Inputs hist=new Inputs();hist.fill(data,2,345,EndingSignals.TIE,Inputs.archived());
        Round[] frames=new Round[346];
        for(int r=2;r<=345;r++)frames[r]=new Round(hist.draws[r]);
        enroll();Arrays.fill(floor,346);
        Blend original=null;
        for(var c:Blend.ALL)if(c.id==77125197)original=c;
        int matched=0;
        for(Rule rule:rules){
            if(rule.center())matched++;
            int[] t=v[rule.idx];
            for(int r=2;r<=345;r++){
                long p=frames[r].predict(rule);
                if(rule.center()&&p!=original.generate(hist.draws[r]))throw new IllegalStateException("Parent mismatch "+r);
                record(t,r,p,data[r-1]);
            }
            int g=rule.idx/8;
            floor[g]=Math.min(floor[g],t[0]);total[g]+=t[0];
            if(enough(t)){
                pass++;peak=Math.max(peak,t[0]);
                if(++count[g]==1)passGroups++;
            }
        }
        if(matched!=1)throw new IllegalStateException("Missing reference");
        for(int i=0;i<COUNT;i++)if(enough(v[i])&&better(i,best))best=i;
        int[] distribution=new int[9];for(int x:count)distribution[x]++;
        String summary=COUNT+","+pass+","+passGroups+","+peak+","+(best<0?-1:rules[best].id())+","+Trial.joined(distribution);
        Files.writeString(Path.of("fine-summary.csv"),"tested,passed,groups,high,best,n0,n1,n2,n3,n4,n5,n6,n7,n8\n"+summary+"\n",StandardOpenOption.CREATE_NEW);
        try(var out=new BufferedWriter(new OutputStreamWriter(new GZIPOutputStream(Files.newOutputStream(Path.of("fine-scores.csv.gz"),StandardOpenOption.CREATE_NEW))))){
            out.write("id,"+Trial.SCORE+",q1,q2,q3,q4\n");
            for(Rule rule:rules)out.write(rule.id()+","+Trial.joined(v[rule.idx])+"\n");
        }
        System.out.println("Supplementary "+summary);
        if(best<0)return;
        int first=best-best%8;
        try(var out=EndingLab.create("fine-paths.csv");var cfg=EndingLab.create("fine-checked.csv")){
            out.write("id,round,prev,y,s9,s8,s7,s6,s5,s4\n");
            cfg.write(HEADER+","+Trial.SCORE+",q1,q2,q3,q4\n");
            for(int i=first;i<first+8;i++){
                Rule rule=rules[i];
                cfg.write(rule.settings()+","+Trial.joined(v[i])+"\n");
                for(int r=2;r<=345;r++){
                    long p=frames[r].predict(rule);
                    out.write(rule.id()+","+r+","+data[r-2]+","+data[r-1]);
                    for(int n=9;n>=4;n--)out.write(","+Inputs.set(p,n));
                    out.write("\n");
                }
            }
        }
        System.out.println("Selected additional group "+rules[best].settings()+" "+Trial.joined(v[best]));
        sensitivity(hist,data,first);
        System.out.println("Completed supplementary stability");
    }
}
