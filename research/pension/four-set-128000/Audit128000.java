import java.io.*;
import java.nio.file.*;
import java.util.*;
import java.util.zip.*;

public final class Audit128000 {
    private static final int ARMS=128_003, NOVEL=128_000, NONE=65_535;
    private static final int FIRST=157, LAST=344, STATS=8, PERIODS=5, WIDTH=2*STATS*PERIODS;
    private static final int[] BCD=new int[1_000_000], SEEN=new int[1_000_000];
    private static int stamp;
    static {
        for(int n=1;n<BCD.length;n++) BCD[n]=(BCD[n/10]<<4)+n%10;
    }
    private record Raw(int opponent,int[] candidates,int[] sorted,boolean exact) {}
    private record Short(int raw,int[] numbers,boolean exact) {}

    private static void check(boolean yes,String text) throws IOException {
        if(!yes) throw new IOException(text);
    }

    private static int allDigits(int n,int m) {
        int x=BCD[n]^BCD[m];
        return Integer.bitCount((x | x>>>1 | x>>>2 | x>>>3)&0x111111);
    }

    private static int value(DataInputStream in) throws IOException {
        int n=(in.readUnsignedByte()<<16)+in.readUnsignedShort();
        check(n<1_000_000,"여섯 자리 유효 범위 확인");
        return n;
    }

    private static Raw[] rawPools(DataInputStream in,boolean[] past,int ordinary) throws IOException {
        var pools=new Raw[in.readUnsignedShort()];
        for(int i=0;i<pools.length;i++) {
            int opponent=in.readInt(),attempts=in.readUnsignedShort(),count=in.readUnsignedShort();
            check(opponent>=-1 && opponent<1_000_000 && count<=250 && attempts>=count && attempts<=20_000,"원본 후보 수 오류");
            var raw=new int[count];
            boolean hit=false;
            stamp++;
            for(int k=0;k<count;k++) {
                int n=value(in);
                check(!past[n] && SEEN[n]!=stamp && (opponent<0 || n%10!=opponent%10 && allDigits(n,opponent)>=3),
                      "원본 후보의 과거 당첨·중복·유형 간 제약 오류");
                SEEN[n]=stamp;
                raw[k]=n;hit|=n==ordinary;
            }
            int[] sorted=raw.clone();Arrays.sort(sorted);
            pools[i]=new Raw(opponent,raw,sorted,hit);
        }
        return pools;
    }

    private static Short[] shortlists(DataInputStream in,Raw[] raw,int ordinary) throws IOException {
        var result=new Short[in.readUnsignedShort()];
        for(int s=0;s<result.length;s++) {
            int parent=in.readUnsignedShort(),count=in.readUnsignedShort();
            check(parent<raw.length && raw[parent].candidates().length==250 && count==50,"압축 원본 또는 후보 수 오류");
            int[] order=new int[50];
            boolean hit=false;
            stamp++;
            for(int j=0;j<50;j++) {
                int n=value(in);
                check(SEEN[n]!=stamp && Arrays.binarySearch(raw[parent].sorted(),n)>=0,"압축 중복 또는 원본에 없는 번호");
                SEEN[n]=stamp;
                order[j]=n;hit|=n==ordinary;
            }
            result[s]=new Short(parent,order,hit);
        }
        return result;
    }

    private static boolean seen(int n,int[] issued,int length) {
        for(int i=0;i<length;i++) if(n==issued[i]) return true;
        return false;
    }

    private static boolean suffixBlocked(int n,int[] issued,int length) {
        for(int i=Math.max(0,length-3);i<length;i++) if(n%100==issued[i]%100) return true;
        return false;
    }

    private static int position(int n,int[] a) {
        for(int i=0;i<a.length;i++) if(a[i]==n) return i+1;
        return 0;
    }

