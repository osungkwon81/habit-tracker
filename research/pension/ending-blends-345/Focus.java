import java.util.*;
import java.nio.file.*;

// A paired diagnostic of recent performance on the same A and B scores.
// None of these interventions feed back into the chosen rules.
final class Focus {
    public static void main(String[] args)throws Exception{
        int[] data=EndingLab.read(345);var hist=new Inputs();
        hist.fill(data,2,345,EndingSignals.TIE,Inputs.archived());
        Fine.enroll();
        int[] picked={78073164,78070857};
        try(var out=EndingLab.create("focus.csv")){
            out.write("id,span,round,weighted,fixed\n");
            for(int id:picked){
                Fine.Rule rule=Fine.rules[id-Fine.BASE];
                if(rule.metric()!=1)throw new IllegalStateException("Expected stage metric");
                for(int r=2;r<=345;r++){
                    var d=hist.draws[r];
                    var f=new Fine.Round(d);
                    int[] original=d.gap[4*rule.w()+1];
                    d.gap[4*rule.w()+1]=new int[6];
                    int off=Inputs.set(f.predict(rule),4);
                    for(int span:new int[]{8,12,16,20,21,22,23,24,25,26,27,28,32,40,52,78}){
                        int[] gap=new int[6];
                        for(int j=0;j<6;j++)gap[j]=hist.cumulative[r-1][j]-hist.cumulative[Math.max(1,r-1-span)][j];
                        if(Inputs.SPANS[rule.w()]==span&&!Arrays.equals(gap,original))throw new IllegalStateException("Input drift");
                        d.gap[4*rule.w()+1]=gap;
                        out.write(id+","+span+","+r+","+Inputs.set(f.predict(rule),4)+","+off+"\n");
                    }
                    d.gap[4*rule.w()+1]=original;
                }
            }
        }
    }
}
