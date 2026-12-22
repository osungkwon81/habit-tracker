#pragma once
#define main blocked_previous_main
#include "../30games-9h-20261220/blind.cpp"
#undef main
const string prevdir="../30games-9h-20261220/";
Pack shape{};
struct Record{ Input row; Totals a; };
void setup(){
    tables();
    ifstream f("base/layout18.tsv");long long t,lo,steps,expected;f>>t>>lo>>steps>>expected;
    for(auto& g:shape)f>>g;
    assert(f&&validPack(shape)&&area30(shape)==expected&&expected==4815760);
}
Totals cover(const Pack& a){return {area30(a),upperArea(a,4),upperArea(a,5)};}
vector<Record> readCases(int first,int p,int nseed){
    vector<Record> data;
    for(int q=p;q<p+nseed;q++){
        ifstream in("hands/"+to_string(q)+".origin",ios::binary);
        for(int t=first;t<first+150;t++){
            Record a{};
            assert(in.read((char*)&a,sizeof(a)));
            assert(a.row.t==t&&a.row.p==q&&a.row.seed==experimentSeed(q,t));
            data.push_back(a);
        }
        assert(in.peek()==EOF);
    }
    return data;
}
bool safe(const Totals& a,const Totals& b){
    for(int k=0;k<3;k++)if(a[k]<b[k])return false;
    return true;
}
void cache(int p,int first){
    ifstream src(prevdir+"input/"+to_string(p)+".tsv");
    bool recent=first==1106;
    ifstream last("base/X"+to_string(p)+".raw",ios::binary);
    string dest="hands/"+to_string(p)+".origin";
    assert(!filesystem::exists(dest));ofstream f(dest+".part",ios::binary);assert(f&&src);
    for(int t=first;t<first+150;t++){
        Record r{};auto& a=r.row;
        src>>a.t>>a.p>>a.seed;for(auto& k:a.a)src>>k;
        assert(src&&a.t==t&&a.p==p&&a.seed==experimentSeed(p,t)&&validPack(a.a));
        if(recent){
            Pack original;
            assert(last.read((char*)&original,sizeof(Pack))&&original==a.a&&last.read((char*)&r.a,sizeof(Totals)));
            last.seekg(6*(sizeof(Pack)+sizeof(Totals)),ios::cur);
        }else r.a=cover(a.a);
        if((t-first)==(p%150))assert(cover(a.a)==r.a&&census(a.a)==r.a);
        emit(f,r);
    }
    f.close();assert(f);filesystem::rename(dest+".part",dest);
    cout<<p<<' '<<first<<' '<<time(nullptr)<<endl;
}