    private static void validateIssue(int candidate,int[] shortlist,int[] issued,int count,int[] endUses) throws IOException {
        check(position(candidate,shortlist)>0 && !seen(candidate,issued,count) && !suffixBlocked(candidate,issued,count),
              "발급 번호의 압축 포함·중복 조건 오류");
        if(count>0) {
            int opposite=issued[count-1];
            check(candidate%10!=opposite%10 && allDigits(candidate,opposite)>=3,"발급 유형 간 제약 오류");
            int use=endUses[candidate%10];
            if(use>0) for(int n:shortlist) if(endUses[n%10]<use && n%10!=opposite%10 &&
                    !seen(n,issued,count) && !suffixBlocked(n,issued,count) && allDigits(n,opposite)>=3)
                throw new IOException("끝자리 최소 사용 조건 오류");
        }
    }

    private static void add(int[] data,int arm,int stage,int period,int h7,int h6,int h5,int exact,int bonus,int unique) {
        int start=arm*WIDTH+(stage*PERIODS+period)*STATS;
        data[start]+=h7;
        if(h7>0) data[start+1]++;
        data[start+2]+=h6;
        data[start+3]+=h5;
        data[start+4]+=exact;
        data[start+5]+=bonus;
        data[start+6]+=unique;
        data[start+7]++;
    }

