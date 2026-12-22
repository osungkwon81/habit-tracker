import java.util.*;

final class RatePolicies {
    private static final long RANDOM_SALT=0x6229D44E034A208FL;
    private static final int FULL=10;

    private final int[] s13=new int[10],s39=new int[10],s117=new int[10],s156=new int[10],gap=new int[10],tail78=new int[100];
    private final int[] parityTransition=new int[10],pairTransition=new int[10],expertWeight=new int[10];
    private final int[][] w=new int[6][10];

    RatePolicies(int[] old) {
        int last=old[old.length-1]%10, earlier=old[old.length-2]%10;
        Arrays.fill(gap,156);
        for (int i=0;i<old.length;i++) {
            int d=old[i]%10,age=old.length-1-i;
            gap[d]=age;
            if (age<13) s13[d]++;
            if (age<39) s39[d]++;
            if (age<117) s117[d]++;
            if (age<156) s156[d]++;
            if (age<78) tail78[old[i]%100]++;
            if (age<156 && i>=1 && old[i-1]%2==last%2) parityTransition[d]++;
            if (age<156 && i>=2 && old[i-1]%10==last && old[i-2]%2==earlier%2) pairTransition[d]++;
        }
        expertWeights(old);
        for (int d=0;d<FULL;d++) {
            int[] rates={9*s13[d],3*s39[d],s117[d]};
            Arrays.sort(rates);
            w[0][d]=24+rates[1];
            w[1][d]=24+Math.max(-12,3*s13[d]-(s39[d]-s13[d]+oldCount(old,d,39,52)));
            w[2][d]=36+s156[d]+Math.min(gap[d],40)/2;
            w[3][d]=24+parityTransition[d];
            w[4][d]=20+s117[d];
            w[5][d]=12+parityTransition[d]/4+5*pairTransition[d];
        }
    }

    private static int oldCount(int[] old,int digit,int from,int to) {
        int count=0;
        for(int age=from;age<to;age++) if (old[old.length-1-age]%10==digit) count++;
        return count;
    }

    private void expertWeights(int[] draws) {
        double[] loss=new double[3];
        for (int i=draws.length-52;i<draws.length;i++) {
            int[] recent=new int[10],longer=new int[10];
            for (int j=Math.max(0,i-78);j<i;j++) {
                int d=draws[j]%10;
                if (i-j<=13) recent[d]++;
                longer[d]++;
            }
            int target=draws[i]%10;
            double total=Math.min(i,78)+30;
            loss[0]-=Math.log(.1);
            loss[1]-=Math.log((recent[target]+2)/33.0);
            loss[2]-=Math.log((longer[target]+3)/total);
        }
        double min=Arrays.stream(loss).min().orElseThrow();
        for (int d=0;d<10;d++) {
            double mix=0,normal=0;
            double[] forecast={.1,(s13[d]+2)/33.0,(oldCount(draws,d,0,78)+3)/108.0};
            for (int k=0;k<forecast.length;k++) {
                double weight=Math.exp((min-loss[k])/2);
                normal+=weight;
                mix+=weight*forecast[k];
            }
            expertWeight[d]=(int)Math.round(500*mix/normal);
        }
    }

    int choose(int[] eligible,int eligibilityCount,int[] other,int[] issued,int count,int policy,long seed) {
        int[] size=new int[10],covered=new int[10],opponent=new int[10],weights=new int[10];
        boolean[] ending=new boolean[100];
        for (int i=0;i<eligibilityCount;i++) {
            int n=eligible[i],d=n%10;
            size[d]++;
            if (!ending[n%100]) {ending[n%100]=true;covered[d]++;}
        }
        int odd=0;
        for(int i=0;i<count;i++) odd+=issued[i]%2;
        if (other!=null) for(int n:other) opponent[n%10]++;
        int total=0;
        for(int d=0;d<10;d++) if (size[d]!=0) {
            weights[d]=switch(policy) {
                case 0,1,2,3 -> w[policy][d];
                case 4 -> w[4][d]+2*covered[d];
                case 5 -> expertWeight[d];
                case 6 -> w[5][d];
                case 7 -> 25+s117[d]+(count<5?3*Math.max(0,(d%2==0?2*odd-count:count-2*odd)):0);
                case 8 -> 20+s117[d]+covered[d];
                case 9 -> 12+s117[d]+(count<5 && other!=null?36/(opponent[d]+2):0);
                default -> throw new IllegalArgumentException("알 수 없는 발급 방법 "+policy);
            };
            total+=weights[d];
        }
        var random=new Random(seed^RANDOM_SALT);
        int draw=random.nextInt(total),selected=-1;
        for (int d=0;d<10;d++) if ((draw-=weights[d])<0) {selected=d;break;}
        if (policy!=8) {
            int order=random.nextInt(size[selected]);
            for(int i=0;i<eligibilityCount;i++) if (eligible[i]%10==selected && order--==0) return eligible[i];
        }
        int[] suffixWeights=new int[100];
        int score=0;
        for(int i=0;i<eligibilityCount;i++) {
            int n=eligible[i];
            if(n%10!=selected || suffixWeights[n%100]!=0) continue;
            suffixWeights[n%100]=18/(1+Math.min(tail78[n%100],5));
            score+=suffixWeights[n%100];
        }
        int target=random.nextInt(score),suffix=-1;
        for(int k=0;k<100;k++) if ((target-=suffixWeights[k])<0) {suffix=k;break;}
        int matches=0;
        for(int i=0;i<eligibilityCount;i++) if (eligible[i]%100==suffix) matches++;
        int index=random.nextInt(matches);
        for(int i=0;i<eligibilityCount;i++) if (eligible[i]%100==suffix && index--==0) return eligible[i];
        throw new IllegalStateException("적격 후보 추첨 오류");
    }
}
