import java.io.*;
import java.util.*;

final class Portfolio {
    static final int FIRST=650000001;
    static final int[][] PRIOR={{5,4,3,2,1},{1,2,3,4,5},{6},{2,3,4,5,1},{5,1,2,3,4}};
    final Batch batch=new Batch();
    final int[][] recipes=new int[3601][Batch.LEN];
    final int[] ids=new int[3601],size=new int[3601];
    static int index(int id){return id==0?0:id<Batch.VOTE?1+id-Search.BASE:1201+id-Batch.VOTE;}
    void prepare(int cutoff)throws Exception{
        var all=Batch.load(cutoff);
        for(int r=2;r<346;r++)for(int k=0;k<4;k++)recipes[0][Batch.idx(r,k)]=Data.base[r][k];
        for(int i=0;i<all.length;i++){
            ids[i+1]=all[i].id;size[i+1]=all[i].size();
            for(int r=2;r<346;r++)for(int k=0;k<4;k++)recipes[i+1][Batch.idx(r,k)]=batch.predict(all[i],r,k);
        }
        int[] tmp=new int[5],v=new int[5];
        for(int i=0;i<2400;i++){
            int[] members=Batch.peers(i/10);ids[1201+i]=Batch.VOTE+i;
            size[1201+i]=0;for(int j:members)size[1201+i]+=size[j+1];
            for(int t=0;t<Batch.LEN;t++){
                for(int j=0;j<5;j++)v[j]=recipes[members[j]+1][t];
                recipes[1201+i][t]=Batch.vote(i%10,v,recipes[0][t],tmp);
            }
        }
    }
    static final class Stats {
        final int[] values=new int[7];
        int edits,drop,lost;
    }
    Stats[][] per(int cutoff,int groupSize){
        int n=4/groupSize;
        Stats[][] stats=new Stats[n][ids.length];
        for(int i=0;i<ids.length;i++){
            for(int j=0;j<n;j++)stats[j][i]=new Stats();
            for(int r=2;r<=cutoff;r++){
                for(int k=0;k<4;k++){
                    int t=Batch.idx(r,k);
                    if(recipes[i][t]!=recipes[0][t])stats[k/groupSize][i].edits++;
                }
                int s=Data.slot[r];if(s<0)continue;
                int z=Data.match(recipes[i][Batch.idx(r,s)],Data.real[r]);
                Stats v=stats[s/groupSize][i];
                if(z<Data.level[r])v.drop++;
                if(z<6&&Data.level[r]==6)v.lost++;
                for(int j=1;j<z;j++)v.values[j]++;
                v.values[6]+=z-1+(z==6?3:0);
            }
        }
        return stats;
    }
    boolean better(int x,int y,Stats[] scores,int[] order){
        Stats a=scores[x],b=scores[y];
        for(int j:order)if(a.values[j]!=b.values[j])return a.values[j]>b.values[j];
        if(a.edits!=b.edits)return a.edits<b.edits;
        if(size[x]!=size[y])return size[x]<size[y];
        return ids[x]<ids[y];
    }
    void run(int cutoff,BufferedWriter config)throws Exception{
        batch.canonical.clear();batch.trainNames.clear();prepare(cutoff);
        int caseId=FIRST;
        for(int step:new int[]{2,1}){
            var stats=per(cutoff,step);
            for(int family=0;family<4;family++)for(int order=0;order<5;order++)for(int keep=0;keep<3;keep++){
                int[] picks=new int[4],path=new int[Batch.LEN];int cost=0;
                Set<Integer> used=new HashSet<>();
                for(int g=0;g<stats.length;g++){
                    int best=0;
                    for(int i=1;i<ids.length;i++){
                        if(family==0&&i>1200||family==1&&i<=1200||family==3&&(i>1200||size[i]>5))continue;
                        if(keep==0&&stats[g][i].drop>0||keep==1&&stats[g][i].lost>0)continue;
                        if(better(i,best,stats[g],PRIOR[order]))best=i;
                    }
                    if(used.add(best))cost+=size[best];
                    for(int k=g*step;k<(g+1)*step;k++){
                        picks[k]=ids[best];
                        for(int r=2;r<Data.N;r++){int t=Batch.idx(r,k);path[t]=recipes[best][t];}
                    }
                }
                config.write(Data.join(caseId,cutoff,step,family,order,keep,cost)+","+Data.join(picks)+"\n");
                batch.record(cutoff,caseId++,cost,path);
            }
        }
        System.out.println("Combined "+cutoff+" distinct "+batch.canonical.size()+" before cutoff "+batch.trainNames.size());
    }
    public static void main(String[]args)throws Exception{
        Data.load();var x=new Portfolio();x.batch.fill();
        try(var out=Data.create("portfolios.csv");var configs=Data.create("members.csv")){
            out.write("id,fit,from,tier,p7,p6,p5,p4,p3,p1,f7,f6,f5,f4,f3,f1,size,edits,down,equal,up,keep1,add1,lose1,canonical,canonicalFit,sha256\n");
            configs.write("id,fit,groupSize,family,order,keep,cost,set1,set2,set3,set4\n");
            x.batch.audit=out;
            x.run(282,configs);x.run(345,configs);
        }
    }
}
