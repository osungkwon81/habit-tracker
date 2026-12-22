import java.io.*;
import java.util.*;

final class Agreement {
    static final int BASE=660000001,M=Signals.M;
    static final int[] REQUIRED={5,7,9};
    final byte[][][] cells=new byte[Batch.LEN][6][M*3];
    final Signals f=new Signals();
    final Search engine=new Search();
    final int[] up=new int[9],down=new int[9],counts=new int[10],ranks=new int[9];
    final int[] offsets={-4,-3,-2,-1,0,1,2,3,4};
    final Batch batch=new Batch();
    void compute(int j){
        for(int k=0;k<9;k++){
            f.compute(j,offsets[k]);int[] v=f.score;
            int hi=v[0],lo=v[0],u=0,d=0,nHi=0,nLo=0;
            for(int x=0;x<10;x++){
                if(x>0){
                    if(v[x]>hi){hi=v[x];u=x;}else if(v[x]==hi)u=-1;
                    if(v[x]<lo){lo=v[x];d=x;}else if(v[x]==lo)d=-1;
                }
                if(v[x]>v[f.b])nHi++;
                if(v[x]<v[f.b])nLo++;
            }
            up[k]=u<0||nHi==0?-1:10*u+nHi;
            down[k]=d<0||nLo==0?-1:10*d+nLo;
        }
    }
    void encode(int[] votes,int j,byte[] dest){
        Arrays.fill(counts,0);int pick=-1;
        for(int v:votes)if(v>=0&&++counts[v/10]>=5)pick=v/10;
        int n=0;
        if(pick>=0){
            for(int v:votes)if(v>=0&&v/10==pick)ranks[n++]=v%10;
            Arrays.sort(ranks,0,n);
        }
        for(int cut=0;cut<3;cut++)
            dest[cut*M+j]=(byte)(n<REQUIRED[cut]?f.b:10*ranks[n-REQUIRED[cut]]+pick);
    }
    void cache(int from,int end){
        for(int r=from;r<=end;r++){
            f.history(Data.real,r-1);
            for(int k=0;k<4;k++)for(int p=1;p<6;p++){
                f.bind(r,k,p,Signals.TIE);
                byte[] dest=cells[Batch.idx(r,k)][p];
                for(int j=0;j<M;j+=2){
                    compute(j);encode(up,j,dest);encode(down,j+1,dest);
                }
            }
        }
        System.out.println("Rank consensus through "+end+" at "+java.time.Instant.now());
    }
    void set(int cut,int stop){
        engine.reset();
        for(int e=0;e<Data.E;e++){
            int r=Data.dates[e],k=Data.slot[r];if(r>stop)break;
            int w=e/64;long bit=1L<<(e&63);
            for(int p=1;p<6;p++){
                int truth=Data.real[r]/Data.pow[p]%10,b=Data.digit[r][k][p];
                for(int l=0;l<8;l++)engine.groups[l][p][Search.tag(l,r,k,p,Data.real[r-1]/Data.pow[p]%10)][w]|=bit;
                long[] hit=engine.success[p];if(b==truth)hit[w]|=bit;
                byte[] v=cells[Batch.idx(r,k)][p];
                for(int j=0;j<M;j++){
                    int info=v[cut*M+j],d=info%10,need=10-info/10;
                    if(d!=truth&&b!=truth)continue;
                    int low=b==truth?1:need,high=d==truth?10:need-1;
                    for(int t=low;t<=high;t++)hit[(10*j+t)*3+w]|=bit;
                }
            }
        }
        for(int p=1;p<6;p++)for(int j=1;j<6;j++)for(int w=0;w<3;w++)
            engine.upper[p][j][w]=j<=p?-1L:engine.upper[p][j-1][w]&engine.success[j][w];
    }
    int predict(Search.Model m,int cut,int r,int k){
        int x=Data.base[r][k];
        for(int p=1;p<=5;p++){
            int g=Search.tag(m.layout,r,k,p,Data.real[r-1]/Data.pow[p]%10);
            int rule=m.rules[p][g];
            if(rule==0)continue;
            int code=cells[Batch.idx(r,k)][p][cut*M+(rule-1)/10];
            if(code/10>=9-(rule-1)%10)x+=(code%10-Data.digit[r][k][p])*Data.pow[p];
        }
        return x;
    }
    Search.Model[][] train(int cutoff,BufferedWriter writer)throws Exception{
        var pool=new Search.Model[3][Search.COUNT];
        for(int cut=0;cut<3;cut++){
            set(cut,cutoff);
            engine.fit(cutoff==282,pool[cut]);
            for(int i=0;i<Search.COUNT;i++){
                int id=BASE+cut*Search.COUNT+i;
                writer.write(Data.join(cutoff,id,REQUIRED[cut])+","+pool[cut][i].row()+"\n");
            }
        }
        writer.flush();return pool;
    }
    void inspect(Search.Model[][] pool,int cutoff,BufferedWriter nominees)throws Exception{
        batch.canonical.clear();batch.trainNames.clear();
        int[] path=new int[Batch.LEN];
        for(int cut=0;cut<3;cut++){
            set(cut,345);
            Search.Best best=engine.new Best();
            int[] selected=null;
            for(int i=0;i<Search.COUNT;i++){
                int id=BASE+cut*Search.COUNT+i;
                var model=pool[cut][i];
                for(int r=2;r<346;r++)for(int k=0;k<4;k++)path[Batch.idx(r,k)]=predict(model,cut,r,k);
                Batch.Evaluation ev=new Batch.Evaluation(path);
                int[][] stats=engine.run(model,false,false,true);
                if(!Arrays.deepEquals(stats,ev.totals))throw new IOException("Score mismatch "+id);
                batch.record(cutoff,id,model.size(),path);
                best.consider(model,ev.part(cutoff==282),cutoff==282);
                if(best.best==model)selected=path.clone();
            }
            int id=BASE+cut*Search.COUNT+best.best.id-Search.BASE;
            System.out.println(cutoff+" support "+REQUIRED[cut]+" best "+id+" "+Data.join(best.stat));
            for(int r=2;r<346;r++){
                int j=Batch.idx(r,0);nominees.write(Data.join(cutoff,id,r,selected[j],selected[j+1],selected[j+2],selected[j+3])+"\n");
            }
        }
        System.out.println(cutoff+" unique "+batch.canonical.size()+" "+batch.trainNames.size());
    }
    public static void main(String[]args)throws Exception{
        Data.load();var app=new Agreement();
        try(var out=Data.create("agreement.csv");var rules=Data.create("agreement-rules.csv");var picked=Data.create("agreement-paths.csv")){
            app.batch.audit=out;
            out.write("id,fit,from,tier,p7,p6,p5,p4,p3,p1,f7,f6,f5,f4,f3,f1,size,edits,down,equal,up,keep1,add1,lose1,canonical,canonicalFit,sha256\n");
            rules.write("fit,case,agree,"+Search.header()+"\n");
            picked.write("fit,id,round,set1,set2,set3,set4\n");
            app.cache(2,282);
            var frozen=app.train(282,rules);
            app.cache(283,345);
            app.inspect(frozen,282,picked);
            var all=app.train(345,rules);
            app.inspect(all,345,picked);
        }
    }
}
