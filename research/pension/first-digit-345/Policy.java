import java.util.*;

final class Policy {
    final long id;
    final int[] rules,width;
    final int u,v;
    final String type;
    Policy(long id){
        this.id=id;
        if(id>=Cascade.FOUR){
            long code=id-Cascade.FOUR;
            rules=decode(code,4);width=new int[]{6,4,2,1};type="four";
        }else if(id>=Cascade.THREE){
            long code=id-Cascade.THREE;int variant=(int)(code%3);
            rules=decode(code/3,3);width=new int[]{5+variant,2+variant,1};type="three";
        }else if(id>=Board.TWO){
            int code=(int)(id-Board.TWO);
            rules=decode(code/6,2);width=new int[]{2+code%6,1};type="two";
        }else if(id>=Board.MIX){
            int code=(int)(id-Board.MIX),p=code/128;
            rules=new int[]{p,Board.other(p,code/4%32)};width=new int[]{1};type="mix";
            u=Board.U[code%4];v=Board.V[code%4];return;
        }else{
            rules=new int[]{(int)(id-Board.ONE)};width=new int[]{1};type="one";
        }
        u=1;v=0;
    }
    static int[] decode(long code,int n){
        int[] p=new int[n];
        for(int j=n-1;j>=0;j--){p[j]=(int)(code%Head.K);code/=Head.K;}
        if(code!=0)throw new IllegalArgumentException("Out of range");return p;
    }
    int predict(Head f,int[] tie,int[][] values,int[] path){
        for(int p:rules)f.eval(p,0,values[p]);
        if(v!=0){
            int[] x=new int[10];
            for(int i=0;i<10;i++)x[i]=u*values[rules[0]][i]+v*values[rules[1]][i];
            int best=Head.select(x,tie,1023,1);if(path!=null)path[0]=best;
            return Integer.numberOfTrailingZeros(best);
        }
        return Cases.score(rules,width,values,tie,path);
    }
}
