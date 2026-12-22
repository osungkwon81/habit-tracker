import java.util.*;

final class Blend {
    static final int BASE=70000000;
    static final int[] VARIANTS={0,16,48,64,64,256,32*4,1024};
    static final int[] CUTS={8,7,6,5}, OTHER={8,7,5}, GAIN={1,2,4,32};
    static final int[] COUNT=new int[8];
    static final int[] anchor=new int[8];
    static final Blend[] ALL;
    static final String HEADER="id,family,typeA,typeB,lead,switchAt,leadWeight,tailWeight,window,metric,gain,bonus,consensusN,restoreN,threshold";
    static {
        var list=new ArrayList<Blend>();
        for(int fam=1;fam<=7;fam++){
            for(int ab=0;ab<128;ab++)for(int key=0;key<VARIANTS[fam];key++){
                var rule=new Blend(fam,ab,key,list.size());
                if(ab==0&&key==switch(fam){case 2->16;case 3->3;case 4->3;case 5->4*16+1;case 6->4*16+4;case 7->512+4*16+1;default->0;})
                    anchor[fam]=rule.index;
                list.add(rule);COUNT[fam]++;
            }
        }
        ALL=list.toArray(Blend[]::new);
    }
    final int id,index,family,formA,formB,first,cut,wa,wb,history,gain,bonus,consensus,rescue;
    final boolean allowPrevious;
    Blend(int fam,int ab,int key,int i){
        index=i;family=fam;id=BASE+fam*1000000+ab*VARIANTS[fam]+key+1;
        formA=ab/16;formB=ab/2%8;first=ab%2;
        int p=32,q=0,at=6,h=-1,k=0,b=0,d=0,v=0;
        switch(fam){
            case 1,2 -> {
                if(fam==2)at=OTHER[key/16];
                p=32-4*(key%4);q=4*(key/4%4);
            }
            case 3 -> {
                p=q=16+2*(key/16);
                d=4+key/4%4;
                b=8192*(1+key%4);
            }
            case 4 -> {
                v=7-key%4;
                p=32-4*(key/4%4);
                q=4*(key/16);
                at=v+1;
            }
            case 5,7 -> {
                h=key%256/4%32;
                k=GAIN[key%4];
                p=16+(key/128%2)*8;
                q=p;
                if(fam==7){
                    at=CUTS[key/256];
                    p=24+(key/128%2)*8;q=32-p;
                }
            }
            case 6 -> {
                h=key/4;
                p=q=16+4*(key%4);
            }
            default -> throw new IllegalArgumentException();
        }
        cut=at;wa=first==0?p:32-p;wb=first==0?q:32-q;
        history=h;gain=k;bonus=b;consensus=d;rescue=v;allowPrevious=fam==6;
    }
    String description(){
        return id+","+family+","+formA+","+formB+","+first+","+cut+","+wa+","+wb+","+
            (history<0?0:Inputs.SPANS[history/4])+","+(gain==0?-1:history%4)+","+gain+","+bonus+","+consensus+","+rescue+","+
            (family==6?(history%4+1)*5:0);
    }
    static int scaled(int[] a,int[] b,int offset,int x,int w){
        return a[offset+x]*w+b[offset+x]*(32-w);
    }
    static int arg(int[] a,int[] b,int base,int mask,int weight,int agree,int boost,int[] tie,boolean max){
        int best=max?Integer.MIN_VALUE:Integer.MAX_VALUE,chosen=-1;
        for(int bits=mask;bits!=0;bits&=bits-1){
            int x=Integer.numberOfTrailingZeros(bits);
            int s=((scaled(a,b,base,x,weight)+((agree>>x&1)*boost))<<4)+tie[x];
            if(max?s>best:s<best){best=s;chosen=x;}
        }
        return chosen;
    }
    long generate(Inputs.Draw f){
        int prevBit=1<<f.previous;
        int[] a=f.scores[formA],b=f.scores[8+formB];
        int mask=Inputs.ALL^prevBit;
        if(allowPrevious&&f.allow[history]){
            int remove=arg(a,b,0,mask,wa,0,0,f.ties,false);
            mask=Inputs.ALL^(1<<remove);
        }
        long path=mask;
        int consensusMask=bonus==0?0:Inputs.set(f.ref[0],consensus)&Inputs.set(f.ref[1],consensus);
        for(int n=8;n>=4;n--){
            int w=n>=cut?wa:wb;
            if(gain>0){
                int gap=f.gap[history][9-n];
                w=Math.max(0,Math.min(32,w+gain*gap));
            }
            int pos=(9-n)*10;
            int prior=mask;
            int gone=arg(a,b,pos,mask,w,consensusMask,bonus,f.ties,false);
            mask^=1<<gone;
            if(n==rescue){
                int other=1-first;
                int pool=Inputs.set(f.ref[other],4)&~prior&~prevBit;
                if(pool!=0){
                    int favor=other==0?32:0;
                    int add=arg(a,b,pos,pool,favor,0,0,f.ties,true);
                    int remove=arg(a,b,pos,mask,favor,0,0,f.ties,false);
                    if(scaled(a,b,pos,add,favor)>scaled(a,b,pos,remove,favor))
                        mask=(mask^(1<<remove))|(1<<add);
                }
            }
            path=Inputs.pack(path,n,mask);
        }
        return path;
    }
}
