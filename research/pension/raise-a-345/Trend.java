import java.util.*;
import java.io.*;
import java.nio.file.*;

final class Trend {
    final Batch batch=new Batch();
    final Agreement a=new Agreement();
    final Map<Integer,Integer> cutoff=new HashMap<>();
    final Map<Integer,Search.Model> rules=new HashMap<>();
    final Map<Integer,int[]> slots=new HashMap<>();
    final Search.Model[] base;
    final int[] vote=new int[5],tmp=new int[5];
    Trend(int fit)throws Exception{
        base=Batch.load(fit);
        try(var in=Files.newBufferedReader(Path.of("members.csv"))){
            in.readLine();
            for(String line;(line=in.readLine())!=null;){
                String[] v=line.split(",");
                if(Integer.parseInt(v[1])==fit)slots.put(Integer.parseInt(v[0]),Arrays.stream(v,7,11).mapToInt(Integer::parseInt).toArray());
            }
        }
        try(var in=Files.newBufferedReader(Path.of("agreement-rules.csv"))){
            in.readLine();
            for(String line;(line=in.readLine())!=null;){
                int[] v=Arrays.stream(line.split(",")).mapToInt(Integer::parseInt).toArray();
                if(v[0]!=fit)continue;
                var m=new Search.Model(v[3]);int id=v[1];
                for(int p=1;p<=5;p++)System.arraycopy(v,10+4*(p-1),m.rules[p],0,4);
                rules.put(id,m);cutoff.put(id,(v[2]-5)/2);
            }
        }
        if(rules.size()!=3600)throw new IOException("Agreement incomplete");
    }
    void fill(boolean all){
        for(int r=2;r<Data.N;r++){
            if(!all&&Data.slot[r]<0)continue;
            batch.f.history(Data.real,r-1);a.f.history(Data.real,r-1);
            for(int k=0;k<4;k++){
                if(!all&&k!=Data.slot[r])continue;
                for(int p=1;p<=5;p++){
                    batch.f.bind(r,k,p,Signals.TIE);a.f.bind(r,k,p,Signals.TIE);
                    var v=batch.cached[Batch.idx(r,k)][p];var stable=a.cells[Batch.idx(r,k)][p];
                    for(int j=0;j<Signals.M;j+=2){
                        batch.f.compute(j,0);
                        v[j]=(byte)batch.f.code(1);v[j+1]=(byte)batch.f.code(-1);
                        a.compute(j);a.encode(a.up,j,stable);a.encode(a.down,j+1,stable);
                    }
                }
            }
        }
    }
    int predict(int id,int r,int k){
        if(id>=Agreement.BASE)return a.predict(rules.get(id),cutoff.get(id),r,k);
        if(id>=Portfolio.FIRST)id=slots.get(id)[k];
        if(id==0)return Data.base[r][k];
        if(id<Batch.VOTE)return batch.predict(base[id-Search.BASE],r,k);
        int[] use=Batch.peers((id-Batch.VOTE)/10);
        for(int j=0;j<5;j++)vote[j]=batch.predict(base[use[j]],r,k);
        return Batch.vote((id-Batch.VOTE)%10,vote,Data.base[r][k],tmp);
    }
    static boolean up(int[][] v,int j){
        for(int i=1;i<v.length;i++)if(v[i][j]<=v[i-1][j])return false;
        return true;
    }
    void log(int id,String[] data,BufferedWriter out)throws Exception{
        int[] summary=new int[12];
        int[][][] segments={new int[4][12],new int[4][12],new int[3][12]};
        for(int r:Data.dates){
            int k=Data.slot[r],d=Data.match(predict(id,r,k),Data.real[r]);
            if(d==0)throw new IOException("Last digit changed");
            for(int grade=0;grade<d;grade++){
                for(int j=k<2?grade:grade+6;j<12;j+=6){
                    summary[j]++;
                    if(r>=18)segments[0][(r-18)/82][j]++;
                    segments[1][(r-2)/86][j]++;
                    if(r>=157)segments[2][(r-157)/63][j]++;
                }
            }
        }
        if(data!=null)for(int j=0;j<12;j++)if(summary[j]!=Integer.parseInt(data[4+j]))throw new IOException("Totals disagree "+id);
        int first=0,all=0;
        for(int q=0;q<3;q++){
            boolean ok=true;
            for(int j=7;j<12;j++)ok&=up(segments[q],j);
            if(ok)all|=1<<q;
            if(up(segments[q],11))first|=1<<q;
        }
        out.write(Data.join(id,first,all));
        for(int[][] arr:segments)for(int[] v:arr)out.write(","+Data.join(v));
        out.write("\n");
    }
    public static void main(String[]args)throws Exception{
        Data.load();var t=new Trend(345);t.fill(false);
        int n=0;
        try(var out=Data.create("trends.csv")){
            out.write("id,firstMask,allMask");
            for(int w:new int[]{82,86,63})for(int i=1;i<=(w==63?3:4);i++)for(String g:"p7 p6 p5 p4 p3 p1 f7 f6 f5 f4 f3 f1".split(" "))out.write(",s"+w+"_"+i+"_"+g);
            out.write("\n");t.log(0,null,out);
            for(String file:List.of("audit.csv","portfolios.csv","agreement.csv"))try(var in=Files.newBufferedReader(Path.of(file))){
                in.readLine();for(String line;(line=in.readLine())!=null;){
                    var a=line.split(",");
                    if(a[1].equals("345")&&a[2].equals("2")&&!a[3].equals("0")){
                        t.log(Integer.parseInt(a[0]),a,out);n++;
                    }
                }
            }
        }
        System.out.println("Verified event records for "+n+" configurations");
    }
}
