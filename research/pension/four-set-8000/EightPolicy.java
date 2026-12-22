import java.util.*;

final class EightPolicy {
    private static final long SALT=0x6229D44E034A208FL;
    private final int[] early=new int[10], mid=new int[10], previous39=new int[10], previous52=new int[10], recent78=new int[10], suffix=new int[100];

    EightPolicy(int[] prior) {
        for(int age=0;age<78;age++) {
            int n=prior[prior.length-1-age],d=n%10;
            recent78[d]++;suffix[n%100]++;
            if(age<13) early[d]++;
            else if(age<52) previous39[d]++;
            if(age<26) mid[d]++;
            else previous52[d]++;
        }
    }

    int[] targetOrder(int style,long seed) {
        var deck=new ArrayList<Integer>();
        for(int digit=0;digit<10;digit++) deck.add(digit);
        Collections.shuffle(deck,new Random(seed^SALT));
        if(style==1) deck.sort(Comparator.comparingInt(d->previous39[d]-3*early[d]));
        if(style==2) deck.sort(Comparator.comparingInt(d->previous52[d]-2*mid[d]));
        if(style==4) deck.sort(Comparator.comparingInt(d->recent78[d]+mid[d]));
        if(style==3 || style==5) {
            boolean first=style==3?deck.getFirst()%2==0:deck.getFirst()<5;
            var a=new ArrayDeque<Integer>();
            var b=new ArrayDeque<Integer>();
            for(int d:deck) ((style==3?d%2==0:d<5)==first?a:b).add(d);
            deck.clear();
            while(!a.isEmpty()) {deck.add(a.removeFirst());deck.add(b.removeFirst());}
        }
        return deck.stream().mapToInt(Integer::intValue).toArray();
    }

    private static int choose(int[] weights,int length,Random rng) {
        int total=0;
        for(int i=0;i<length;i++) total+=weights[i];
        int rest=rng.nextInt(total);
        for(int i=0;i<length;i++) if((rest-=weights[i])<0) return i;
        throw new IllegalStateException("끝자리 추첨 실패");
    }

    int pick(int[] eligible,int length,int[] other,int[] issued,int count,int family,int profile,int method,int[] deck,long seed) {
        int[] available=new int[10], opponent=new int[10],digitWeights=new int[10];
        for(int i=0;i<length;i++) available[eligible[i]%10]++;
        if(method==3 && other!=null) for(int n:other) opponent[n%10]++;
        var rng=new Random(seed^SALT);
        int odd=0;
        for(int i=0;i<count;i++) odd+=issued[i]%2;
        for(int i=0;i<10;i++) {
            int digit=deck[i];
            if(available[digit]==0) continue;
            int w=switch(profile) {
                case 1 -> 24+Math.max(-8,3*early[digit]-previous39[digit]);
                case 2 -> 24+Math.max(-8,2*mid[digit]-previous52[digit]);
                case 4 -> 16+48/(recent78[digit]+3);
                default -> 24;
            };
            if(family!=0) w+=(10-i)*(family==1?5:3);
            else if(profile==0 || profile==3 || profile==5) w+=2*(10-i);
            if(method==3) w+=36/(2+opponent[digit]);
            if(method==4 && count<4) w+=5*Math.max(0,digit%2==0?2*odd-count:count-2*odd);
            digitWeights[digit]=w;
        }
        int chosen=choose(digitWeights,10,rng);
        int[] relative=new int[length];
        for(int i=0;i<length;i++) {
            int n=eligible[i];
            if(n%10!=chosen) continue;
            int overlap=0;
            if(method==1) for(int j=0;j<count;j++) if(issued[j]/1000==n/1000) overlap++;
            relative[i]=switch(method) {
                case 1 -> 24/(1+Math.min(overlap,4));
                case 2 -> 20+2*suffix[n%100];
                default -> 1;
            };
        }
        return eligible[choose(relative,length,rng)];
    }
}