    public static void main(String[] a) throws IOException {
        check(a.length==4,"official TSV, frozen, 통계 바이너리, 사건 기록 경로 필요");
        var lines=Files.readAllLines(Path.of(a[0]));
        int[] normal=new int[345],bonus=new int[345],group=new int[345];
        check(lines.size()==345,"당첨 회차 범위 오류");
        for(int r=1;r<=344;r++) {
            String[] row=lines.get(r).split("\t");
            check(Integer.parseInt(row[0])==r,"당첨 회차 순서 오류");
            group[r]=Integer.parseInt(row[1]);
            normal[r]=Integer.parseInt(row[2]);
            bonus[r]=Integer.parseInt(row[3]);
        }
        boolean[] past=new boolean[1_000_000];
        for(int r=1;r<FIRST;r++) past[normal[r]]=true;
        int[] tallies=new int[(ARMS+1)*WIDTH],endUses=new int[10],issued=new int[5],idsRaw=new int[2],idsShort=new int[2];
        byte[] hits=new byte[(LAST-FIRST+1)*3*ARMS];
        long rows=0,rawCompleted=0,shortCompleted=0,fourCompleted=0,fiveCompleted=0;
        try(var in=new DataInputStream(new BufferedInputStream(new GZIPInputStream(Files.newInputStream(Path.of(a[1]),StandardOpenOption.READ),262144),262144));
            var logs=Files.newBufferedWriter(Path.of(a[3]),StandardOpenOption.CREATE_NEW)) {
            for(int r=FIRST;r<=LAST;r++) {
                boolean hasRaw=false,hasShort=false,hasFinal=false;
                for(int context=0;context<3;context++) {
                    check(in.readUnsignedShort()==r && in.readUnsignedByte()==context,"시드·회차 순서 오류");
                    int ordinary=normal[r],special=bonus[r],period=r>341?4:context==2?3:r<=279?1:2;
                    var raw=rawPools(in,past,ordinary);
                    var narrow=shortlists(in,raw,ordinary);
                    for(int arm=1;arm<=ARMS;arm++) {
                        Arrays.fill(endUses,0);
                        idsRaw[0]=in.readUnsignedShort(); idsShort[0]=in.readUnsignedShort();
                        idsRaw[1]=in.readUnsignedShort(); idsShort[1]=in.readUnsignedShort();
                        int count=in.readUnsignedShort();
                        check(count<=5,"발급 개수 오류");
                        for(int j=0;j<count;j++) issued[j]=value(in);
                        boolean rawFull=true,shortFull=true;
                        for(int type=0;type<2;type++) {
                            int rawId=idsRaw[type],shortId=idsShort[type];
                            if(rawId==NONE) {
                                check(type==1 && count==0 && shortId==NONE,"원본 누락 오류");
                                rawFull=false;shortFull=false;
                                continue;
                            }
                            check(rawId<raw.length && (type==0 || count>0),"원본 참조 오류");
                            Raw original=raw[rawId];
                            check(original.opponent()==(type==0?-1:issued[0]),"원본에서 제외한 반대 유형 번호 오류");
                            if(arm<=NOVEL) hasRaw|=original.exact();
                            rawFull&=original.candidates().length==250;
                            if(shortId==NONE) {
                                check(original.candidates().length<250,"압축 누락 오류");
                                shortFull=false;
                            } else {
                                check(shortId<narrow.length && narrow[shortId].raw()==rawId,"압축 후보 원본 참조 오류");
                                if(arm<=NOVEL) hasShort|=narrow[shortId].exact();
                            }
                        }
                        int h7=0,h6=0,h5=0,exact=0,bonusHits=0,cover=0,four=0,five=0;
                        for(int j=0;j<count;j++) {
                            int type=j%2,n=issued[j];
                            check(idsShort[type]!=NONE,"발급 후보가 고정 50개에서 오지 않았습니다.");
                            var compressed=narrow[idsShort[type]].numbers();
                            validateIssue(n,compressed,issued,j,endUses);
                            endUses[n%10]++;
                            cover|=1<<n%10;
                            if(n%10==ordinary%10) h7++;
                            if(n%100==ordinary%100) h6++;
                            if(n%1000==ordinary%1000) h5++;
                            if(n==ordinary) exact++;
                            if(n==special) bonusHits++;
                            if(n==ordinary || n==special) {
                                var original=raw[idsRaw[type]].candidates();
                                for(int target:new int[]{ordinary,special}) if(n==target) {
                                    logs.write((target==ordinary?"exact":"bonus")+"\t"+arm+"\t"+r+"\t"+context+"\t"+
                                               group[r]+"\t"+n+"\t"+position(n,original)+"\t"+position(n,compressed)+"\t"+(j+1)+"\t"+count+"\n");
                                }
                            }
                            if(j>=3) {
                                int index=j-3;
                                add(tallies,arm,index,period,h7,h6,h5,exact,bonusHits,Integer.bitCount(cover));
                                if(r<=341) add(tallies,arm,index,0,h7,h6,h5,exact,bonusHits,Integer.bitCount(cover));
                                if(j==3) four=h7;else five=h7;
                            }
                        }
                        hits[((r-FIRST)*3+context)*ARMS+arm-1]=(byte)(four+(five<<4));
                        if(arm<=NOVEL) {
                            rows++;
                            if(rawFull) rawCompleted++;
                            if(shortFull) shortCompleted++;
                            if(count>=4) fourCompleted++;
                            if(count==5) fiveCompleted++;
                            hasFinal|=exact>0;
                        }
                    }
                }
                logs.write("stage\t"+r+"\t"+(hasRaw?1:0)+"\t"+(hasShort?1:0)+"\t"+(hasFinal?1:0)+"\n");
                past[normal[r]]=true;
                if((r-FIRST+1)%47==0) System.out.println("감사·채점 완료 "+r+"회");
            }
            check(in.read()==-1,"기록 끝에 예상 밖 데이터");
            logs.write("counts\t"+rows+"\t"+rawCompleted+"\t"+shortCompleted+"\t"+fourCompleted+"\t"+fiveCompleted+"\n");
        }
        try(var out=new DataOutputStream(new BufferedOutputStream(new GZIPOutputStream(
                 Files.newOutputStream(Path.of(a[2]),StandardOpenOption.CREATE_NEW),262144),262144))) {
            out.writeInt(ARMS);out.writeInt(PERIODS);out.writeInt(STATS);
            for(int arm=1;arm<=ARMS;arm++) for(int i=0;i<WIDTH;i++) out.writeInt(tallies[arm*WIDTH+i]);
            out.write(hits);
        }
    }
}
