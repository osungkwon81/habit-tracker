    private static Pool rawVariant(int family,int rule,History h,int[] past,int[] issued,int size,long seed,Bridge b)
            throws ReflectiveOperationException {
        if(family==0 && rule<9) {
            int[] sources={0,1,2,4,5,6,7,8,9};
            return setRaw(sources[rule],h,past,issued,size,seed,b);
        }
        if(family==1 && rule==0) return setRaw(14,h,past,issued,size,seed,b);
        int other=size==0?-1:issued[0];
        var rng=new SplittableRandom(seed^RAW_SALT);
        var ranks=new ArrayList<Integer>();
        for(int i=0;i<100;i++) if(other<0 || i%10!=other%10) ranks.add(i);
        Collections.shuffle(ranks,new Random(seed^SHORT_SALT));
        var head=new ArrayList<Integer>();
        for(int i=0;i<100;i++) head.add(i);
        Collections.shuffle(head,new Random(seed^0x66AA3211L));
        var endings=ranks.stream().map(n->n%10).distinct().toList();
        int[] result=new int[250],quotas={0,0,0,0};
        if(family==0) {
            int[] groups={12,12,12,12};
            for(int t=0;t<156;t++) groups[repeatShape(past[past.length-1-t])]+=t<39?3:1;
            int weight=Arrays.stream(groups).sum(),accum=0,previous=0;
            for(int j=0;j<4;j++) {
                accum+=groups[j];
                int boundary=250*accum/weight;
                quotas[j]=boundary-previous;
                previous=boundary;
            }
        }
        int count=0,attempt=0,offset=rng.nextInt(100000);
        var marked=new HashSet<Integer>();
        while(count<250 && attempt<20000) {
            int at=attempt++,r=ranks.get(count%ranks.size()),tail=endings.get(count%endings.size()),n;
            if(family==0) n=rng.nextInt(1_000_000);
            else if(family==1) {
                int prefix=head.get((count/endings.size()+rule*tail)%100);
                int middle=rng.nextInt(1000);
                switch(rule) {
                    case 2 -> { prefix=prefix/10*10+prefix%10; tail=r%10; middle=middle/10*10+r/10; }
                    case 3 -> middle=(middle+37*(prefix/10+prefix%10))%1000;
                    case 4 -> middle=(middle+137*(count/endings.size()%10))%1000;
                    case 5 -> middle=(offset+127*at)%1000;
                    case 6 -> { prefix=head.get((count+prefix)%100); middle=middle/100*100+r; }
                    case 7 -> { if(at%2==1) prefix=prefix%10*10+prefix/10; }
                    case 8 -> middle=(middle/10*10+2*rng.nextInt(5)+(count/endings.size()%2))%1000;
                    case 9 -> middle=(203+151*at+offset)%1000;
                    default -> {}
                }
                n=prefix*10000+middle*10+tail;
            } else {
                int front=rng.nextInt(10000),end=r;
                switch(rule) {
                    case 1 -> front=(offset+9999-front)%10000;
                    case 2 -> front=(offset+3767*at)%10000;
                    case 3 -> front=head.get(at%100)*100+head.get((at/7+13)%100);
                    case 4 -> { end=r%10+10*(at%4*2+r/10%2); }
                    case 5 -> front=(10*front/10+at%10)%10000;
                    case 6 -> front=(offset%1000+37*at)%1000*10+front%10;
                    case 7 -> { end=(r/10+at/100)%10*10+r%10; }
                    case 8 -> front=(front+offset%10000)%10000;
                    case 9 -> { front=(offset+6553*at)%10000; end=((r/10+at)%10)*10+r%10; }
                    default -> {}
                }
                n=front*100+end;
                if(rule==8) {
                    boolean close=false;
                    for(int t=1;t<=17;t++) if(distance(n,past[past.length-t])<3) {close=true;break;}
                    if(close) continue;
                }
            }
            if((other>=0 && (n%10==other%10 || distance(n,other)<3)) || h.winners.contains(n) || marked.contains(n)) continue;
            if(family==0) {
                int shape=repeatShape(n);
                if(quotas[shape]==0) continue;
                quotas[shape]--;
            }
            marked.add(n);
            result[count++]=n;
        }
        return new Pool(Arrays.copyOf(result,count),attempt,other);
    }

    private static int[] shortVariant(int[] values,int family,int rule,History h,int[] other,long seed,JointPolicy profiles) {
        if(family==0 && rule==0) return jointShort(values,9,h,other,seed,profiles);
        if(family==1 && rule==0) return compress(values,4,h,other,seed);
        if(family==2 && rule==0) return compress(values,1,h,other,seed);
        var order=shuffled(values,seed);
        var byEnd=new LinkedHashMap<Integer,List<Integer>>();
        var opposing=new boolean[1000];
        if(other!=null && family==1 && rule==5) for(int n:other) opposing[n%1000]=true;
        if(family==1) {
            switch(rule) {
                case 1 -> order.sort(Comparator.comparingInt(n->h.tails[n%100]));
                case 2 -> order.sort(Comparator.comparingInt(n->h.tails[n%100]/2-n/100000%2));
                case 3 -> order.sort(Comparator.comparingInt(n->Math.abs(n/1000-500)));
                case 4 -> order.sort(Comparator.comparingInt(n->Math.min(n/1000,999-n/1000)));
                case 5 -> order.sort(Comparator.comparingInt(n->opposing[n%1000]?1:0));
                default -> {
                    for(int n:order) byEnd.computeIfAbsent(n%10,k->new ArrayList<>()).add(n);
                    var alternate=new ArrayList<Integer>();
                    for(int i=0;i<250;i++) for(var group:byEnd.values()) {
                        if(i<group.size()) alternate.add(group.get((i+(rule-6)*3)%group.size()));
                    }
                    order=alternate;
                }
            }
            Set<Integer> represented=new HashSet<>();
            var preferred=new LinkedHashSet<Integer>();
            for(int n:order) if(represented.add(n%100)) preferred.add(n);
            preferred.addAll(order);
            return preferred.stream().limit(50).mapToInt(Integer::intValue).toArray();
        }
        for(int n:order) byEnd.computeIfAbsent(n%10,k->new ArrayList<>()).add(n);
        var bins=new ArrayList<ArrayDeque<Integer>>();
        for(var group:byEnd.values()) {
            var preferred=new LinkedHashSet<Integer>();
            var represented=new HashSet<Integer>();
            for(int n:group) {
                int front=n/1000,tail=n%1000,shape=repeatShape(n),key;
                if(family==0) {
                    int diversity=switch(rule) {
                        case 1,6 -> n/10000;
                        case 2 -> stepSum(n,6);
                        case 3 -> n/10%10;
                        case 4 -> front/30;
                        case 5 -> n%100;
                        case 7 -> h.tails[n%100]*10+n/100000;
                        case 8 -> Math.abs(n/10000-n%100);
                        default -> 100*(n/100%100)+n%100;
                    };
                    key=10_000*shape+diversity;
                } else {
                    key=switch(rule) {
                        case 1 -> n%3==0?front/50:tail/25;
                        case 2 -> (front/100)*10+tail/100;
                        case 3 -> n/10000;
                        case 4 -> front/30;
                        case 5 -> tail/30;
                        case 6 -> 10*(front/100)+n/10%10;
                        case 7 -> n/100%100;
                        case 8 -> Math.abs(front-tail)/30;
                        default -> Math.min(front,999-front)/10;
                    };
                }
                if(represented.add(key)) preferred.add(n);
            }
            preferred.addAll(group);
            bins.add(new ArrayDeque<>(preferred));
        }
        double[] weights=new double[bins.size()];
        Arrays.fill(weights,1);
        return fillSeats(bins,0,weights).stream().mapToInt(Integer::intValue).toArray();
    }
