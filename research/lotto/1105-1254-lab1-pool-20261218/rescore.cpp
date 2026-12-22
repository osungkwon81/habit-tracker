#include "bank.hpp"
struct StepMatch{int own,joint;array<uint8_t,5> grade;};
int main(int argc,char**argv){
    tables();ios::sync_with_stdio(false);assert(argc>=4);
    string seed=argv[1];int count=0;
    ifstream inputs("state/"+seed+".in",ios::binary);
    ifstream answers("../1105-1254-lab1-coverage-20261217/draws.tsv");
    vector<ifstream> files;
    vector<int> widths;
    for(int k=3;k<argc;k++){
        string spec=argv[k];files.emplace_back("runs/"+spec.substr(0,1)+"/"+seed+".bin",ios::binary);
        assert(files.back());widths.push_back(stoi(spec.substr(1)));
    }
    assert(!filesystem::exists(argv[2])&&inputs&&answers);ofstream out(argv[2],ios::binary);
    for(int t=1;t<=1254;t++){
        int p,k;assert(answers>>p&&p==t);U d=0;
        for(int j=0;j<6;j++){assert(answers>>k);d|=1ULL<<(k-1);}
        assert(answers>>k);U bonus=1ULL<<(k-1);
        if(t<1105)continue;
        Source ref;assert(inputs.read((char*)&ref,sizeof(ref))&&ref.round==t);
        vector<Game> games;
        for(int j=0;j<files.size();j++){
            auto& f=files[j];Summary stats;assert(f.read((char*)&stats,sizeof(stats))&&stats.count==L);
            int old=games.size();games.resize(old+widths[j]);
            assert(f.read((char*)(games.data()+old),widths[j]*sizeof(Game)));
        }
        int freq[45]{};map<Ten,StepMatch> known;vector<Ten> order;
        for(auto& z:games){
            z.g=sortKey(z.g);
            if(known.emplace(z.g,StepMatch{z.v.a,z.v.j,{}}).second)order.push_back(z.g);
            else assert(known.at(z.g).own==z.v.a&&known.at(z.g).joint==z.v.j);
        }
        Avoid prev[11]{};prev[0].attach(ref.fixed);
        int cnt[11]{};cnt[0]=ref.base;
        Ten older{};
        for(auto& [ticket,s]:known){
            assert(linearArea(ticket)==s.own&&s.own<=1875065);
            bool diff=false;
            for(int l=0;l<10;l++){
                U x=ticket[l];
                int hit=bits(x&d);
                if(hit>=3)s.grade[hit==6?4:hit==5?(x&bonus?3:2):hit-3]++;
                if(x!=older[l])diff=true;
                if(!diff)continue;
                cnt[l+1]=cnt[l]+prev[l].gain(x);
                if(l!=9){prev[l+1]=prev[l];prev[l+1].add(x);}
            }
            assert(cnt[10]==s.joint);
            older=ticket;count++;
        }
        for(auto& z:games)out.write((char*)known.at(z.g).grade.data(),5);
    }
    for(auto& f:files)assert(f.peek()==EOF);
    out.close();assert(out);cout<<count<<endl;
}
