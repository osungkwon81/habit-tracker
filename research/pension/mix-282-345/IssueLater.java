import java.nio.file.*;
import java.util.*;
import java.io.*;

final class IssueLater {
    final Search.Model[] models=new Search.Model[Search.COUNT];
    final Search.Model b=new Search.Model(620000319);
    final int[][] picks=new int[2][4];
    final Roll earlier=new Roll();
    final Agreement a=earlier.agreement;
    final Signals f=new Signals();
    final int[] numbers=new int[5],temp=new int[5];
    void load()throws Exception{
        earlier.load();
        for(String line:Files.readAllLines(Path.of("roll-members.csv"))){
            if(!line.startsWith("282,"))continue;
            String[] v=line.split(",");
            if("B".equals(v[1])){
                for(int p=1;p<=5;p++)for(int k=0;k<4;k++)b.rules[p][k]=Integer.parseInt(v[9+4*(p-1)+k]);
                if(!line.equals("282,B,"+b.row()))throw new IOException("B rules");
            }else for(int k=0;k<4;k++)picks["C".equals(v[1])?0:1][k]=Integer.parseInt(v[k+2]);
        }
        for(String line:Files.readAllLines(Path.of("../raise-a-345/frozen.csv"))){
            if(line.startsWith("id,"))continue;
            int[] row=Arrays.stream(line.split(",")).mapToInt(Integer::parseInt).toArray();
            Search.Model m=models[row[0]-Search.BASE]=new Search.Model(row[0]);
            for(int p=1;p<=5;p++)System.arraycopy(row,7+4*(p-1),m.rules[p],0,4);
            if(!m.row().equals(line))throw new IOException("Frozen rule "+row[0]);
        }
    }
    int choose(int id,int r,int k){
        if(id==0)return Data.base[r][k];
        if(id<Batch.VOTE)return models[id-Search.BASE].issue(f,Data.real,r,k,Signals.TIE,0);
        int[] use=Batch.peers((id-Batch.VOTE)/10);
        for(int j=0;j<5;j++)numbers[j]=models[use[j]].issue(f,Data.real,r,k,Signals.TIE,0);
        return Batch.vote((id-Batch.VOTE)%10,numbers,Data.base[r][k],temp);
    }
    int consensus(int r,int k){
        int t=Batch.idx(r,k);
        for(int p=1;p<6;p++){
            int v=b.rules[p][k];if(v==0)continue;
            a.f.bind(r,k,p,Signals.TIE);
            int j=(v-1)/10;
            a.compute(j&~1);
            a.encode((j&1)==0?a.up:a.down,j,a.cells[t][p]);
        }
        return a.predict(b,2,r,k);
    }
    void process()throws Exception{
        load();int expected=283;
        try(var source=Files.newBufferedReader(Path.of("later.dat"))){
            for(String line;(line=source.readLine())!=null;){
                int[] input=Arrays.stream(line.split(" ")).mapToInt(Integer::parseInt).toArray();
                int r=input[0];if(r!=expected++||input.length!=18||r>345)throw new IOException("Input order");
                if(r==283&&Data.real[r-1]!=input[1])throw new IOException("Incorrect start");
                Data.real[r-1]=input[1];
                if(Data.real[r]!=0)throw new IOException("Unexpected current result");
                for(int k=0;k<4;k++){
                    int x=Data.base[r][k]=input[2+k];
                    for(int p=0;p<6;p++)Data.digit[r][k][p]=x/Data.pow[p]%10;
                }
                a.f.history(Data.real,r-1);f.history(Data.real,r-1);
                int[] computed=new int[12];
                for(int k=0;k<4;k++){
                    computed[k]=consensus(r,k);
                    computed[k+4]=choose(picks[0][k],r,k);
                    computed[k+8]=choose(picks[1][k],r,k);
                }
                for(int k=0;k<computed.length;k++)
                    if(input[6+k]!=computed[k])throw new IOException("Different result for round "+r+" slot "+k);
            }
        }
        if(expected!=346)throw new IOException("Incomplete sequence");
        System.out.println("Reconstructed all 756 individual forecasts from preceding results, given A");
    }
    public static void main(String[] args)throws Exception{
        new IssueLater().process();
    }
}
