import java.io.*;
import java.nio.file.*;
import java.util.*;
import java.util.zip.GZIPInputStream;

// Keep the predeclared results. Also identify the highest ranked case in which
// disabling the tested mechanism actually changes at least one final four.
final class Effects {
    static long off(Blend c,Inputs.Draw d){
        int mask=1023^(1<<d.previous);
        long path=mask;
        int cut=c.family==1?4:c.family==2?6:c.cut;
        for(int n=8;n>=4;n--){
            int w=n>=cut?c.wa:c.wb;
            int digit=Blend.arg(d.scores[c.formA],d.scores[8+c.formB],(9-n)*10,mask,w,0,0,d.ties,false);
            mask^=1<<digit;path=Inputs.pack(path,n,mask);
        }
        return path;
    }
    static int[] test(Blend c,Inputs hist,int[] y){
        int[] v=new int[11];
        for(int r=18;r<=345;r++){
            Inputs.Draw d=hist.draws[r];
            long path=c.generate(d),reference=off(c,d);
            int a=Inputs.set(path,4),b=Inputs.set(reference,4),bit=1<<y[r-1];
            if(path!=reference)v[0]++;
            if(a!=b)v[1]++;
            if((a&bit)!=0)v[2]++;
            if((b&bit)!=0)v[3]++;
            if((a&bit)!=0&&(b&bit)==0)v[4]++;
            if((b&bit)!=0&&(a&bit)==0)v[5]++;
            int recovered=0;
            for(int s=8;s>=4;s--)recovered|=Inputs.set(path,s)&~Inputs.set(path,s+1);
            if(recovered!=0)v[6]++;
            if((recovered&a)!=0)v[7]++;
            if((recovered&a&bit)!=0)v[8]++;
            if(Inputs.kept(path,9,d.previous))v[9]++;
            if(Inputs.kept(path,4,d.previous))v[10]++;
        }
        return v;
    }
    public static void main(String[] args)throws Exception{
        int[] draws=EndingLab.read(345);
        var h=new Inputs();h.fill(draws,2,345,EndingSignals.TIE,Inputs.archived());
        var t=new Trial();
        int pos=0;
        try(var in=new BufferedReader(new InputStreamReader(new GZIPInputStream(Files.newInputStream(Path.of("scores.csv.gz")))))){
            String line=in.readLine();
            while((line=in.readLine())!=null){
                String[] s=line.split(",");
                if(Trial.id(pos)!=Integer.parseInt(s[0]))throw new IllegalStateException("Wrong ID");
                for(int j=0;j<13;j++)t.stats[pos][j]=Integer.parseInt(s[1+j]);
                pos++;
            }
        }
        if(pos!=Trial.N)throw new IllegalStateException("Incomplete scores");
        var ref=Files.readAllLines(Path.of("families.csv"));
        var samples=new TreeSet<Integer>();
        var active=new TreeSet<Integer>();
        var spec=Files.readAllLines(Path.of("checked.csv"));
        for(int i=1;i<spec.size();i++)samples.add(Integer.parseInt(spec.get(i).split(",")[0]));
        for(int fam=1;fam<=7;fam++){
            var list=new ArrayList<Integer>();
            for(Blend c:Blend.ALL)if(c.family==fam)list.add(c.index);
            list.sort((a,b)->a.equals(b)?0:t.better(a,b,2)?-1:1);
            if(Integer.parseInt(ref.get(fam).split(",")[3])!=Trial.id(list.get(0)))throw new IllegalStateException("Different ranking");
            for(int i:list){
                var c=Blend.ALL[i];
                if(test(c,h,draws)[1]==0)continue;
                samples.add(c.id);active.add(c.id);break;
            }
        }
        if(active.size()!=7)throw new IllegalStateException("Missing family");
        try(var effect=EndingLab.create("effects.csv");var cases=EndingLab.create("active.csv");var out=EndingLab.create("active-paths.csv")){
            effect.write("id,active,changedPath,changed4,hits,without,gained,lost,restored,restored4,restoredHit,prev9,prev4\n");
            cases.write(Blend.HEADER+","+Trial.SCORE+"\n");
            out.write("id,round,prev,y,s9,s8,s7,s6,s5,s4,without,weightFirst,weightLast\n");
            for(Blend c:Blend.ALL)if(samples.contains(c.id)){
                int[] v=test(c,h,draws);
                if(v[2]!=t.stats[c.index][0]||v[2]-v[3]!=v[4]-v[5])throw new IllegalStateException();
                effect.write(c.id+","+(active.contains(c.id)?1:0)+","+Trial.joined(v)+"\n");
                if(!active.contains(c.id))continue;
                cases.write(c.description()+","+Trial.joined(t.stats[c.index])+"\n");
                System.out.println(c.id+" "+Trial.joined(v));
                for(int r=2;r<=345;r++){
                    Inputs.Draw d=h.draws[r];
                    long p=c.generate(d);
                    out.write(c.id+","+r+","+d.previous+","+draws[r-1]);
                    for(int n=9;n>=4;n--)out.write(","+Inputs.set(p,n));
                    out.write(","+Inputs.set(off(c,d),4)+",-1,-1\n");
                }
            }
        }
    }
}
