    private static int repeatShape(int n) {
        int[] counts=new int[10];
        for(int j=0;j<6;j++,n/=10) counts[n%10]++;
        int pairs=0;
        for(int c:counts) {
            if(c>=3) return 3;
            if(c==2) pairs++;
        }
        return pairs;
    }

    private static int stepSum(int n,int positions) {
        int sum=0;
        for(int k=0;k<positions;k++,n/=10) sum+=n%10;
        return sum;
    }

    private static Pool setRaw(int mode,History h,int[] past,int[] issued,int count,long seed,Bridge b)
            throws ReflectiveOperationException {
        if(mode==0) return jointRaw(2,h,past,issued,count,seed,b);
        if(mode>=10 && mode<19) {
            int[] different={0,1,3,4,5,6,7,8,9};
            return jointRaw(different[mode-10],h,past,issued,count,seed,b);
        }
        int other=count==0?-1:issued[0];
        var rng=new SplittableRandom(seed^RAW_SALT);
        var digits=new ArrayList<Integer>();
        for(int d=0;d<10;d++) if(other<0 || d!=other%10) digits.add(d);
        Collections.shuffle(digits,new Random(seed^SHORT_SALT));
        int[] quota=new int[4],weights=new int[4];
        if(mode<10) {
            int[] h26=new int[4],h52=new int[4],h78=new int[4],h156=new int[4];
            for(int age=0;age<156;age++) {
                int group=repeatShape(past[past.length-1-age]);
                h156[group]++;
                if(age<26) h26[group]++;
                if(age<52) h52[group]++;
                if(age<78) h78[group]++;
            }
            for(int k=0;k<4;k++) weights[k]=switch(mode) {
                case 1->1;
                case 2->30+h156[k];
                case 3->k==0?3:1;
                case 4->3+h26[k];
                case 5->4+2*h52[k]+h156[k];
                case 6->1+120/(h156[k]+8);
                case 7->15+h156[k];
                case 8->12+h156[k];
                default->12+h78[k]+h156[k]/4;
            };
            int sum=Arrays.stream(weights).sum(),at=0,previous=0;
            for(int k=0;k<4;k++) {
                at+=weights[k];
                int boundary=250*at/sum;
                quota[k]=boundary-previous;
                previous=boundary;
            }
        }
        var known=new HashSet<Integer>();
        int[] result=new int[250];
        int accepted=0,attempts=0;
        while(accepted<250 && attempts<20000) {
            int slot=attempts++,n=rng.nextInt(1_000_000);
            if(mode==8) n=n/10*10+digits.get(slot%digits.size());
            if(mode==19) {
                int last=digits.get(accepted%digits.size()),prefix=n/100;
                int position=(slot/digits.size())%10;
                int tens=Math.floorMod(position-stepSum(prefix,4)-last,10);
                n=prefix*100+tens*10+last;
            }
            if((other>=0 && (n%10==other%10 || distance(n,other)<3)) || h.winners.contains(n) || known.contains(n)) continue;
            if(mode<10) {
                int shape=repeatShape(n);
                if(quota[shape]==0) continue;
                quota[shape]--;
            }
            known.add(n);
            result[accepted++]=n;
        }
        return new Pool(Arrays.copyOf(result,accepted),attempts,other);
    }

    private static int parityCount(int n) {
        int count=0;
        while(n>0) {count+=n%2;n/=10;}
        return count;
    }

    private static int[] setShort(int[] values,int mode,History h,int[] other,long seed,JointPolicy past) {
        if(mode==0) return jointShort(values,9,h,other,seed,past);
        if(mode==10) return compress(values,0,h,other,seed);
        if(mode==11) return compress(values,1,h,other,seed);
        if(mode==13) return compress(values,4,h,other,seed);
        if(mode==15) return jointShort(values,6,h,other,seed,past);
        var order=shuffled(values,seed);
        if(mode==12) {
            var byFront=new LinkedHashMap<Integer,ArrayDeque<Integer>>();
            for(int number:order) byFront.computeIfAbsent(number/100000,d->new ArrayDeque<>()).add(number);
            var weights=new double[byFront.size()];
            Arrays.fill(weights,1);
            return fillSeats(new ArrayList<>(byFront.values()),0,weights).stream().mapToInt(Integer::intValue).toArray();
        }
        var byDigit=new LinkedHashMap<Integer,List<Integer>>();
        for(int number:order) byDigit.computeIfAbsent(number%10,d->new ArrayList<>()).add(number);
        int[] opposing=new int[10];
        if(other!=null && mode==14) for(int n:other) opposing[n%10]++;
        List<ArrayDeque<Integer>> groups=new ArrayList<>();
        double[] weights=new double[byDigit.size()];
        int index=0;
        for(var e:byDigit.entrySet()) {
            var preferred=new LinkedHashSet<Integer>();
            var seen=new HashSet<Integer>();
            var within=e.getValue();
            for(int n:within) {
                int shape=repeatShape(n), front=n/1000, suffix=n%100;
                int key=switch(mode) {
                    case 1->4*shape+parityCount(front);
                    case 2->10*valueGroup(n)+stepSum(front,3)/3;
                    case 3->100*valueGroup(n)+n/100%100;
                    case 4->100*valueGroup(n)+suffix;
                    case 5->100*shape+n/10000;
                    case 6->30*shape+stepSum(n,3);
                    case 7->200*shape+past.suffixChange(n)+60;
                    case 8->10*valueGroup(n)+front/100;
                    case 9->10*valueGroup(n)+parityCount(n);
                    case 14->front/50;
                    case 16->10*(front/100)+n/10%10;
                    case 17->Math.abs(front-n%1000)/80;
                    case 18->n/10000;
                    default->2*(n/10000%2)+n/100%2;
                };
                if(seen.add(key)) preferred.add(n);
            }
            preferred.addAll(within);
            groups.add(new ArrayDeque<>(preferred));
            weights[index++]=mode==14?20.0/(2+opposing[e.getKey()]):1.0;
        }
        return fillSeats(groups,mode==14?1:0,weights).stream().mapToInt(Integer::intValue).toArray();
    }
