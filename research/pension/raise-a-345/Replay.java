import java.io.*;
import java.util.*;
import java.nio.file.*;

final class Replay {
    static final long ALT=20261218860000L;
    final Signals f=new Signals();
    final int[] values=new int[5],tmp=new int[5];
    final Map<String,int[]> slots=new HashMap<>();
    final Map<String,String> hashes=new HashMap<>();
    final int[] trial=new int[Batch.LEN];
    final Search search=new Search();
    final int[][] members=new int[4][];
    final int[] methods=new int[4];
    Search.Model[] models;
    void prepare()throws Exception{
        for(String file:List.of("audit.csv","portfolios.csv")){
            try(var in=Files.newBufferedReader(Path.of(file))){
                in.readLine();for(String line;(line=in.readLine())!=null;){
                    String[] a=line.split(",");
                    if(a[2].equals("2"))hashes.put(a[1]+"-"+a[0],a[26]);
                }
            }
        }
        for(String line:Files.readAllLines(Path.of("members.csv")).subList(1,241)){
            String[] a=line.split(",");
            slots.put(a[1]+"-"+a[0],Arrays.stream(a,7,11).mapToInt(Integer::parseInt).toArray());
        }
        for(int r=2;r<Data.N;r++)for(int k=0;k<4;k++)trial[Batch.idx(r,k)]=Data.base[r][k];
        f.history(Data.real,345);
    }
    void bind(int cutoff,int id){
        int[] ids=slots.getOrDefault(cutoff+"-"+id,new int[]{id,id,id,id});
        for(int k=0;k<4;k++){
            int group=ids[k];
            if(group==0){members[k]=new int[0];methods[k]=-1;continue;}
            if(group<Batch.VOTE){members[k]=new int[]{group-Search.BASE};methods[k]=-1;continue;}
            members[k]=Batch.peers((group-Batch.VOTE)/10);
            methods[k]=(group-Batch.VOTE)%10;
        }
    }
    int issue(int r,int k,long seed,int shift){
        int[] m=members[k];
        if(m.length==0)return Data.base[r][k];
        for(int j=0;j<m.length;j++)values[j]=models[m[j]].issue(f,Data.real,r,k,seed,shift);
        return m.length==1?values[0]:Batch.vote(methods[k],values,Data.base[r][k],tmp);
    }
    void record(int cutoff,int id,BufferedWriter out)throws Exception{
        int[] path=new int[Batch.LEN];
        for(int r=2;r<Data.N;r++)for(int k=0;k<4;k++)path[Batch.idx(r,k)]=issue(r,k,Signals.TIE,0);
        var check=new Batch.Evaluation(path);
        if(!Batch.digest(path,345).equals(hashes.get(cutoff+"-"+id)))throw new IOException("Wrong replay "+cutoff+" "+id);
        for(int r=2;r<Data.N;r++){
            int j=Batch.idx(r,0);
            out.write(Data.join(cutoff,id,r,path[j],path[j+1],path[j+2],path[j+3],Data.slot[r]<2?check.levels[r]:0,check.levels[r])+"\n");
        }
    }
    void stress(int id,BufferedWriter out)throws Exception{
        for(int m=0;m<2;m++){
            int n=0,up=0,both=0,hold=0,low=999,hi=0;
            int[] sum=new int[12];
            for(int shift=-4;shift<=4;shift++){
                if((m==0)!=(shift==0))continue;
                for(int j=0;j<64;j++){
                    for(int r:Data.dates){
                        int k=Data.slot[r];
                        trial[Batch.idx(r,k)]=issue(r,k,ALT+500009L*j,shift);
                    }
                    var ev=new Batch.Evaluation(trial);
                    int tier=search.tier(ev.totals,false);
                    n++;if(tier>=1)up++;if(tier==3)both++;
                    if(ev.changes[0][5]==0)hold++;
                    low=Math.min(low,ev.totals[0][11]);hi=Math.max(hi,ev.totals[0][11]);
                    for(int p=0;p<12;p++)sum[p]+=ev.totals[0][p];
                }
            }
            out.write(Data.join(id,m,n,up,both,hold,low,hi)+","+Data.join(sum)+"\n");out.flush();
        }
    }
    public static void main(String[]args)throws Exception{
        Data.load();var x=new Replay();x.prepare();int cutoff=0,count=0;
        try(var out=Data.create("selected-paths.csv");var diag=Data.create("sensitivity.csv");var in=Files.newBufferedReader(Path.of("shortlist.csv"))){
            out.write("fit,id,round,set1,set2,set3,set4,pair,all\n");
            diag.write("id,test,n,up,both,keepAllFirst,low,high,p7,p6,p5,p4,p3,p1,f7,f6,f5,f4,f3,f1\n");
            in.readLine();
            for(String line;(line=in.readLine())!=null;){
                String[] cols=line.split(",");
                int fit=Integer.parseInt(cols[0]),id=Integer.parseInt(cols[1]);
                if(cutoff!=fit){x.models=Batch.load(fit);cutoff=fit;}
                x.bind(fit,id);x.record(fit,id,out);count++;
                if(fit==345)x.stress(id,diag);
            }
        }
        System.out.println(count+" final paths verified including set order");
    }
}
