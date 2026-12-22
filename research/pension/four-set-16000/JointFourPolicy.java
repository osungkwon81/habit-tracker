import java.util.*;

final class JointFourPolicy {
    private static final long SALT=0x6229D44E034A208FL;
    private static final int[] PLACE={100000,10000,1000,100,10};
    private final int[][] endWeights=new int[10][10], positions=new int[5][10];
    private final int[] endings=new int[100];

    JointFourPolicy(int[] previous) {
        int[] r16=new int[10], older48=new int[10],r26=new int[10],older52=new int[10];
        int[] r78=new int[10],r156=new int[10],condition=new int[10],shift=new int[10],gap=new int[10];
        Arrays.fill(gap,156);
        int latest=previous[previous.length-1];
        int prior=previous[previous.length-2];
        int change=Math.floorMod(latest%100-prior%100,100)/20;
        boolean equalParity=latest%2==prior%2;
        for(int i=0;i<previous.length;i++) {
            int n=previous[i], age=previous.length-1-i,d=n%10;
            if(age>=156) continue;
            if(age<16) r16[d]++;else if(age<64) older48[d]++;
            if(age<26) r26[d]++;else if(age<78) older52[d]++;
            r156[d]++;
            gap[d]=age;
            if(age<78) {
                r78[d]++;endings[n%100]++;
                for(int j=0;j<5;j++) positions[j][n/PLACE[j]%10]++;
            }
            if(i>=2) {
                if(equalParity==(previous[i-1]%2==previous[i-2]%2)) condition[d]++;
                if(change==Math.floorMod(previous[i-1]%100-previous[i-2]%100,100)/20) shift[d]++;
            }
        }
        for(int d=0;d<10;d++) {
            endWeights[0][d]=24;
            endWeights[1][d]=24+Math.max(-10,3*r16[d]-older48[d]);
            endWeights[2][d]=24+Math.max(-9,2*r26[d]-older52[d])/2;
            endWeights[3][d]=16+r78[d]+r156[d]/2;
            endWeights[4][d]=18+48/(r26[d]+2);
            endWeights[5][d]=18+condition[d];
            endWeights[6][d]=24+2*shift[d];
            endWeights[7][d]=18+r78[d]+Math.min(gap[d],30)/3;
            endWeights[8][d]=18+36/(3+Math.abs(2*r26[d]-older52[d]));
            endWeights[9][d]=16+Math.min(3*r26[d],r78[d])+r156[d]/3;
        }
    }

    private static int weighted(int[] weights,int length,Random random) {
        int total=0;
        for(int i=0;i<length;i++) total+=weights[i];
        int rest=random.nextInt(total);
        for(int i=0;i<length;i++) if((rest-=weights[i])<0) return i;
        throw new IllegalStateException("가중치에 적격 후보가 없습니다.");
    }

    private int support(int n) {
        int error=0;
        for(int p=0;p<5;p++) error+=Math.abs(8-positions[p][n/PLACE[p]%10]);
        return 14+90/(6+error);
    }

    private static int samePositions(int a,int b) {
        int count=0;
        for(int p=0;p<5;p++,a/=10,b/=10) if(a%10==b%10) count++;
        return count;
    }

    int next(int[] candidates,int size,int[] other,int[] prior,int count,int family,int forecast,int policy,long seed) {
        var random=new Random(seed^SALT);
        int[] choices=new int[10], opposites=new int[10], w=new int[10], numberWeights=new int[size];
        for(int i=0;i<size;i++) choices[candidates[i]%10]++;
        if(policy==1 && other!=null) for(int n:other) opposites[n%10]++;
        for(int d=0;d<10;d++) if(choices[d]>0) {
            int weight=endWeights[forecast][d];
            if(policy==1 && other!=null) weight+=42/(2+opposites[d]);
            if(family==2 && policy==4 && count<4) {
                int parity=0;
                for(int j=0;j<count;j++) if(prior[j]%2==d%2) parity++;
                weight+=4*Math.max(0,count-2*parity);
            }
            w[d]=weight;
        }
        int digit=weighted(w,10,random);
        for(int i=0;i<size;i++) {
            int n=candidates[i];
            if(n%10!=digit) continue;
            int overlap=0;
            if(policy==3 || policy==5) for(int j=0;j<count;j++) overlap+=samePositions(n/10,prior[j]/10);
            numberWeights[i]=switch(policy) {
                case 2 -> support(n);
                case 3 -> 36/(1+Math.min(overlap,12));
                case 4 -> 12+24/(1+endings[n%100]);
                case 5 -> (16+2*endings[n%100])/(1+Math.min(overlap,7));
                default -> 1;
            };
        }
        return candidates[weighted(numberWeights,size,random)];
    }
}
