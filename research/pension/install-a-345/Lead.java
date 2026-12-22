import java.util.*;
public final class Lead {
    private final int[] fifth=new int[346],last=new int[346],hundreds=new int[346];
    private final int r;
    private static final int[] shape={6,4,2,1},front={937,2133,2814,1131},next={1392,5225,1402,5499};
    private final Head engine=new Head();
    public Lead(List<String> ascending){
        r=ascending.size()+1;
        for(int j=1;j<r;j++){
            int value=Integer.parseInt(ascending.get(j-1));
            Head.y[j]=value/100000;fifth[j]=value/10000%10;
            last[j]=value%10;hundreds[j]=value/100%10;
            for(int a=0;a<5;a++){Head.pos[a][j]=value%10;value/=10;}
        }
    }
    private int[] score(int id,int z){
        int low=Math.max(1,r-156);
        double[] t=new double[10];int[] out=new int[10];
        int lag=id==1392?1:id==5225?5:7;
        if(id==1392||id==1402){
            for(int j=low+lag;j<r;j++)
                if((10+last[j]-last[j-lag])%10==(10+z%10-last[r-lag])%10)
                    t[fifth[j]]+=1./(1+(r-j)*1./(r-low));
        }else if(id==5225){
            int start=Math.max(1,r-90);
            for(int j=start+2*lag;j<r;j++){
                int a=Head.mod(fifth[r-lag]-fifth[r-2*lag]),b=Head.mod(fifth[j-lag]-fifth[j-2*lag]);
                t[Head.mod(fifth[j]+fifth[r-lag]-fifth[j-lag])]+=1./(1+Head.dist(a,b));
            }
        }else if(id==5499){
            for(int j=low+lag+1;j<r;j++){
                int a=Head.mod(fifth[j-1]-hundreds[j-1-lag]),b=Head.mod(fifth[r-1]-hundreds[r-1-lag]);
                t[Head.mod(fifth[j]+hundreds[r-lag]-hundreds[j-lag])]+=1./(1+Head.dist(a,b));
            }
        }else throw new IllegalArgumentException();
        double mean=0,peak=0;
        for(double a:t)mean+=a;mean/=10;
        for(double a:t)peak=Math.max(peak,Math.abs(a-mean));
        for(int d=0;d<10;d++)out[d]=peak<1e-10?0:(id%2==0?1:-1)*(int)Math.round((t[d]-mean)*1024/peak);
        return out;
    }
    public String fill(String four){
        int z=Integer.parseInt(four);
        int[] keys=new int[10],permutation={0,1,2,3,4,5,6,7,8,9};
        var rnd=new SplittableRandom(180723005000L+1009L*r+37L*z);
        for(int j=9;j>0;j--){int k=rnd.nextInt(j+1),x=permutation[j];permutation[j]=permutation[k];permutation[k]=x;}
        for(int i=0;i<10;i++)keys[permutation[i]]=i;
        int mask=1023;
        for(int j=0;j<4;j++)mask=Head.select(score(next[j],z),keys,mask,shape[j]);
        z+=Integer.numberOfTrailingZeros(mask)*10000;
        keys=Head.tie(r,z,Head.NORMAL);
        engine.bind(Head.y,r,z);
        mask=1023;
        int[] s=new int[10];
        for(int j=0;j<4;j++){
            engine.eval(front[j],0,s);
            mask=Head.select(s,keys,mask,shape[j]);
        }
        return Integer.toString(Integer.numberOfTrailingZeros(mask))+Integer.toString(z/10000)+four;
    }
}
