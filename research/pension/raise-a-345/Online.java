import java.io.*;
import java.util.*;

final class Online {
    static final int[] WINDOW={16,52,156,345};
    static final int START=640000001;
    final Batch predictions=new Batch();
    final Search search=new Search();
    final Map<String,Integer> seen=new HashMap<>(),front=new HashMap<>();
    final int[][] paths=new int[Search.COUNT][Batch.LEN];
    final Search.Model[] rules=new Search.Model[Search.COUNT];
    Online(){
        for(int i=0;i<rules.length;i++)rules[i]=new Search.Model(Search.BASE+i);
    }
    void forward(int w)throws Exception{
        search.reset();
        int refresh=0;
        for(int r=2;r<=345;r++){
            int drop=r-WINDOW[w]-1;
            if(r==2||Data.slot[r-1]>=0&&r>2||drop>=2&&Data.slot[drop]>=0){
                if(r>2&&Data.slot[r-1]>=0)search.build(Data.real,r-1,r-1);
                Arrays.fill(search.train,0);
                for(int e=0;e<Data.E;e++){
                    int d=Data.dates[e];
                    if(d>=r)break;
                    if(d>=r-WINDOW[w])search.train[e/64]|=1L<<(e&63);
                }
                for(var rule:rules)search.run(rule,true,true,false);
                refresh++;
            }
            for(int i=0;i<rules.length;i++)for(int k=0;k<4;k++)paths[i][Batch.idx(r,k)]=predictions.predict(rules[i],r,k);
        }
        System.out.println(WINDOW[w]+" draws, "+refresh+" updates, completed "+java.time.Instant.now());
    }
    void log(int w,BufferedWriter out,BufferedWriter nominees)throws Exception{
        int[] lead={-1,-1},flag={-1,-1};int[][] high=new int[2][12];
        for(int i=0;i<rules.length;i++){
            int id=START+w*Search.COUNT+i;
            int[] rows=paths[i];
            var ev=new Batch.Evaluation(rows);
            String h=Batch.digest(rows,345),h0=Batch.digest(rows,282);
            seen.putIfAbsent(h,id);front.putIfAbsent(h0,id);
            int first=search.tier(ev.part(true),true),all=search.tier(ev.totals,false);
            for(int b=0;b<4;b++){
                out.write(Data.join(id,WINDOW[w],Search.BASE+i,Search.bands[b],first,all)+","+Data.join(ev.totals[b])+","+ev.changed+","+Data.join(ev.changes[b])+","+seen.get(h)+","+front.get(h0)+","+h+"\n");
            }
            for(int early=0;early<=1;early++){
                int tier=early==1?first:all;
                int[] values=ev.part(early==1)[0];
                boolean win=tier>flag[early];
                if(tier==flag[early])for(int j=11;j>=7;j--)if(values[j]!=high[early][j]){win=values[j]>high[early][j];break;}
                if(win){lead[early]=i;high[early]=values;flag[early]=tier;}
            }
        }
        for(int branch=0;branch<2;branch++){
            int i=lead[branch];
            for(int r=2;r<346;r++){
                int j=Batch.idx(r,0);
                nominees.write(Data.join(START+w*Search.COUNT+i,branch==0?345:282,r)+","+Data.join(Arrays.copyOfRange(paths[i],j,j+4))+"\n");
            }
        }
        out.flush();nominees.flush();
    }
    public static void main(String[]args)throws Exception{
        Data.load();var x=new Online();
        x.predictions.fill();
        try(var out=Data.create("online.csv");var selected=Data.create("online-examples.csv")){
            out.write("id,window,source,from,earlyTier,tier,p7,p6,p5,p4,p3,p1,f7,f6,f5,f4,f3,f1,edits,down,equal,up,keep1,add1,lose1,canonical,canonicalFit,sha256\n");
            selected.write("id,fit,round,set1,set2,set3,set4\n");
            for(int w=0;w<WINDOW.length;w++){x.forward(w);x.log(w,out,selected);}
        }
        System.out.println("Unique paths "+x.seen.size());
    }
}
