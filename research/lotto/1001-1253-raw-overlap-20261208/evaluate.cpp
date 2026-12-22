#define main previous_coverage_main
#include "../1001-1250-case10-exact-swap-20261207/optimizer.cpp"
#undef main
#include <cmath>
#include <iomanip>
#include <numeric>
#include <stdexcept>
#include <string>

using Numbers=std::array<int,6>;
template<int K,class Visitor> void enumerate(Numbers& ns,int left,int high,Visitor& visit) {
    if(left==0){visit(ns);return;}
    for(int n=left-1;n<high;n++) {
        ns[left-1]=n;
        enumerate<K>(ns,left-1,n,visit);
    }
}
int indexSubset(const Numbers& ns,int size,int remove=-1) {
    int rank=0,k=1;
    for(int i=0;i<size;i++) if(i!=remove) rank+=choose[ns[i]][k++];
    return rank;
}
template<int K> auto incidence() {
    std::vector<std::array<int,K>> refs(choose[45][K]);
    Numbers ns{};
    auto visit=[&](const Numbers& sorted) {
        auto& cell=refs[indexSubset(sorted,K)];
        for(int i=0;i<K;i++) cell[i]=indexSubset(sorted,K,i);
    };
    enumerate<K>(ns,K,45,visit);
    return refs;
}
struct Block {int count,base,constant; std::array<int,5> offset;};
struct ExactCounts {
    std::vector<std::array<int,4>> fromThree=incidence<4>();
    std::vector<std::array<int,5>> fromFour=incidence<5>();
    std::vector<Block> blocks;
    ExactCounts() {
        Numbers ns{};
        auto visit=[&](const Numbers& five) {
            if(!five[0]) return;
            Numbers six{};
            std::copy_n(five.begin(),5,six.begin()+1);
            Block b{five[0],indexSubset(six,6),indexSubset(five,5),{}};
            for(int j=0;j<5;j++) b.offset[j]=indexSubset(six,6,j+1);
            blocks.push_back(b);
        };
        enumerate<5>(ns,5,45,visit);
    }
    void evaluate(const std::vector<Mask>& raw) const {
        std::vector<int> f3(choose[45][3]),f4(choose[45][4]),f5(choose[45][5]);
        std::vector<uint8_t> f6(D,0);
        for(Mask m:raw) {
            Numbers ns{};
            for(int i=0;i<6;i++){ns[i]=__builtin_ctzll(m);m&=m-1;}
            int rank=indexSubset(ns,6);
            assert(!f6[rank]);
            f6[rank]=1;
            for(int i=0;i<6;i++){
                ++f5[indexSubset(ns,6,i)];
                for(int j=i+1;j<6;j++){
                    Numbers four{};int n=0;
                    for(int k=0;k<6;k++) if(k!=i&&k!=j) four[n++]=ns[k];
                    ++f4[indexSubset(four,4)];
                    // Remove only a third position greater than j so that each triple is counted once.
                    for(int h=j+1;h<6;h++) ++f3[indexSubset(four,4,h-2)];
                }
            }
        }
        std::vector<int> threeInFour(f4.size());
        for(size_t i=0;i<f4.size();++i) for(int j:fromThree[i]) threeInFour[i]+=f3[j];
        struct Totals{int s3,s4,s5;};
        std::vector<Totals> five(f5.size());
        for(size_t i=0;i<f5.size();++i) {
            int s3=0,s4=0;
            for(int j:fromFour[i]) {s3+=threeInFour[j];s4+=f4[j];}
            five[i]={s3/2,s4,f5[i]};
        }
        std::vector<int> histogram(raw.size()+1);
        int low=0,upper=0;
        int64_t sum=0,sum4=0,sumUpper=0,squares=0;
        for(const auto& b:blocks) for(int a=0;a<b.count;++a) {
            auto v=five[b.constant];
            for(int offset:b.offset) {
                auto add=five[offset+a];
                v.s3+=add.s3;v.s4+=add.s4;v.s5+=add.s5;
            }
            int six=f6[b.base+a];
            int four=v.s4/2-5*v.s5+15*six;
            int fivePlus=v.s5-5*six;
            int all=v.s3/3-3*(v.s4/2)+6*v.s5-10*six;
            assert(all>=four+fivePlus && all<=int(raw.size()) && four>=0 && fivePlus>=0);
            ++histogram[all]; low+=four<=2;upper+=fivePlus>0;
            sum+=all;sum4+=four;sumUpper+=fivePlus;squares+=int64_t(all)*all;
        }
        assert(std::accumulate(histogram.begin(),histogram.end(),0)==D);
        assert(sum==int64_t(one)*12000 && sum4==11115LL*12000 && sumUpper==235LL*12000);
        int q10=0, cumulative=histogram[0];
        while(cumulative<(D+9)/10) cumulative+=histogram[++q10];
        auto mean=double(sum)/D;
        std::cout<<' '<<low<<' '<<upper<<' '<<q10<<' '<<std::sqrt(double(squares)/D-mean*mean);
    }
};
Mask readMask(std::ifstream& input) {
    unsigned char bytes[8];
    if(!input.read(reinterpret_cast<char*>(bytes),8)) throw std::runtime_error("Truncated frozen selection");
    Mask m=0;
    for(auto b:bytes) m=(m<<8)|b;
    assert(bits(m)==6 && m<=full);
    return m;
}
template<class Games> auto grade(const Games& games, Mask draw, Mask bonus) {
    std::array<int,5> counts{};
    for(auto g:games) {
        int h=bits(g & draw);
        if(h>=3) ++counts[h==6?0:h==5?(g&bonus?1:2):h==4?3:4];
    }
    return counts;
}
int main(int argc,char** argv) {
    if(argc!=3) return 2;
    std::string folder=argv[1];
    int panel=std::stoi(argv[2]);
    tables(); ExactCounts exact;
    std::ifstream in(folder+"/draws.tsv");
    int round;
    std::cout<<std::setprecision(12);
    while(in>>round) {
        int n; Mask draw=0;
        for(int j=0;j<6;j++){in>>n;draw|=Mask(1)<<(n-1);}
        in>>n;Mask bonus=Mask(1)<<(n-1);
        if(round<1001) continue;
        std::ifstream data(folder+"/"+std::to_string(panel)+"-"+std::to_string(round)+".dat",std::ios::binary);
        for(int arm=0;arm<6;arm++) {
            Set ten;std::vector<Mask> raw(12000);
            for(auto& m:ten)m=readMask(data);
            for(auto& m:raw)m=readMask(data);
            std::cout<<round<<' '<<panel<<' '<<arm<<' '<<Layout(ten).covered;
            for(auto g:grade(raw,draw,bonus))std::cout<<' '<<g;
            for(auto g:grade(ten,draw,bonus))std::cout<<' '<<g;
            for(auto m:ten)std::cout<<' '<<m;
            if((round-1001)%21==0)exact.evaluate(raw);
            std::cout<<'\n';
        }
        if(data.peek()!=EOF) throw std::runtime_error("Unexpected selection length");
    }
    return round==1253?0:2;
}
