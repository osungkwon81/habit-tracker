import java.util.*;

final class SegmentTail {
    static final long SALT=0x6229D44E034A208FL;
    private final int[][] rate=new int[20][10], front=new int[5][10];
    private final int[] pair=new int[100];

    SegmentTail(int[] previous) {
        int[] length={13,26,39,52,78,120,156};
        int[][] frequencies=new int[length.length][10];
        int[] pairStep=new int[10],next=new int[10],parity=new int[10],wait=new int[10];
        Arrays.fill(wait,156);
        int end=previous[previous.length-1]%10;
        int movement=Math.floorMod(previous[previous.length-1]%100-previous[previous.length-2]%100,100)/10;
        int[] place={100000,10000,1000,100,10};
        for(int i=Math.max(0,previous.length-156);i<previous.length;i++) {
            int n=previous[i],age=previous.length-1-i,d=n%10;
            wait[d]=age;
            for(int j=0;j<length.length;j++) if(age<length[j]) frequencies[j][d]++;
            if(i>=1 && previous[i-1]%10==end) next[d]++;
            if(i>=1 && previous[i-1]%2==end%2) parity[d]++;
            if(i>=2 && movement==Math.floorMod(previous[i-1]%100-previous[i-2]%100,100)/10) pairStep[d]++;
            if(age<78) {
                pair[n%100]++;
                for(int p=0;p<5;p++) front[p][n/place[p]%10]++;
            }
        }
        for(int d=0;d<10;d++) {
            int r13=frequencies[0][d],r26=frequencies[1][d],r39=frequencies[2][d],r52=frequencies[3][d],
                r78=frequencies[4][d],r120=frequencies[5][d],r156=frequencies[6][d];
            int natural=0,spread=0;
            for(int i=d;i<100;i+=10) {natural+=pair[i];if(pair[i]>0) spread++;}
            rate[0][d]=24;
            rate[1][d]=24+Math.max(-8,4*r13-r52);
            rate[2][d]=24+Math.max(-8,3*r26-r78)/2;
            rate[3][d]=18+Math.min(2*r39,r78);
            rate[4][d]=22+Math.max(-8,r39-(r156-r120))/2;
            rate[5][d]=14+40/(2+r26);
            rate[6][d]=18+r156/3+30/(2+r78);
            rate[7][d]=22+3*pairStep[d];
            rate[8][d]=20+4*next[d];
            rate[9][d]=20+parity[d]/2;
            rate[10][d]=22+spread+natural/3;
            rate[11][d]=22+Math.min(wait[d],36)/2;
            rate[12][d]=18+Math.min(6*r13,r78);
            rate[13][d]=18+32/(1+Math.abs(8-r26*3));
            rate[14][d]=18+Math.min(2*r39,r156-r78);
            rate[15][d]=18+24/(1+Math.abs(8-r78));
            rate[16][d]=24+Math.max(-8,r78-3*r26)/2;
            rate[17][d]=18+r78;
            rate[18][d]=18+r156/2+Math.min(wait[d],30)/5;
            rate[19][d]=20+r156/3;
        }
    }

    private static int take(int[] weights,int n,Random random) {
        int total=0;
        for(int i=0;i<n;i++) total+=weights[i];
        int x=random.nextInt(total);
        for(int i=0;i<n;i++) if((x-=weights[i])<0) return i;
        throw new IllegalStateException("끝자리 가중치 선택 실패");
    }

    private static int overlap(int a,int b) {
        int same=0;
        for(int i=0;i<5;i++,a/=10,b/=10) if(a%10==b%10) same++;
        return same;
    }

    int pick(int[] eligible,int size,int[] other,int[] issued,int count,int forecast,int method,long seed) {
        var rng=new Random(seed^SALT);
        int[] presence=new int[10],opp=new int[10],w=new int[10],local=new int[size];
        for(int i=0;i<size;i++) presence[eligible[i]%10]++;
        if(method==1 && other!=null) for(int n:other) opp[n%10]++;
        int odd=0,low=0;
        if(forecast==17 || forecast==19 || method==7)
            for(int j=0;j<count;j++) {odd+=issued[j]%2;if(issued[j]%10<5) low++;}
        for(int d=0;d<10;d++) if(presence[d]>0) {
            int weight=rate[forecast][d];
            if(method==1 && other!=null) weight+=42/(opp[d]+2);
            if(count<4 && (forecast==19 || method==7)) weight+=6*Math.max(0,d%2==0?2*odd-count:count-2*odd);
            if(count<4 && forecast==17) weight+=6*Math.max(0,d<5?count-2*low:2*low-count);
            w[d]=weight;
        }
        int digit=take(w,10,rng);
        boolean[] trailing=new boolean[1000];
        if(method==8 && other!=null) for(int n:other) trailing[n%1000]=true;
        for(int i=0;i<size;i++) {
            int n=eligible[i];
            if(n%10!=digit) continue;
            int proximity=0;
            if(method==3 || method==6 && count>=2) for(int j=0;j<count;j++) proximity+=overlap(n/10,issued[j]/10);
            if(method==4 || method==5) for(int j=0;j<count;j++) if(n/1000==issued[j]/1000) proximity++;
            if(method==9) {
                int a=n/10;
                for(int p=4;p>=0;p--,a/=10) proximity+=Math.abs(front[p][a%10]-8);
            }
            local[i]=switch(method) {
                case 2 -> 16+28/(1+Math.abs(1-pair[n%100]));
                case 3 -> 32/(1+Math.min(proximity,10));
                case 4 -> 24/(1+Math.min(proximity,5));
                case 5 -> 24/(1+Math.min(proximity,5))+24/(1+pair[n%100]);
                case 6 -> count<2?1:24/(1+Math.min(proximity,10));
                case 8 -> trailing[n%1000]?12:24;
                case 9 -> 12+96/(12+proximity+Math.abs(1-pair[n%100]));
                default -> 1;
            };
        }
        return eligible[take(local,size,rng)];
    }
}
