import java.io.*;
import java.nio.file.*;
import java.util.*;

final class Temporal extends Board{
    static final int CUT=282;
    final long[][][] accepted=new long[5][1024][K/64];
    final int[] combo=new int[K*128],solo=new int[K],full=new int[5],left=new int[5],mid=new int[5],tail=new int[5];
    final int[][] front=new int[3][5];
    final boolean[] live=new boolean[3];
    final long[][] chosen=new long[2][3];
    final int[][] points=new int[2][3];
    record Entry(int arm,int kind,int family,long id){}
    final ArrayList<Entry> roster=new ArrayList<>();
    void prepare(int[] y){
        if(y.length!=CUT+1)throw new IllegalArgumentException("Training cutoff");
        Arrays.fill(full,1023);
        int i=0;
        for(int r=2;r<y.length;r++){
            if(Head.prior[0][r][1]!=5)continue;
            f.bind(y,r,Head.suffix[r]);
            int[] keys=Head.tie(r,Head.suffix[r],Head.NORMAL);
            int d=y[r];target[i]=1<<d;
            for(int p=0;p<K;p++){
                f.eval(p,0,val[p]);
                for(int x=0;x<10;x++)sort[x]=val[p][x]*256+keys[x]*16+x;
                Arrays.sort(sort);int mask=0;
                for(int j=9;j>=0;j--){
                    int digit=sort[j]&15;
                    if(digit==d)beat[p][i]=mask;
                    mask|=ranks[i][p][9-j]=1<<digit;
                }
                if(ranks[i][p][0]==target[i])solo[p]|=1<<i;
            }
            for(int p=0;p<K;p++)for(int j=0;j<32;j++){
                int[] a=val[p],b=val[other(p,j)];
                next:for(int m=0;m<4;m++){
                    int top=(U[m]*a[d]+V[m]*b[d])*16+keys[d];
                    for(int x=0;x<10;x++)if((U[m]*a[x]+V[m]*b[x])*16+keys[x]>top)continue next;
                    combo[p*128+4*j+m]|=1<<i;
                }
            }
            for(int m=1;m<1024;m++){
                if((m&target[i])==0||Integer.bitCount(m)>4)continue;
                for(int p=0;p<K;p++)if((m&beat[p][i])==0)accepted[i][m][p>>>6]|=1L<<(p&63);
            }
            i++;
        }
        if(i!=5)throw new IllegalStateException("Early opportunities "+i);
    }
    void consider(int k,long id,int z){
        for(int arm=0;arm<2;arm++){
            int pointsHere=Sweep.ahead(arm,z,31);
            if(chosen[arm][k]==0||pointsHere>points[arm][k]||pointsHere==points[arm][k]&&id<chosen[arm][k]){
                chosen[arm][k]=id;points[arm][k]=pointsHere;
            }
        }
    }
    void early(){
        for(int p=0;p<K;p++)consider(0,ONE+p,solo[p]);
        for(int j=0;j<combo.length;j++)consider(1,MIX+j,combo[j]);
        for(int p=0;p<K;p++){
            for(int i=0;i<5;i++)left[i]=ranks[i][p][0];
            for(int k=0;k<6;k++){
                int active=0;
                for(int i=0;i<5;i++){
                    left[i]|=ranks[i][p][k+1];if((left[i]&target[i])!=0)active|=1<<i;
                }
                for(int q=0;q<K;q++){
                    int z=0;
                    for(int i=0;i<5;i++)if((left[i]&beat[q][i])==0)z|=1<<i;
                    consider(2,TWO+(p*K+q)*6+k,z&active);
                }
            }
        }
    }
    boolean keep(int p,int n,int width,int[] src,int[] dst){
        for(int i=0;i<n;i++)if(Integer.bitCount(beat[p][i]&src[i])>=width)return false;
        for(int i=0;i<n;i++){
            int mask=0,k=width;
            for(int x:ranks[i][p])if((src[i]&x)!=0){mask|=x;if(--k==0)break;}
            dst[i]=mask;
        }
        return true;
    }
    int first(int n,int[] src){
        for(int j=0;j<K/64;j++){
            long ok=-1L;
            for(int i=0;i<n;i++)ok&=accepted[i][src[i]][j];
            if(ok!=0)return 64*j+Long.numberOfTrailingZeros(ok);
        }
        return -1;
    }
    long triple(int g,int n){
        for(int p=g*128;p<(g+1)*128;p++){
            boolean any=false;
            for(int m=0;m<3;m++){live[m]=keep(p,n,5+m,full,front[m]);any|=live[m];}
            if(!any)continue;
            for(int q=0;q<K;q++){
                long best=Long.MAX_VALUE;
                for(int m=0;m<3;m++)if(live[m]&&keep(q,n,m+2,front[m],mid)){
                    int s=first(n,mid);
                    if(s>=0)best=Math.min(best,Cascade.id3(p,q,s,m));
                }
                if(best!=Long.MAX_VALUE)return best;
            }
        }
        return 0;
    }
    long fourth(int g,int n){
        for(int p=g*128;p<(g+1)*128;p++){
            if(!keep(p,n,6,full,left))continue;
            for(int q=0;q<K;q++){
                if(!keep(q,n,4,left,mid))continue;
                for(int s=0;s<K;s++){
                    if(!keep(s,n,2,mid,tail))continue;
                    int t=first(n,tail);if(t>=0)return Cascade.id4(p,q,s,t);
                }
            }
        }
        return 0;
    }
    void select()throws Exception{
        early();
        for(int a=0;a<2;a++){
            for(int k=0;k<3;k++)roster.add(new Entry(a,k,-1,chosen[a][k]));
            for(int k=3;k<5;k++)for(int g=0;g<Head.F;g++){
                int n=Integer.bitCount(Head.eligible[a]&31);
                long id=k==3?triple(g,n):fourth(g,n);
                roster.add(new Entry(a,k,g,id));
            }
        }
        try(var out=Head.create("frozen.csv")){
            out.write("arm,tier,family,id\n");
            for(Entry e:roster)out.write(Head.join(e.arm,e.kind,e.family)+","+e.id+"\n");
        }
    }
    void evaluate()throws Exception{
        try(var out=Head.create("temporal.csv");var details=Head.create("temporal-rounds.csv")){
            out.write("arm,tier,family,id,train2,train4,test2,test4,bits\n");
            details.write("arm,tier,family,id,round,set1,set2,set3,set4,hit2,hit4\n");
            for(var e:roster){
                if(e.id==0)continue;
                var rule=new Policy(e.id);
                int arm=e.arm,z=0,pos=0;
                int[] issue=new int[4];
                for(int r=2;r<Head.N;r++){
                    if(r<=CUT&&Head.prior[0][r][1]!=5)continue;
                    for(int k=0;k<4;k++){
                        int tail=Head.sets[arm][r][k];f.bind(Head.y,r,tail);
                        int d=rule.predict(f,Head.tie(r,tail,Head.NORMAL),val,null);
                        issue[k]=d*100000+tail;
                    }
                    int a=Cases.verify(r,arm,issue,2),b=Cases.verify(r,arm,issue,4);
                    if(b==6)z|=1<<pos;
                    if(Head.prior[0][r][1]==5)pos++;
                    if(r>CUT)details.write(Head.join(arm,e.kind,e.family)+","+e.id+","+r+","+Head.join(issue)+","+Head.join(a==6?1:0,b==6?1:0)+"\n");
                }
                if(e.kind>=3&&(z&31)!=(Head.eligible[arm]&31))throw new IOException("Training mismatch "+e.id);
                if(e.kind<3&&Sweep.ahead(arm,z,31)!=points[arm][e.kind])throw new IOException("Indexing "+e.id);
                out.write(Head.join(arm,e.kind,e.family)+","+e.id+","+Head.join(Integer.bitCount(z&139&31),Integer.bitCount(z&31),Integer.bitCount(z&139&992),Integer.bitCount(z&992),z)+"\n");
            }
        }
    }
    public static void main(String[]args)throws Exception{
        Head.init();
        var t=new Temporal();t.prepare(Arrays.copyOf(Head.y,CUT+1));t.select();t.evaluate();
        System.out.println("Frozen and evaluated "+t.roster.stream().filter(e->e.id()>0).count()+" rules");
    }
}
