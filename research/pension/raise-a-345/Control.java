import java.io.*;
import java.time.*;
import java.util.*;

final class Control {
    final Search s=new Search();
    final long[][][] correct=new long[1201][6][3];
    final long[][] by=new long[4][3];
    final Search.Model[] modes=new Search.Model[1200];
    Control(){
        for(int j=0;j<1200;j++)modes[j]=new Search.Model(Search.BASE+j);
        for(int i=0;i<Data.E;i++)by[Data.slot[Data.dates[i]]][i/64]|=1L<<(i&63);
        for(int p=1;p<=5;p++)System.arraycopy(s.protect[p],0,correct[1200][p],0,3);
    }
    int[][] run(int[] y)throws Exception{
        s.reset();s.build(y,2,345);
        for(int i=0;i<1200;i++){
            var m=modes[i];s.run(m,true,false,false);
            Arrays.fill(correct[i][0],-1L);
            for(int p=1;p<=5;p++){
                Arrays.fill(correct[i][p],0);
                for(int k=0;k<Search.GROUPS[m.layout];k++){
                    var mask=s.groups[m.layout][p][k];
                    int off=3*m.rules[p][k];
                    for(int w=0;w<3;w++)correct[i][p][w]|=mask[w]&s.success[p][off+w]&correct[i][p-1][w];
                }
            }
        }
        int[][] results=new int[3][12];
        for(int k=0;k<4;k++){
            int[][] high=new int[3][6];
            int[] count=new int[6];
            for(int i=0;i<=1200;i++){
                int guard=0;
                for(int p=1;p<=5;p++){
                    var a=correct[i][p];var b=by[k];var ref=s.protect[p];
                    count[p]=Search.pop(a[0]&b[0],a[1]&b[1],a[2]&b[2]);
                    if(((b[0]&ref[0]&~a[0])|(b[1]&ref[1]&~a[1])|(b[2]&ref[2]&~a[2]))!=0)guard=p==5?2:1;
                }
                for(int j=guard;j<3;j++){
                    for(int p=5;p>0;p--){
                        if(count[p]==high[j][p])continue;
                        if(count[p]>high[j][p])System.arraycopy(count,0,high[j],0,6);
                        break;
                    }
                }
            }
            for(int j=0;j<3;j++)for(int p=1;p<6;p++){
                results[j][p+6]+=high[j][p];if(k<2)results[j][p]+=high[j][p];
            }
        }
        for(int[] row:results){row[0]=87;row[6]=192;}
        return results;
    }
    public static void main(String[]args)throws Exception{
        Data.load();var x=new Control();
        int[][] obs=x.run(Data.real);
        int[][] check={{87,23,12,8,8,8,192,53,27,19,17,17},{87,24,14,9,9,9,192,54,29,20,18,18},{87,24,14,9,9,9,192,56,29,21,19,18}};
        if(!Arrays.deepEquals(obs,check))throw new IOException("Selection mismatch "+Arrays.deepToString(obs));
        System.out.println("Three observed selections matched");
        int i=0;Instant end=Data.stop().minusSeconds(90);
        try(var out=Data.create("portfolio-null.csv")){
            out.write("trial,id,p7,p6,p5,p4,p3,p1,f7,f6,f5,f4,f3,f1\n");
            while(i<512&&Instant.now().isBefore(end)){
                int[][] res=x.run(Data.synthetic(i));
                for(int j=0;j<3;j++)out.write(Data.join(i,650000061+j)+","+Data.join(res[j])+"\n");
                out.flush();
                if(++i==1||i%128==0)System.out.println("Trial "+i+" "+Instant.now());
            }
        }
        System.out.println("Complete "+i+" "+Instant.now());
    }
}
