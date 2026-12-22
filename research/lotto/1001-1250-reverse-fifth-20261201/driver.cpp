#include <CommonCrypto/CommonDigest.h>
#include <algorithm>
#include <array>
#include <cstdint>
#include <iostream>
#include <random>
#include <stdexcept>
#include <string>
#include <vector>
#include "sources.hpp"
#include "additional.hpp"
#include "rawpools.hpp"
#include "bands.hpp"
#include "scenarios.hpp"

using Mask=std::uint64_t;
using Pool=std::vector<Mask>;
constexpr int N=12000;

// A 45-bit ticket is nonzero. A fixed table avoids repeated node allocations for each small pool.
class TicketSet {
    std::vector<Mask> slots=std::vector<Mask>(32768);
    std::size_t locate(Mask m) const {
        Mask key=m;
        key=(key^(key>>30))*0xbf58476d1ce4e5b9ULL;
        key=(key^(key>>27))*0x94d049bb133111ebULL;
        auto i=static_cast<std::size_t>(key^(key>>31))&32767;
        while (slots[i]!=0 && slots[i]!=m) i=(i+1)&32767;
        return i;
    }
public:
    bool contains(Mask m) const {return slots[locate(m)]!=0;}
    bool add(Mask m) {
        auto& cell=slots[locate(m)];
        if (cell!=0) return false;
        cell=m;
        return true;
    }
};

std::string digest(const Pool& pool,int width=8) {
    std::array<unsigned char,CC_SHA256_DIGEST_LENGTH> bytes{};
    if (width==8) {
        // The archive uses little-endian 64-bit encodings on this host.
        std::uint16_t endian=1;
        if (*reinterpret_cast<unsigned char*>(&endian)!=1) throw std::runtime_error("little-endian archive required");
        CC_SHA256(pool.data(),static_cast<CC_LONG>(pool.size()*sizeof(Mask)),bytes.data());
    } else {
        std::vector<unsigned char> data;
        data.reserve(pool.size()*width);
        for (auto m:pool) for (int j=0;j<width;++j) data.push_back((m>>(8*j))&255);
        CC_SHA256(data.data(),static_cast<CC_LONG>(data.size()),bytes.data());
    }
    std::string out;
    for (auto b:bytes) {out+="0123456789abcdef"[b>>4];out+="0123456789abcdef"[b&15];}
    return out;
}

Pool read_pool(int size) {
    Pool result(size);
    for (auto& m:result) if (!(std::cin>>m) || (m>>45) || __builtin_popcountll(m)!=6)
        throw std::runtime_error("invalid six-number input");
    return result;
}

struct Variant {Pool games; int keptSize=0; int overlap=0; std::array<int,3> design{-1,-1,-1};};

std::vector<Variant> variants(const Pool& parent,Mask focus,Mask seed) {
    TicketSet original;
    for (auto m:parent) if (!original.add(m)) throw std::runtime_error("duplicate parent ticket");
    Pool shuffled=parent;
    std::mt19937_64 perm(seed^0xd0517ULL);
    std::shuffle(shuffled.begin(),shuffled.end(),perm);
    std::vector<Variant> results;
    for (int keptSize:{4800,9000}) {
        Pool kept(shuffled.begin(),shuffled.begin()+keptSize);
        TicketSet protectedSet;
        for (auto m:kept) protectedSet.add(m);
        auto fair=rb::fit(parent,kept,focus,false);
        auto conditional=rb::fit(parent,kept,focus,true);
        for (int recipe=0;recipe<5;++recipe) {
            Variant variant{kept,keptSize,keptSize};
            variant.games.reserve(N);
            auto seen=protectedSet;
            if (recipe<3) {
                auto design=recipe==0?rb::Design{0,5,18}:(recipe==1?fair:conditional);
                variant.design={design.h1,design.h2,design.parts};
                rb::Sampler generator(focus,design,seed^0x317acULL);
                int attempts=0;
                while (variant.games.size()<N) {
                    if (++attempts>3000000) throw std::runtime_error("could not fill a focus stratum");
                    Mask m=generator.next(static_cast<int>(variant.games.size())-keptSize);
                    if (!seen.add(m)) continue;
                    variant.games.push_back(m);
                    variant.overlap+=original.contains(m);
                }
            } else {
                auto donors=recipe==3?rs::shells(parent,kept,seed^0x15bf4ULL):rs::calibrated(parent,kept,seed^0x45c2daULL);
                for (auto m:donors) {
                    if (m>>45 || __builtin_popcountll(m)!=6 || !seen.add(m))
                        throw std::runtime_error("invalid distinct donor");
                    variant.games.push_back(m);
                    variant.overlap+=original.contains(m);
                }
            }
            if (variant.games.size()!=N) throw std::runtime_error("incomplete 12000-ticket case");
            results.push_back(std::move(variant));
        }
    }
    return results;
}

