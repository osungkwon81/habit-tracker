    private static Pool balancedSuffixRaw(History h,int[] issued,int count,long seed) {
        int other=count==0?-1:issued[0];
        var suffixes=new ArrayList<Integer>();
        for(int suffix=0;suffix<100;suffix++) suffixes.add(suffix);
        Collections.shuffle(suffixes,new Random(seed^SHORT_SALT));
        var random=new SplittableRandom(seed^RAW_SALT);
        var used=new HashSet<Integer>();
        int[] raw=new int[250];
        int filled=0,attempts=0;
        while(filled<raw.length && attempts<20_000) {
            attempts++;
            int n=100*random.nextInt(10_000)+suffixes.get(filled%100);
            if(h.winners.contains(n) || used.contains(n) || other>=0 && distance(n,other)<3) continue;
            used.add(n);
            raw[filled++]=n;
        }
        if(filled!=raw.length) throw new IllegalStateException("끝 두 자리 균형 원본 250개 미완료");
        return new Pool(raw,attempts,other);
    }

    private static int[] uniqueSuffixShort(int[] raw,long seed) {
        var primary=new LinkedHashMap<Integer,ArrayDeque<Integer>>();
        var repeats=new LinkedHashMap<Integer,ArrayDeque<Integer>>();
        var seen=new HashSet<Integer>();
        for(int n:shuffled(raw,seed)) {
            int digit=n%10;
            primary.computeIfAbsent(digit,k->new ArrayDeque<>());
            repeats.computeIfAbsent(digit,k->new ArrayDeque<>());
            (seen.add(n%100)?primary:repeats).get(digit).addLast(n);
        }
        int[] result=new int[50];
        int filled=0;
        for(var groups:List.of(primary,repeats)) {
            boolean remaining=true;
            while(filled<50 && remaining) {
                remaining=false;
                for(var group:groups.values()) {
                    if(group.isEmpty()) continue;
                    result[filled++]=group.removeFirst();
                    remaining=true;
                    if(filled==50) break;
                }
            }
        }
        if(filled!=50) throw new IllegalStateException("끝 두 자리 압축 50개 미완료");
        return result;
    }

    private static void drawContext(DataOutputStream out,int round,int context,int[] past) throws Exception {
        var bridge=new Bridge();
        var history=new History(past,bridge);
        var profiles=new JointPolicy(past);
        var window=new WindowPolicy(past,new SegmentTail(past));
        long base=(0x145B2L+round*1_000_003L+SEED_OFFSET[context])*32;
        out.writeShort(round);
        out.writeByte(context);
        for (int arm=0;arm<4;arm++) {
            int[] issued=new int[4];
            int[][] raw=new int[2][],shortlist=new int[2][];
            for(int slot=0;slot<4;slot++) {
                int type=slot%2;
                long rawSeed=base+slot+1;
                if(slot<2) {
                    var pool=(arm&1)==0?raw128(1,1,history,past,issued,slot,rawSeed,bridge):
                                       balancedSuffixRaw(history,issued,slot,rawSeed);
                    raw[type]=pool.values();
                    if(raw[type].length!=250) throw new IllegalStateException("원본 부족 "+round+"/"+context+"/"+arm+"/"+type);
                    int[] other=shortlist[1-type];
                    shortlist[type]=(arm&2)==0?short128(raw[type],1,9,history,other,rawSeed,profiles):
                                               uniqueSuffixShort(raw[type],rawSeed);
                }
                int[] eligible=new int[50];
                int size=(int)bridge.eligible.invoke(null,shortlist[type],issued,slot,eligible);
                if(size==0) throw new IllegalStateException("발급 불가 "+round+"/"+context+"/"+arm+"/"+slot);
                issued[slot]=window.pick(eligible,size,shortlist[1-type],issued,slot,11,16,rawSeed+16);
            }
            for(int type=0;type<2;type++) {
                writeNumbers(out,raw[type]);
                writeNumbers(out,shortlist[type]);
            }
            writeNumbers(out,issued);
        }
    }

    public static void main(String[] args) throws Exception {
        var lines=Files.readAllLines(Path.of(args[0]));
        if(lines.size()!=346 || !lines.getFirst().equals("round\tgroup\tnumber"))
            throw new IOException("1~345회 입력 필요");
        int[] all=new int[345];
        for(int i=1;i<=345;i++) {
            String[] row=lines.get(i).split("\t");
            if(Integer.parseInt(row[0])!=i) throw new IOException("회차 순서 오류");
            all[i-1]=Integer.parseInt(row[2]);
        }
        try(var out=new DataOutputStream(new BufferedOutputStream(new GZIPOutputStream(
                Files.newOutputStream(Path.of(args[1]),StandardOpenOption.CREATE_NEW),262144),262144))) {
            for(int round=157;round<=345;round++) {
                int[] previous=Arrays.copyOf(all,round-1);
                for(int context=0;context<3;context++) drawContext(out,round,context,previous);
            }
        }
    }
}
