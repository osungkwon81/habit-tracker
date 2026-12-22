import java.util.*;

final class SetPolicy {
    final int[] past;
    final int[][] tailWeight=new int[5][10];
    final int[] recent78=new int[10], recent26=new int[10], older52=new int[10], end78=new int[100],tens78=new int[10];
    static final long SALT=0x6229D44E034A208FL;

    SetPolicy(int[] history) {
        past=history;
        int[][] windows={{13,39},{20,60},{26,52},{39,78}};
        for(int d=0;d<10;d++) {
            int[] delta=new int[4];
            for(int j=0;j<windows.length;j++) {
                int front=windows[j][0],back=windows[j][1];
                for(int age=0;age<front+back;age++) if(history[history.length-1-age]%10==d)
                    delta[j]+=age<front?back/front:-1;
                tailWeight[j][d]=16+Math.max(-6,delta[j]/2);
            }
            tailWeight[4][d]=16+Math.max(-6,(delta[0]+delta[1]+delta[3])/6);
        }
        for(int i=0;i<78;i++) {
            int n=history[history.length-1-i],d=n%10;
            recent78[d]++;
            end78[n%100]++;
            tens78[n/10%10]++;
            if(i<26) recent26[d]++;else older52[d]++;
        }
    }

    private static int sample(int[] weights,int bound,Random rng) {
        int total=0;
        for(int i=0;i<bound;i++) total+=weights[i];
        int target=rng.nextInt(total);
        for(int i=0;i<bound;i++) if((target-=weights[i])<0) return i;
        throw new IllegalStateException("추첨 가중치 오류");
    }

    int[] order(int profile,long base) {
        var deck=new ArrayList<Integer>();
        for(int i=0;i<10;i++) deck.add(i);
        Collections.shuffle(deck,new Random(base^SALT));
        if(profile==2) deck.sort(Comparator.comparingInt(d->Math.abs(recent78[d]-8)));
        if(profile==4) deck.sort(Comparator.comparingInt(d->older52[d]-2*recent26[d]));
        if(profile==1 || profile==3) {
            boolean first=profile==1?deck.getFirst()%2==0:deck.getFirst()<5;
            var early=new ArrayDeque<Integer>();
            var late=new ArrayDeque<Integer>();
            for(int d:deck) ((profile==1?d%2==0:d<5)==first?early:late).add(d);
            deck.clear();
            while(!early.isEmpty()) {deck.add(early.removeFirst());deck.add(late.removeFirst());}
        }
        return deck.stream().mapToInt(Integer::intValue).toArray();
    }

    int choose(int[] eligible,int size,int[] other,int[] issued,int count,int mode,long seed,int[] deck) {
        int profile=mode%20/4,style=mode%4,sector=mode/20;
        var rng=new Random(seed^SALT);
        int[] weight=new int[10], available=new int[10],opposite=new int[10],different=new int[10];
        boolean[] ends=new boolean[100];
        for(int i=0;i<size;i++) {
            int n=eligible[i];
            available[n%10]++;
            if(!ends[n%100]) {ends[n%100]=true;different[n%10]++;}
        }
        if(sector==1 && style==2 && other!=null) for(int o:other) opposite[o%10]++;
        int chosen=-1;
        if(sector==0) {
            for(int d=0;d<10;d++) if(available[d]>0) weight[d]=tailWeight[profile][d];
            chosen=sample(weight,10,rng);
        } else if(style==0) {
            for(int d:deck) if(available[d]>0) {chosen=d;break;}
        } else {
            for(int i=0;i<10;i++) {
                int d=deck[i];
                if(available[d]==0) continue;
                weight[d]=10+(10-i)*3;
                if(style==1) weight[d]+=recent78[d];
                if(style==2) weight[d]+=36/(opposite[d]+2);
                if(style==3) weight[d]+=2*different[d];
            }
            chosen=sample(weight,10,rng);
        }
        int[] rows=new int[size];
        for(int i=0;i<size;i++) {
            int n=eligible[i];
            if(n%10!=chosen) continue;
            int repeats=0;
            if((sector==0 && style==2) || (sector==1 && style==1)) {
                for(int j=0;j<count;j++) if(issued[j]/1000==n/1000) repeats++;
            }
            rows[i]=sector==1?12/(1+Math.min(repeats,3)):switch(style) {
                case 0->12+3*end78[n%100];
                case 1->12+28/(1+tens78[n/10%10]);
                case 2->24/(1+Math.min(repeats,5));
                default->16+18/(1+Math.abs(1-end78[n%100]));
            };
        }
        return eligible[sample(rows,size,rng)];
    }
}
