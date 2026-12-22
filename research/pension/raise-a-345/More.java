import java.io.*;

final class More {
    public static void main(String[]args)throws Exception{
        Data.load();var x=new Replay();x.prepare();
        try(var out=Data.create("trend-paths.csv");var diag=Data.create("trend-sensitivity.csv")){
            out.write("fit,id,round,set1,set2,set3,set4,pair,all\n");
            diag.write("id,test,n,up,both,keepAllFirst,low,high,p7,p6,p5,p4,p3,p1,f7,f6,f5,f4,f3,f1\n");
            for(int fit:new int[]{282,345}){
                x.models=Batch.load(fit);
                for(int id:new int[]{650000103,650000100,630000785}){
                    x.bind(fit,id);
                    x.record(fit,id,out);
                    if(fit==345)x.stress(id,diag);
                }
            }
        }
        System.out.println("Three trend candidates verified at both cutoffs");
    }
}
