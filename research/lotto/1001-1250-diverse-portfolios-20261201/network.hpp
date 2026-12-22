#pragma once

#include <algorithm>
#include <array>
#include <cstdint>
#include <cstdlib>
#include <limits>
#include <numeric>
#include <random>
#include <stdexcept>
#include <vector>

namespace netbatch {
using Mask = std::uint64_t;
using Pool = std::vector<Mask>;
using Picks = std::vector<int>;
inline int size(Mask m) { return __builtin_popcountll(m); }
inline bool has(const Picks& v, int i) { return std::find(v.begin(),v.end(),i)!=v.end(); }

inline Picks chain(const Pool& p,const Picks& order) {
    Picks out{order[0]};
    while (out.size()<10) {
        int win=-1;
        std::array<int,3> score{};
        for (int i : order) {
            if (has(out,i)) continue;
            int parent=size(p[i]&p[out.back()]), excess=0, other=0;
            for (std::size_t j=0;j+1<out.size();++j) {
                int hits=size(p[i]&p[out[j]]);
                other+=hits;
                excess+=std::max(0,hits-1);
            }
            std::array<int,3> s{-std::abs(parent-1),-excess,-other};
            if (win<0||s>score) {win=i;score=s;}
            if (s==std::array<int,3>{0,0,0}) break;
        }
        out.push_back(win);
    }
    return out;
}

inline Picks star(const Pool& p,const Picks& order,std::mt19937_64& rng) {
    Mask center=0;
    int support=-1;
    for (int t=0;t<32 && t<static_cast<int>(order.size()) && support<10;++t) {
        Mask m=p[order[t]];
        std::array<Mask,6> bits{};
        for (Mask& bit:bits) {bit=m&-m; m^=bit;}
        std::shuffle(bits.begin(),bits.end(),rng);
        for (int a=0; a<5 && support<10; ++a) for (int b=a+1;b<6 && support<10;++b) {
            Mask core=bits[a]|bits[b];
            int n=0;
            for (int i:order) if ((p[i]&core)==core && ++n==10) break;
            if (n>support) {center=core; support=n;}
        }
    }
    Picks out;
    Mask used=0;
    while (out.size()<10) {
        int win=-1;
        std::array<int,3> score{};
        for (int i:order) {
            if (has(out,i)) continue;
            Mask wing=p[i]&~center;
            int worst=0;
            for (int j:out) worst=std::max(worst,size(wing&p[j]));
            std::array<int,3> s{size(center&p[i]),-worst,-size(wing&used)};
            if (win<0||s>score) {win=i;score=s;}
            if (s==std::array<int,3>{2,0,0}) break;
        }
        out.push_back(win); used|=p[win];
    }
    return out;
}

inline Picks paired(const Pool& p,const Picks& order,std::mt19937_64& rng) {
    Picks out;
    std::vector<Mask> previousCores;
    Mask used=0;
    for (int k=0;k<5;++k) {
        int a=-1, minReuse=7;
        for (int i:order) {
            if (has(out,i)) continue;
            int reuse=size(p[i]&used);
            if (reuse<minReuse) {a=i; minReuse=reuse;}
            if (!reuse) break;
        }
        std::array<Mask,6> bits{};
        Mask m=p[a];
        for (Mask& bit:bits) {bit=m&-m; m^=bit;}
        std::shuffle(bits.begin(),bits.end(),rng);
        Mask wanted=0;
        int bestCost=10;
        for (int x=0;x<4;++x) for(int y=x+1;y<5;++y) for(int z=y+1;z<6;++z) {
            Mask core=bits[x]|bits[y]|bits[z];
            int cost=size(core&used)+(std::find(previousCores.begin(),previousCores.end(),core)!=previousCores.end()?4:0);
            if (cost<bestCost) {wanted=core; bestCost=cost;}
        }
        int b=-1; std::array<int,4> score{};
        out.push_back(a);
        for(int i:order) {
            if (has(out,i)) continue;
            Mask common=p[i]&p[a];
            bool newCore=std::find(previousCores.begin(),previousCores.end(),common)==previousCores.end();
            std::array<int,4> s{-std::abs(3-size(common)),int(newCore),int(common==wanted),-size(p[i]&used)};
            if (b<0||s>score) {b=i;score=s;}
            if (s==std::array<int,4>{0,1,1,0}) break;
        }
        out.push_back(b); previousCores.push_back(p[a]&p[b]); used|=p[a]|p[b];
    }
    return out;
}

inline Picks relay(const Pool& p,const Picks& order) {
    Picks out{order.back()};
    Mask used=p[out.back()], priorCore=0;
    while(out.size()<10) {
        int win=-1; std::array<int,5> score{};
        Mask last=p[out.back()];
        for (int i:order) {
            if(has(out,i)) continue;
            int common=size(p[i]&last), fresh=size(p[i]&~used), carry=size(p[i]&priorCore);
            int off=std::max({0,3-common,common-4});
            std::array<int,5> s{-off,int(fresh>0),-std::max(0,carry-1),fresh,-carry};
            if(win<0||s>score) {win=i;score=s;}
            if(s==std::array<int,5>{0,1,0,3,0}) break;
        }
        priorCore=p[win]&last; used|=p[win]; out.push_back(win);
    }
    return out;
}

struct Quota {
    const Pool& p;
    const Picks& order;
    std::array<Mask,5> groups{};
    Picks path, deepest;
    int nodes=0;
    int overflow(Mask doubled) const {
        int spill=0;
        for (Mask group:groups) spill+=std::max(0,size(doubled&group)-3);
        return spill;
    }
    bool search(Mask seen,Mask doubled) {
        if(path.size()>deepest.size()) deepest=path;
        if(path.size()==10) return true;
        if(++nodes>32) return false;
        std::array<int,3> slot{-1,-1,-1}, value{-1,-1,-1};
        for(int i:order) {
            Mask m=p[i];
            if ((m&doubled)||has(path,i)) continue;
            Mask next=doubled|(m&seen);
            if (overflow(next)) continue;
            int fresh=size(m&~seen);
            if (45-size(seen)-fresh>6*(9-static_cast<int>(path.size()))) continue;
            int pos=0; while(pos<3 && fresh<=value[pos]) ++pos;
            if(pos<3) {
                for(int j=2;j>pos;--j) {slot[j]=slot[j-1];value[j]=value[j-1];}
                slot[pos]=i; value[pos]=fresh;
            }
            if(value[2]==6) break;
        }
        for(int i:slot) if(i>=0) {
            path.push_back(i);
            if(search(seen|p[i],doubled|(seen&p[i]))) return true;
            path.pop_back();
            if(nodes>=32) break;
        }
        return false;
    }
    Picks solve() {
        if(search(0,0)) return path;
        Picks out=deepest;
        Mask seen=0,doubled=0;
        for(int i:out) {doubled|=seen&p[i];seen|=p[i];}
        while(out.size()<10) {
            int win=-1;std::array<int,3> score{};
            for(int i:order) {
                if(has(out,i)) continue;
                Mask m=p[i];
                std::array<int,3> s{size(m&~seen),-size(m&doubled),-overflow(doubled|(seen&m))};
                if(win<0||s>score) {win=i;score=s;}
            }
            doubled|=seen&p[win]; seen|=p[win]; out.push_back(win);
        }
        return out;
    }
};

inline std::vector<Picks> make(const Pool& pool,const Pool&,std::uint64_t seed) {
    if(pool.size()<10) throw std::invalid_argument("network portfolio requires ten tickets");
    std::mt19937_64 rng(seed^0x33a7c2b8b09cd121ULL);
    Picks order(pool.size());
    std::iota(order.begin(),order.end(),0); std::shuffle(order.begin(),order.end(),rng);
    Quota q{pool,order};
    std::array<int,45> balls{};
    std::iota(balls.begin(),balls.end(),0); std::shuffle(balls.begin(),balls.end(),rng);
    for(int i=0;i<45;++i) q.groups[i/9]|=Mask{1}<<balls[i];
    return {chain(pool,order),star(pool,order,rng),paired(pool,order,rng),relay(pool,order),q.solve()};
}
}
