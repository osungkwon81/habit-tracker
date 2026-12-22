import java.util.*;

final class SelectiveTail {
    private static final long SALT=0x6229D44E034A208FL;
    private static final int[] PLACE={100000,10000,1000,100,10};
    private final int[][] weights=new int[12][10], position=new int[5][10];
    private final int[] tails=new int[100];

    SelectiveTail(int[] draws) {
        int[][] recent=new int[8][10];
        int[] limits={8,14,26,39,40,56,78,156};
        int[] transition=new int[10],parity=new int[10],wait=new int[10];
        Arrays.fill(wait,156);
        int latest=draws[draws.length-1]%10;
        for(int i=Math.max(0,draws.length-156);i<draws.length;i++) {
            int a=draws.length-1-i,n=draws[i],d=n%10;
            wait[d]=a;
            for(int j=0;j<limits.length;j++) if(a<limits[j]) recent[j][d]++;
            if(i>0 && draws[i-1]%10==latest) transition[d]++;
            if(i>0 && draws[i-1]%2==latest%2) parity[d]++;
            if(a<78) {
                tails[n%100]++;
                for(int p=0;p<5;p++) position[p][n/PLACE[p]%10]++;
            }
        }
        for(int d=0;d<10;d++) {
            int r8=recent[0][d],r14=recent[1][d],r26=recent[2][d],r39=recent[3][d],r78=recent[6][d],r156=recent[7][d];
            weights[0][d]=28;
            weights[1][d]=28+Math.max(-10,5*r8-recent[4][d]);
            weights[2][d]=28+Math.max(-10,4*r14-recent[5][d]);
            weights[3][d]=24+Math.max(-8,3*r26-r78)/2;
            weights[4][d]=22+90/(r78+4);
            weights[5][d]=24+4*transition[d];
            weights[6][d]=18+Math.min(2*r39,r156/2);
            weights[7][d]=22+Math.min(36,wait[d])/3;
            weights[8][d]=24+Math.max(-8,2*r78-r156)/2;
            weights[9][d]=16+36/(r26+2)+(r78-r26)/2;
            weights[10][d]=18+parity[d]/2;
            weights[11][d]=18+Math.max(-8,3*r26-r78)/2+r156/3;
        }
    }

    private static int draw(int[] weights,int len,Random rng) {
        int sum=0;
        for(int i=0;i<len;i++) sum+=weights[i];
        int cursor=rng.nextInt(sum);
        for(int i=0;i<len;i++) if((cursor-=weights[i])<0) return i;
        throw new IllegalStateException("가중치 추첨 실패");
    }

    private int middleSupport(int n) {
        int distance=0;
        for(int i=0;i<5;i++) distance+=Math.abs(8-position[i][n/PLACE[i]%10]);
        return 16+96/(6+distance);
    }

    private static int overlap(int a,int b) {
        int count=0;
        for(int i=0;i<5;i++,a/=10,b/=10) if(a%10==b%10) count++;
        return count;
    }

    int pick(int[] eligible,int size,int[] other,int[] prior,int count,int forecast,int method,long seed) {
        var rng=new Random(seed^SALT);
        int[] uses=new int[10], opponent=new int[10], tailWeight=new int[10],options=new int[size];
        for(int i=0;i<size;i++) uses[eligible[i]%10]++;
        if(method==1 && other!=null) for(int n:other) opponent[n%10]++;
        int odd=0;
        for(int i=0;i<count;i++) odd+=prior[i]%2;
        for(int d=0;d<10;d++) if(uses[d]>0) {
            int weight=weights[forecast][d];
            if(method==1 && other!=null) weight+=40/(opponent[d]+2);
            if(method==7 && count<4) weight+=5*Math.max(0,d%2==0?2*odd-count:count-2*odd);
            tailWeight[d]=weight;
        }
        int digit=draw(tailWeight,10,rng);
        for(int i=0;i<size;i++) {
            int n=eligible[i];
            if(n%10!=digit) continue;
            int collision=0;
            if(method==3 || (method==6 && count>=2)) for(int j=0;j<count;j++) collision+=overlap(n/10,prior[j]/10);
            if(method==5 || method==9) for(int j=0;j<count;j++) if(prior[j]/1000==n/1000) collision++;
            options[i]=switch(method) {
                case 2 -> middleSupport(n)+tails[n%100];
                case 3 -> 32/(1+Math.min(collision,9));
                case 4 -> 12+32/(1+tails[n%100]);
                case 5 -> (12+3*tails[n%100])/(1+Math.min(collision,6));
                case 6 -> count<2?1:24/(1+Math.min(collision,10));
                case 8 -> middleSupport(n);
                case 9 -> 22/(1+Math.min(collision,5));
                default -> 1;
            };
        }
        return eligible[draw(options,size,rng)];
    }
}
