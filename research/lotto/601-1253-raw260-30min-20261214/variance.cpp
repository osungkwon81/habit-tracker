// Binomial moments of the intersection size of two distinct tickets.
constexpr int rawN=12000;
using Deck=std::array<Mask,rawN>;
using Histogram=std::array<int64_t,7>;
std::vector<uint16_t> counts[6];
template<int level> inline void visit(Mask rest,int prev,Histogram& hist){
    while(rest){
        int k=__builtin_ctzll(rest);rest&=rest-1;
        int rank=prev+choose[k][level];
        hist[level]+=counts[level][rank]++;
        if constexpr(level<5)visit<level+1>(rest,rank,hist);
    }
}
Histogram solve(const Deck& deck){
    for(int k=1;k<6;k++)std::fill(counts[k].begin(),counts[k].end(),0);
    Histogram m{};m[0]=int64_t(rawN)*(rawN-1)/2;
    for(Mask x:deck)visit<1>(x,0,m);
    for(int k=5;k>=0;k--){
        for(int j=k+1;j<=5;j++)m[k]-=choose[j][k]*m[j];
        assert(m[k]>=0);
    }
    assert(std::accumulate(m.begin(),m.end(),int64_t(0))==int64_t(rawN)*(rawN-1)/2);
    return m;
}
int main(int argc,char** argv){
    if(argc!=4)return 1;
    tables();
    for(int j=1;j<=5;j++)counts[j].resize(choose[45][j]);
    std::ifstream f(argv[1],std::ios::binary);
    std::ofstream out(argv[2],std::ios::binary);
    out.write((char*)pairs,7*sizeof(int));
    int n=std::stoi(argv[3]);
    for(int i=0;i<n*16;i++){
        Deck d;
        f.read((char*)d.data(),sizeof(d));assert(f);
        f.seekg(8*560,std::ios::cur);
        Histogram m=solve(d);
        if(i==0 || i==15 || i==16*n-1){
            Histogram exact{};
            for(int j=0;j<rawN;j++)for(int k=0;k<j;k++)++exact[bits(d[j]&d[k])];
            assert(exact==m);
        }
        out.write((char*)m.data(),sizeof(m));
    }
    out.close();return out?0:3;
}
