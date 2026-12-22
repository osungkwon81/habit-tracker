import java.nio.file.*;
import java.io.*;
import java.util.*;

final class Roll {
    final int[][][] original=new int[Data.N][3][4];
    final Agreement agreement=new Agreement();
    final Portfolio port=new Portfolio();
    final Batch batch=port.batch;
    final int LAST=282;
    void load()throws Exception{
        Arrays.fill(Data.dates,345);
        Arrays.fill(Data.slot,-1);
        List<String> rows=Files.readAllLines(Path.of("train.dat"));
        List<String> labels=Files.readAllLines(Path.of("train-truth.dat"));
        int n=0;
        for(int r=2;r<=LAST;r++){
            int[] row=Arrays.stream(rows.get(r-2).split(" ")).mapToInt(Integer::parseInt).toArray();
            int[] y=Arrays.stream(labels.get(r-2).split(" ")).mapToInt(Integer::parseInt).toArray();
            if(row[0]!=r||y[0]!=r)throw new IOException("Wrong order");
            Data.real[r-1]=row[1];Data.real[r]=y[2];
            for(int k=0;k<4;k++){
                int x=Data.base[r][k]=row[2+k];
                for(int j=0;j<3;j++)original[r][j][k]=row[6+4*j+k];
                for(int p=0;p<6;p++)Data.digit[r][k][p]=x/Data.pow[p]%10;
                int v=Data.match(x,y[2]);
                if(v>0){
                    Data.level[r]=v;Data.slot[r]=k;Data.dates[n++]=r;
                }
            }
        }
        if(n!=151)throw new IOException("Unexpected A training hits");
    }
    static void range(Search engine,int cutoff){
        Arrays.fill(engine.train,0L);
        for(int i=0;i<Data.E&&Data.dates[i]<=cutoff;i++)
            engine.train[i/64]|=1L<<(i&63);
    }
    void cache(){
        for(int r=2;r<=LAST;r++){
            batch.f.history(Data.real,r-1);
            for(int k=0;k<4;k++)for(int p=1;p<=5;p++){
                batch.f.bind(r,k,p,Signals.TIE);
                byte[] dest=batch.cached[Batch.idx(r,k)][p];
                for(int j=0;j<Signals.M;j+=2){
                    batch.f.compute(j,0);
                    dest[j]=(byte)batch.f.code(1);dest[j+1]=(byte)batch.f.code(-1);
                }
            }
        }
        agreement.cache(2,LAST);
    }
    void fold(int cutoff,BufferedWriter out,BufferedWriter config)throws Exception{
        int end=Math.min(cutoff+63,LAST);
        Search s=new Search();range(s,cutoff);
        s.build(Arrays.copyOf(Data.real,cutoff+1),2,cutoff);
        var m=new Search.Model(620000319);
        agreement.set(2,cutoff);range(agreement.engine,cutoff);
        agreement.engine.run(m,true,true,false);
        int[][] candidates=port.recipes;
        for(int r=2;r<=end;r++)for(int k=0;k<4;k++)candidates[0][Batch.idx(r,k)]=Data.base[r][k];
        for(int i=1;i<=1200;i++){
            var model=new Search.Model(Search.BASE+i-1);
            s.run(model,true,true,false);
            port.ids[i]=model.id;port.size[i]=model.size();
            for(int r=2;r<=end;r++)for(int k=0;k<4;k++)
                candidates[i][Batch.idx(r,k)]=batch.predict(model,r,k);
        }
        int[] temp=new int[5],v=new int[5];
        for(int i=0;i<2400;i++){
            int[] members=Batch.peers(i/10);int j=i+1201;
            port.ids[j]=Batch.VOTE+i;port.size[j]=0;
            for(int index:members)port.size[j]+=port.size[index+1];
            for(int t=0;t<4*(end-1);t++){
                for(int l=0;l<5;l++)v[l]=candidates[members[l]+1][t];
                candidates[j][t]=Batch.vote(i%10,v,candidates[0][t],temp);
            }
        }
        Portfolio.Stats[][] stats=port.per(cutoff,1);
        int[][] chosen=new int[2][4];
        config.write(cutoff+",B,"+m.row()+"\n");
        for(int c=0;c<2;c++){
            int[] ids=new int[4];
            for(int k=0;k<4;k++){
                int best=0;
                for(int i=1;i<=(c==0?1200:3600);i++){
                    if(c==1&&stats[k][i].drop>0)continue;
                    if(port.better(i,best,stats[k],Portfolio.PRIOR[c==0?0:4]))best=i;
                }
                chosen[c][k]=best;ids[k]=port.ids[best];
            }
            config.write(cutoff+","+(c==0?"C":"D")+","+Data.join(ids)+"\n");
        }
        for(int r=cutoff==LAST?2:cutoff+1;r<=end;r++){
            int[][] alt=new int[3][4];
            for(int k=0;k<4;k++){
                alt[0][k]=agreement.predict(m,2,r,k);
                for(int c=0;c<2;c++)alt[c+1][k]=candidates[chosen[c][k]][Batch.idx(r,k)];
            }
            if(cutoff==LAST){
                if(!Arrays.deepEquals(alt,original[r]))throw new IOException("Training replay mismatch "+r);
            }else{
                out.write((Data.join(r,Data.real[r-1])+","+Data.join(Data.base[r])+","+Data.join(alt[0])+","+Data.join(alt[1])+","+Data.join(alt[2])).replace(',',' ')+"\n");
            }
        }
        System.out.println("Fold through "+cutoff+" complete");
    }
    public static void main(String[] args)throws Exception{
        var task=new Roll();task.load();
        for(int p=1;p<6;p++){
            Arrays.fill(task.agreement.engine.protect[p],0);
            for(int i=0;i<Data.E;i++)if(Data.level[Data.dates[i]]>p)
                task.agreement.engine.protect[p][i/64]|=1L<<(i&63);
        }
        task.cache();
        try(var paths=Data.create("roll.dat");var config=Data.create("roll-members.csv")){
            for(int cutoff:new int[]{282,93,156,219})task.fold(cutoff,paths,config);
        }
    }
}
