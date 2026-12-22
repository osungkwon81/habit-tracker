import java.io.*;
import java.nio.file.*;
import java.util.*;
import java.util.zip.GZIPInputStream;

public final class Dedup128 {
    private static final int PREVIOUS=64_003, NEW=128_003, ALL=PREVIOUS+NEW;
    private static final int MASK=(1<<20)-1;
    private record EntryKey(int group,long firstThree,long lastTwoAndCount) {}

    private static final class Partition {
        private final int limit;
        private final int[] groups=new int[ALL], counts=new int[ALL];
        private final Map<EntryKey,Integer> next=new HashMap<>();
        Partition(int limit) {this.limit=limit;}

        void accept(int arm,int count,long first,long last) {
            if(groups[arm]<0) return;
            long tail=limit==4?last&MASK:last;
            var key=new EntryKey(groups[arm],first,tail|((long)Math.min(count,limit)<<40));
            int group=next.computeIfAbsent(key,k->next.size());
            groups[arm]=group;
            counts[group]++;
        }

        void finishContext() {
            for(int i=0;i<ALL;i++) if(groups[i]>=0 && counts[groups[i]]==1) groups[i]=-1;
            Arrays.fill(counts,0,next.size(),0);
            next.clear();
        }

        int[] representatives() {
            int[] result=new int[ALL], earliest=new int[ALL];
            Arrays.fill(earliest,-1);
            for(int i=0;i<ALL;i++) {
                int g=groups[i];
                if(g<0) {
                    result[i]=i;
                } else {
                    if(earliest[g]<0) earliest[g]=i;
                    result[i]=earliest[g];
                }
            }
            return result;
        }
    }

    private static DataInputStream archive(String path) throws IOException {
        return new DataInputStream(new BufferedInputStream(
            new GZIPInputStream(Files.newInputStream(Path.of(path)),262144),262144));
    }

    private static void readContext(DataInputStream in,int round,int seed,int begin,int size,Partition four,Partition five) throws IOException {
        if(in.readUnsignedShort()!=round || in.readUnsignedByte()!=seed) throw new IOException("회차·시드 불일치");
        int pools=in.readUnsignedShort();
        for(int i=0;i<pools;i++) {
            in.skipNBytes(6);
            in.skipNBytes(3L*in.readUnsignedShort());
        }
        int shorts=in.readUnsignedShort();
        for(int i=0;i<shorts;i++) {
            in.skipNBytes(2);
            in.skipNBytes(3L*in.readUnsignedShort());
        }
        for(int i=begin;i<begin+size;i++) {
            in.skipNBytes(8);
            int count=in.readUnsignedShort();
            if(count>5) throw new IOException("발급 수 오류");
            if(four.groups[i]<0 && five.groups[i]<0) {
                in.skipNBytes(3L*count);
                continue;
            }
            long first=0,last=0;
            for(int j=0;j<count;j++) {
                long number=(in.readUnsignedByte()<<16)+in.readUnsignedShort();
                if(number>=1_000_000) throw new IOException("발급 번호 범위 오류");
                if(j<3) first|=number<<(20*j);
                else last|=number<<(20*(j-3));
            }
            four.accept(i,count,first,last);
            five.accept(i,count,first,last);
        }
    }

    public static void main(String[] args) throws IOException {
        var four=new Partition(4);
        var five=new Partition(5);
        try(var old=archive(args[0]);var current=archive(args[1])) {
            for(int round=157;round<=344;round++) for(int seed=0;seed<3;seed++) {
                readContext(old,round,seed,0,PREVIOUS,four,five);
                readContext(current,round,seed,PREVIOUS,NEW,four,five);
                four.finishContext();
                five.finishContext();
            }
            if(old.read()!=-1 || current.read()!=-1) throw new IOException("발급 순서 기록에 다음 행이 남았습니다.");
        }
        int[] a=four.representatives(), b=five.representatives();
        int[] reference={64_001,64_002,13_513};
        for(int i=0;i<reference.length;i++) {
            int old=reference[i]-1,current=PREVIOUS+128_000+i;
            if(a[old]!=a[current] || b[old]!=b[current]) throw new IOException("기준 방식 발급 순서 변경");
        }
        try(var out=Files.newBufferedWriter(Path.of(args[2]),StandardOpenOption.CREATE_NEW)) {
            out.write("case\tfirst4\tfirst5\n");
            for(int i=PREVIOUS;i<ALL;i++) {
                if(b[i]!=i && a[b[i]]!=a[i]) throw new IOException("첫 5세트 중복이 첫 4세트를 포함하지 않습니다.");
                out.write((i-PREVIOUS+1)+"\t"+display(a[i])+"\t"+display(b[i])+"\n");
            }
        }
    }

    private static String display(int index) {
        return index<PREVIOUS?"previous:"+(index+1):"new:"+(index-PREVIOUS+1);
    }
}
