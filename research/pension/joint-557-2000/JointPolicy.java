import java.util.*;

final class JointPolicy {
    private static final long SALT=0x6229D44E034A208FL;
    private final int[][] weights=new int[5][10], forms=new int[5][10];
    private final int[] last78=new int[100],suffixDelta=new int[100];

    JointPolicy(int[] past) {
        int[] count13=new int[10],count26=new int[10],count52=new int[10],count156=new int[10],after=new int[10];
        int gap=(10+past[past.length-1]%10-past[past.length-2]%10)%10;
        for(int i=0;i<past.length;i++) {
            int n=past[i], age=past.length-1-i,d=n%10;
            if(age<156) count156[d]++;
            if(age<52) count52[d]++;
            if(age<26) count26[d]++;
            if(age<13) count13[d]++;
            if(age<78) {
                last78[n%100]++;
                suffixDelta[n%100]+=age<26?2:-1;
            }
            if(age<78) for(int p=0;p<5;p++) {
                int place=switch(p) {case 0->100000;case 1->10000;case 2->1000;case 3->100;default->10;};
                forms[p][n/place%10]++;
            }
            if(age<156 && i>=2 && (10+past[i-1]%10-past[i-2]%10)%10==gap) after[d]++;
        }
        for(int d=0;d<10;d++) {
            int previous=0;
            for(int i=past.length-78;i<past.length-26;i++) if(past[i]%10==d) previous++;
            weights[0][d]=24;
            weights[1][d]=24+Math.max(-6,(2*count26[d]-previous)/2);
            weights[2][d]=20+Math.min(12*count13[d],Math.min(3*count52[d],count156[d]));
            weights[3][d]=20+4*after[d]+count156[d]/3;
            weights[4][d]=20+count156[d]/2+18/(count26[d]+2);
        }
    }

    int suffixChange(int n) {return suffixDelta[n%100];}

    private int middleSupport(int n) {
        int distance=0;
        n/=10;
        for(int i=4;i>=0;i--,n/=10) distance+=Math.abs(forms[i][n%10]-8);
        return 15+180/(12+distance);
    }

    private static int draw(int[] weights,int size,Random rnd) {
        int sum=0;
        for(int i=0;i<size;i++) sum+=weights[i];
        int cursor=rnd.nextInt(sum);
        for(int i=0;i<size;i++) if((cursor-=weights[i])<0) return i;
        throw new IllegalStateException("추첨 가중치 불일치");
    }

    int choose(int[] options,int size,int[] other,int[] issued,int count,int rule,long seed) {
        int profile=rule/4,style=rule%4;
        var rng=new Random(seed^SALT);
        int[] available=new int[10],opposing=new int[10];
        for(int i=0;i<size;i++) available[options[i]%10]++;
        if(other!=null && style==2) for(int n:other) opposing[n%10]++;
        int odd=0;
        for(int j=0;j<count;j++) odd+=issued[j]%2;
        if(style==1) {
            int[] byNumber=new int[size];
            for(int i=0;i<size;i++) {
                int n=options[i],d=n%10;
                byNumber[i]=Math.max(1,weights[profile][d]*middleSupport(n)/available[d]);
            }
            return options[draw(byNumber,size,rng)];
        }
        int[] byDigit=new int[10];
        for(int d=0;d<10;d++) if(available[d]>0) {
            byDigit[d]=weights[profile][d];
            if(style==2 && other!=null) byDigit[d]+=36/(opposing[d]+2);
            if(style==3 && count<5) byDigit[d]+=4*Math.max(0,d%2==0?2*odd-count:count-2*odd);
        }
        int digit=draw(byDigit,10,rng);
        int[] local=new int[size];
        for(int i=0;i<size;i++) if(options[i]%10==digit) {
            int n=options[i];
            local[i]=switch(style) {
                case 0 -> 20+2*last78[n%100];
                case 3 -> {
                    int repeats=0;
                    for(int j=0;j<count;j++) if(issued[j]/1000==n/1000) repeats++;
                    yield 18/(1+Math.min(repeats,5));
                }
                default -> 1;
            };
        }
        return options[draw(local,size,rng)];
    }
}