std::array<int,6> grades(const Pool& pool,Mask main,Mask bonus) {
    std::array<int,6> count{};
    for (auto m:pool) {
        int hits=__builtin_popcountll(m&main);
        int rank=hits==6?1:hits==5?((m&bonus)?2:3):hits==4?4:hits==3?5:0;
        ++count[rank];
    }
    return count;
}

int main(){
    std::ios::sync_with_stdio(false);
    std::cin.tie(nullptr);
    int draw,rep;
    Mask focus,algSeed,uniformSeed;
    while (std::cin>>draw>>rep>>focus>>algSeed>>uniformSeed) {
        Pool history=read_pool(156);
        std::vector<Pool> parents;
        parents.push_back(read_pool(N)); // 3.50
        auto first=finalsource::make(history,focus,algSeed^0x734aae29ULL);
        for (auto& p:first) parents.push_back(std::move(p)); // quota3, hedge, panels, blockPairs
        auto more=hsource::make(history,focus,algSeed^0xa47b395eULL);
        for (int i=1;i<4;++i) parents.push_back(std::move(more[i])); // panel222, neighbours, far39
        parents.push_back(read_pool(N)); // 2.75
        rawbatch::detail::Rng uniform(uniformSeed^0xfbc91ULL^0x8e573f7061ba2d09ULL);
        parents.push_back(rawbatch::detail::distinct(N,[&]{return rawbatch::detail::sample(uniform,45,6);}));
        std::vector<std::vector<Variant>> all;
        std::cout<<"READY "<<draw<<' '<<rep<<'\n';
        for (std::size_t i=0;i<parents.size();++i) {
            auto cases=variants(parents[i],focus,algSeed^0x1d5ce8b77ULL);
            std::cout<<digest(parents[i])<<' '<<(i==9?digest(parents[i],6):"-");
            for (const auto& v:cases) std::cout<<' '<<digest(v.games);
            std::cout<<'\n';
            all.push_back(std::move(cases));
        }
        std::cout.flush();
        int confirmed;
        Mask main,bonus;
        if (!(std::cin>>confirmed>>main>>bonus) || confirmed!=draw || __builtin_popcountll(main)!=6 ||
            __builtin_popcountll(bonus)!=1 || (main&bonus)) return 2;
        for (std::size_t i=0;i<parents.size();++i) {
            auto counts=grades(parents[i],main,bonus);
            for (int n:counts) std::cout<<n<<' ';
            std::cout<<'\n';
            for (int j=0;j<10;++j) {
                const auto& v=all[i][j];
                auto protectedFirst=counts[1] && std::find(v.games.begin(),v.games.begin()+v.keptSize,main)!=v.games.begin()+v.keptSize;
                std::cout<<v.overlap<<' '<<int(protectedFirst);
                for (int h:v.design) std::cout<<' '<<h;
                for (int n:grades(v.games,main,bonus)) std::cout<<' '<<n;
                std::cout<<'\n';
                if (draw-1001==((int(i)*10+j)*37+17+rep*23)%250) {
                    for (Mask m:v.games) std::cout<<m<<' ';
                    std::cout<<'\n';
                }
            }
        }
        std::cout.flush();
    }
    return std::cin.eof()?0:1;
}
