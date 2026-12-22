#pragma once
#include "mix.hpp"
struct Parents{
    Start first;vector<ifstream> files;
    Parents(char**argv,const string& tags):first(argv){
        auto parent=filesystem::path(argv[2]).parent_path().parent_path();
        for(char t:tags){
            files.emplace_back(parent/string(1,t)/(string(argv[1])+".bin"),ios::binary);
            assert(files.back());
        }
    }
    void combine(Shift& q){
        first.get(q.p);
        vector<Game> cards=q.initial;
        for(auto& in:files){
            Basis s;array<Game,96> seq;
            assert(in.read((char*)&s,sizeof(s))&&in.read((char*)&seq,sizeof(seq))&&s.count==L);
            for(int j=0;j<96;j++){
                if(j&&seq[j].v.a==seq[0].v.a)break;
                cards.push_back(seq[j]);
            }
        }
        sort(cards.begin(),cards.end(),[](const Game& a,const Game& b){return make_tuple(a.v.a,a.v.j,a.g)>make_tuple(b.v.a,b.v.j,b.g);});
        q.initial.clear();
        for(auto& g:cards)if(q.initial.empty()||q.initial.back().v.j<g.v.j){
            q.initial.push_back(g);
            for(U x:g.g)q.p.b.put(x);
            q.p.opt.add(g);
        }
    }
};
