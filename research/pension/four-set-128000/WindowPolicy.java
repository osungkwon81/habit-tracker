import java.util.*;

final class WindowPolicy {
    private final int[][] w=new int[20][10],front=new int[5][10];
    private final int[] pair=new int[100],triples=new int[1000],latest;
    private final SegmentTail previous;

    WindowPolicy(int[] draws,SegmentTail previous) {
        this.previous=previous;
        latest=Arrays.copyOfRange(draws,draws.length-8,draws.length);
        int[] windows={13,26,39,52,78,156};
        int[][] frequency=new int[windows.length][10];
        int[] wait=new int[10],follow=new int[10],parity=new int[10],change=new int[10];
        int end=draws[draws.length-1]%10;
        int movement=Math.floorMod(draws[draws.length-1]%100-draws[draws.length-2]%100,100)/10;
        Arrays.fill(wait,156);
        for(int i=draws.length-156;i<draws.length;i++) {
            int n=draws[i],d=n%10,age=draws.length-1-i;
            wait[d]=age;
            for(int j=0;j<windows.length;j++) if(age<windows[j]) frequency[j][d]++;
            if(i>0 && draws[i-1]%10==end) follow[d]++;
            if(i>0 && draws[i-1]%2==end%2) parity[d]++;
            if(i>1 && movement==Math.floorMod(draws[i-1]%100-draws[i-2]%100,100)/10) change[d]++;
            triples[n%1000]++;
            if(age<78) {
                pair[n%100]++;
                for(int p=0,a=n/10;p<5;p++,a/=10) front[p][a%10]++;
            }
        }
        for(int d=0;d<10;d++) {
            int a=frequency[0][d],b=frequency[1][d],c=frequency[2][d],e=frequency[3][d],
                f=frequency[4][d],g=frequency[5][d];
            int spread=0;
            for(int i=d;i<100;i+=10) if(pair[i]>0) spread++;
            w[0][d]=28;
            w[1][d]=28+Math.max(-10,4*a-e);
            w[2][d]=28+Math.max(-10,3*b-f)/2;
            w[3][d]=16+Math.min(2*c,g/2);
            w[4][d]=24+(2*e+g)/6;
            w[5][d]=14+48/(2+b);
            w[6][d]=18+g/3+36/(2+f);
            w[7][d]=22+4*change[d];
            w[8][d]=20+4*follow[d];
            w[9][d]=20+parity[d]/2;
            w[10][d]=22+spread;
            w[11][d]=22+Math.min(wait[d],36)/2;
            w[12][d]=24+24/(2+Math.abs(3*b-f));
            w[13][d]=22+(frequency[4][(d+9)%10]+frequency[4][(d+1)%10])/2;
            w[14][d]=20+Math.min(Math.min(4*a,2*b),e);
            w[15][d]=18+g/2+Math.min(wait[d],30)/3;
            w[16][d]=24;
            w[17][d]=20+f;
            w[18][d]=24+g/3;
            w[19][d]=24;
        }
    }

    private static int sample(int[] weights,int length,Random random) {
        int total=0;
        for(int i=0;i<length;i++) total+=weights[i];
        int ticket=random.nextInt(total);
        for(int i=0;i<length;i++) if((ticket-=weights[i])<0) return i;
        throw new IllegalStateException("발급 가중치 선택 실패");
    }

    private static int sum(int n) {
        int sum=0;
        for(;n>0;n/=10) sum+=n%10;
        return sum;
    }

    private static int shared(int a,int b) {
        int overlap=0;
        for(int j=0;j<5;j++,a/=10,b/=10) if(a%10==b%10) overlap++;
        return overlap;
    }

    private static int digits(int n) {
        int mask=0;
        for(int j=0;j<6;j++,n/=10) mask|=1<<(n%10);
        return mask;
    }

    int pick(int[] eligible,int size,int[] other,int[] issued,int count,int forecast,int method,long seed) {
        if(forecast==11 && method==2)
            return previous.pick(eligible,size,other,issued,count,11,2,seed);
        var rng=new Random(seed^SegmentTail.SALT);
        int[] byEnd=new int[10],opposite=new int[10],weights=new int[10],local=new int[size];
        for(int i=0;i<size;i++) byEnd[eligible[i]%10]++;
        if((method==1 || forecast==19) && other!=null) for(int n:other) opposite[n%10]++;
        int odd=0,low=0;
        if(forecast==17 || forecast==18 || method==7)
            for(int j=0;j<count;j++) {odd+=issued[j]%2;if(issued[j]%10<5) low++;}
        for(int d=0;d<10;d++) if(byEnd[d]>0) {
            int value=w[forecast][d];
            if(method==1) value+=42/(opposite[d]+2);
            if(forecast==16) {
                int start=(int)Math.floorMod((seed>>>5)+3L*count,10);
                value+=3*(9-Math.floorMod(d-start,10));
            }
            if(forecast==17) value+=7*Math.max(0,d<5?count-2*low:2*low-count);
            if(forecast==18 || method==7) value+=7*Math.max(0,d%2==0?2*odd-count:count-2*odd);
            if(forecast==19) value+=3*Math.min(opposite[d],6);
            weights[d]=value;
        }
        int ending=sample(weights,10,rng);
        boolean[] rival=method==8?new boolean[1000]:null;
        if(rival!=null && other!=null) for(int n:other) rival[n%1000]=true;
        for(int i=0;i<size;i++) {
            int n=eligible[i];
            if(n%10!=ending) continue;
            int value=0;
            switch(method) {
                case 3,6,19 -> {for(int j=0;j<count;j++) value+=shared(n/10,issued[j]/10);}
                case 4,5,10,11 -> {for(int j=0;j<count;j++) if(n/1000/(method==11?50:1)==issued[j]/1000/(method==11?50:1)) value++;}
                case 9,18 -> {for(int j=0,a=n/10;j<5;j++,a/=10) value+=Math.abs(front[j][a%10]-(method==9?8:6));}
                case 13 -> {for(int j=0;j<count;j++) value+=Math.max(0,9-Math.abs(sum(n)-sum(issued[j])));}
                case 14 -> {int mask=digits(n); for(int j=0;j<count;j++) value+=Integer.bitCount(mask&digits(issued[j]));}
                case 15 -> {for(int prior:latest) value+=shared(n%1000,prior%1000);}
                case 17 -> value=(count%2==0?n/100000:9-n/100000);
                default -> {}
            }
            local[i]=switch(method) {
                case 2 -> 16+28/(1+Math.abs(1-pair[n%100]));
                case 3 -> 32/(1+Math.min(value,10));
                case 4 -> 24/(1+Math.min(value,5));
                case 5 -> 24/(1+Math.min(value,5))+24/(1+pair[n%100]);
                case 6 -> count<2?1:24/(1+Math.min(value,10));
                case 8 -> rival[n%1000]?12:24;
                case 9,18 -> 12+96/(12+value);
                case 10 -> 12+48/(1+value)+Math.abs(n/1000-n%1000)/80;
                case 11 -> 16+48/(1+value);
                case 12 -> 16+30/(1+triples[n%1000]);
                case 13,14,15 -> 12+144/(6+value);
                case 16 -> 12+10*pair[n%100];
                case 17 -> 12+3*value;
                case 19 -> 12+36/(1+Math.abs(2*count-value));
                default -> 1;
            };
        }
        return eligible[sample(local,size,rng)];
    }
}
