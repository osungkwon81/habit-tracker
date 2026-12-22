import java.io.*;
import java.time.*;
import java.util.*;

final class ExactControl {
    final Agreement a=new Agreement();
    final int[] original=Data.real.clone();
    boolean strict(int[][] val){
        for(int b=0;b<2;b++){
            int[] v=val[b],u=a.engine.base[b];
            for(int offset:new int[]{0,6}){
                if(v[offset]!=u[offset]||v[5+offset]<=u[5+offset])return false;
                for(int g=1+offset;g<5+offset;g++)if(v[g]-v[g+1]<=u[g]-u[g+1])return false;
            }
        }
        return true;
    }
    String simulate(int trial)throws Exception{
        int[] outcome=trial<0?original:Data.synthetic(trial);
        a.f.history(outcome,345);
        for(int r:Data.dates){
            int k=Data.slot[r];
            for(int p=1;p<6;p++){
                a.f.bind(r,k,p,Signals.TIE);
                byte[] dest=a.cells[Batch.idx(r,k)][p];
                for(int j=0;j<Signals.M;j+=2){
                    a.compute(j);a.encode(a.up,j,dest);a.encode(a.down,j+1,dest);
                }
            }
        }
        int n=0,high=0,first=0,fixed=0;
        int[] result=null;
        try{
            System.arraycopy(outcome,0,Data.real,0,Data.N);
            for(int cut=0;cut<3;cut++){
                a.set(cut,345);
                for(int i=0;i<Search.COUNT;i++){
                    var model=new Search.Model(Search.BASE+i);
                    int[][] v=a.engine.run(model,true,false,false);
                    boolean ok=strict(v);
                    if(ok){
                        n++;
                        high=Math.max(high,v[0][11]);
                        if(v[0][11]>=16)first++;
                    }
                    if(Agreement.BASE+cut*Search.COUNT+i==Exact.ID){
                        result=v[0];
                        fixed=ok?1:0;
                    }
                }
            }
        }finally{
            System.arraycopy(original,0,Data.real,0,Data.N);
        }
        if(trial<0&&(!Arrays.equals(result,new int[]{87,28,12,9,8,7,192,57,26,20,18,16})||high!=16||fixed!=1))
            throw new IOException("Exact control mismatch "+Arrays.toString(result)+" "+high);
        return Data.join(trial,n,high,first,fixed)+","+Data.join(result);
    }
    public static void main(String[]args)throws Exception{
        Data.load();var x=new ExactControl();
        Instant stop=Data.stop().minusSeconds(30);
        String reference=x.simulate(-1);
        System.out.println("Observed "+reference);
        try(var out=Data.create("exact-null.csv")){
            out.write("trial,exactCount,topFirst,atLeast16,fixedExact,p7,p6,p5,p4,p3,p1,f7,f6,f5,f4,f3,f1\n"+reference+"\n");
            int i=0;
            while(i<128&&Instant.now().isBefore(stop)){
                out.write(x.simulate(i)+"\n");out.flush();
                if(++i==1||i%32==0)System.out.println(i+" simulated histories "+Instant.now());
            }
            System.out.println("Complete "+i+" "+Instant.now());
        }
    }
}
