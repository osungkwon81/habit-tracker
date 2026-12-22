#pragma once

#include <algorithm>
#include <array>
#include <cstdint>
#include <cstdlib>
#include <limits>
#include <queue>
#include <stdexcept>
#include <utility>
#include <vector>

namespace targetmap {
using Mask = std::uint64_t;
using Cost = std::int64_t;
using Numbers = std::array<int,6>;
constexpr int n = 10;
constexpr Cost hit_weight = 10000000000LL;
constexpr Cost distance_weight = 200000;

inline Numbers decode(Mask m) {
    if (__builtin_popcountll(m)!=6 || (m>>45)) throw std::invalid_argument("invalid 6/45 mask");
    Numbers result{};
    for (int& b : result) { b=__builtin_ctzll(m); m&=m-1; }
    return result;
}

inline Cost distance(const Numbers& a,const Numbers& b) {
    int sum=0;
    for (int j=0;j<6;++j) sum+=std::abs(a[j]-b[j]);
    return distance_weight*sum;
}

inline std::vector<int> assign(const std::array<std::vector<Cost>,n>& cost,const std::vector<int>& ids) {
    const int m=static_cast<int>(ids.size());
    constexpr Cost inf=std::numeric_limits<Cost>::max()/4;
    std::array<Cost,n+1> row_price{};
    std::vector<Cost> column_price(m+1);
    std::vector<int> owner(m+1), previous(m+1);
    for (int row=1;row<=n;++row) {
        owner[0]=row;
        int col=0;
        std::vector<Cost> slack(m+1,inf);
        std::vector<bool> visited(m+1,false);
        do {
            visited[col]=true;
            int r=owner[col], next=0;
            Cost delta=inf;
            for (int j=1;j<=m;++j) if (!visited[j]) {
                Cost reduced=cost[r-1][j-1]-row_price[r]-column_price[j];
                if (reduced<slack[j]) { slack[j]=reduced; previous[j]=col; }
                if (slack[j]<delta) { delta=slack[j]; next=j; }
            }
            for (int j=0;j<=m;++j) {
                if (visited[j]) { row_price[owner[j]]+=delta; column_price[j]-=delta; }
                else slack[j]-=delta;
            }
            col=next;
        } while (owner[col]!=0);
        while (col!=0) {
            int prev=previous[col];
            owner[col]=owner[prev];
            col=prev;
        }
    }
    std::vector<int> selected(n,-1);
    for (int j=1;j<=m;++j) if (owner[j]!=0) selected[owner[j]-1]=ids[j-1];
    return selected;
}

inline std::vector<int> one(const std::vector<Mask>& targets,const std::vector<Mask>& pool,
                            const std::vector<Numbers>& positions) {
    if (targets.size()!=n) throw std::invalid_argument("ten direct targets required");
    std::array<Numbers,n> wanted{};
    std::vector<int> ids;
    ids.reserve(n*n);
    for (int r=0;r<n;++r) {
        wanted[r]=decode(targets[r]);
        // Only nine other rows can occupy cheaper slots. A top-ten candidate is always sufficient.
        std::priority_queue<std::pair<Cost,int>> best;
        for (int j=0;j<static_cast<int>(pool.size());++j) {
            Cost base=hit_weight*(6-__builtin_popcountll(targets[r]&pool[j]))+j;
            if (best.size()==n && base>=best.top().first) continue;
            Cost v=base+distance(wanted[r],positions[j]);
            if (best.size()==n && v>=best.top().first) continue;
            if (best.size()==n) best.pop();
            best.emplace(v,j);
        }
        while (!best.empty()) { ids.push_back(best.top().second); best.pop(); }
    }
    std::sort(ids.begin(),ids.end());
    ids.erase(std::unique(ids.begin(),ids.end()),ids.end());
    std::array<std::vector<Cost>,n> costs;
    for (int r=0;r<n;++r) {
        costs[r].reserve(ids.size());
        for (int j : ids)
            costs[r].push_back(hit_weight*(6-__builtin_popcountll(targets[r]&pool[j]))+
                               distance(wanted[r],positions[j])+j);
    }
    return assign(costs,ids);
}

inline std::vector<std::vector<int>> all(const std::vector<std::vector<Mask>>& targets,
                                         const std::vector<Mask>& pool) {
    if (pool.size()!=12000) throw std::invalid_argument("expected 12000 original tickets");
    std::vector<Numbers> positions;
    positions.reserve(pool.size());
    for (Mask m : pool) positions.push_back(decode(m));
    std::vector<std::vector<int>> result;
    for (const auto& t : targets) result.push_back(one(t,pool,positions));
    return result;
}

inline std::vector<int> map(const std::vector<Mask>& targets,const std::vector<Mask>& pool) {
    return all({targets},pool).front();
}
}
