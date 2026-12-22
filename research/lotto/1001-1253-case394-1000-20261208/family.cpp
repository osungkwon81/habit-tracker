#define main previous_experiment_main
#include "../1001-1253-overlap50-tail1000-20261208/compare.cpp"
#undef main

constexpr int tailCounts[]={6,8,10,12,14,16,18,20,24,32};
constexpr int breadths[]={4,8,16,32,64};
struct Scope {
    Group ranked,rare;
    std::array<Group,4> bands;
};
struct Family {
    const Pool& pool;
    std::array<Scope,5> scopes;
    Mask stream;
    explicit Family(const Pool& p):pool(p),stream(p.firstSeed^0x4F55544552ULL) {
        int phase=mix(p.seed^0x535452495045ULL)&1;
        for(int s=0;s<5;++s) {
            auto allowed=[&](int i){
                switch(s){
                    case 0:return i<7200 || i>=9600;
                    case 1:return true;
                    case 2:return (i>=4800 && i<8400) || i>=9600;
                    case 3:return i<6000 || (i>=7200 && i<10800);
                    default:return ((i-3600)/600)%2==phase;
                }
            };
            auto& scope=scopes[s];
            for(Id i:p.orders[0][3])if(allowed(i)){
                scope.rare.push_back(i);
                scope.bands[(i-3600)/2100].push_back(i);
            }
            for(int i=3600;i<12000;i++)if(allowed(i))scope.ranked.push_back(i);
        }
    }
    static bool has(const Id* v,int count,Id x){return std::find(v,v+count,x)!=v+count;}
    void byBand(const Scope& scope,Id* tail,int q,int breadth)const{
        int order[32],count[4]{},taken[4]{},k=0,offset=mix(stream^0x42414E44ULL)%4;
        for(int step=0;k<q;step++){
            int b=(offset+step)%4;
            if(!scope.bands[b].empty()){order[k++]=b;++count[b];}
        }
        for(int j=0;j<q;++j){
            int b=order[j], slot=taken[b]++, total=count[b];
            const auto& g=scope.bands[b];
            int size=std::min(breadth*total,int(g.size()));
            int lo=slot*size/total,hi=(slot+1)*size/total;
            tail[j]=g[lo+mix(stream^0x42414E44ULL^Mask(b*64+slot))%(hi-lo)];
        }
    }
    void lowPairs(const Scope& scope,Id* tail,int q,int breadth)const{
        for(int j=0;j<q;j++){
            auto rng=mix(stream^0x50414952ULL^Mask(j));
            int start=rng%breadth,stride=((rng>>17)%breadth)|1;
            int best=1000000,againstHead=1000000;
            for(int trial=0;trial<4;trial++){
                Id id=scope.rare[j*breadth+(start+trial*stride)%breadth];
                int cost=0;
                for(int k=0;k<j;k++){int n=bits(pool.masks[id]&pool.masks[tail[k]]);cost+=n*(n-1)/2;}
                if(cost<best || (cost==best && pool.pairLoss[id]<againstHead)){
                    best=cost;againstHead=pool.pairLoss[id];tail[j]=id;
                }
            }
        }
    }
    void explore(const Scope& scope,Id* tail,int q,int breadth,int scopeId)const{
        int probes=(q+2)/4, rest=q-probes;
        std::array<Id,32> chosen{};
        bool reserved[32]{};
        int size=int(scope.ranked.size());
        for(int i=0;i<probes;i++){
            int pos=(2*i+1)*q/(2*probes),lo=i*size/probes,hi=(i+1)*size/probes;
            Mask salt=0x50524F4245ULL ^ Mask((q*128+breadth)*8+scopeId);
            Id id=scope.ranked[lo+mix(stream^salt^Mask(i))%(hi-lo)];
            chosen[i]=tail[pos]=id;reserved[pos]=true;
        }
        int used=probes;
        for(int j=0,k=0;j<q;j++)if(!reserved[j]){
            int start=mix(stream^Mask(k))%breadth;int pos=k++*breadth;
            Id id=0;
            for(int t=0;t<breadth;t++){
                Id test=scope.rare[pos+(start+t)%breadth];
                if(!has(chosen.data(),used,test)){id=test;break;}
            }
            if(!id){
                for(Id test:scope.rare)if(!has(chosen.data(),used,test)){id=test;break;}
            }
            assert(id>=3600);
            tail[j]=chosen[used++]=id;
        }
        assert(used==q && rest>0);
    }
    Initial select(int id)const{
        if(id==0)return pool.initial(394);
        if(id==1001)return pool.initial(221);
        if(id==1002)return pool.baseline;
        int v=id-1,method=v%4,breadth=breadths[(v/4)%5],s=(v/20)%5,q=tailCounts[v/100];
        const auto& scope=scopes[s];
        auto a=pool.baseline;Id* tail=a.data()+160-q;
        switch(method){
            case 0:for(int j=0;j<q;j++)tail[j]=scope.rare[(j+1)*breadth-1-mix(stream^Mask(j))%breadth];break;
            case 1:byBand(scope,tail,q,breadth);break;
            case 2:lowPairs(scope,tail,q,breadth);break;
            default:explore(scope,tail,q,breadth,s);break;
        }
        return a;
    }
};
int main(int argc,char** argv){
    if(argc!=5)return 2;
    tables();
    std::string root=argv[1];int panel=std::stoi(argv[2]);
    std::vector<int> ids;
    if(std::string(argv[3])=="all"){ids.resize(1003);std::iota(ids.begin(),ids.end(),0);}
    else{std::istringstream list(argv[3]);std::string x;while(std::getline(list,x,','))ids.push_back(std::stoi(x));}
    std::ofstream out(argv[4],std::ios::binary);
    std::ifstream draws(root+"/draws.tsv");int round,count=0;
    while(draws>>round){
        Mask win=0;int n;
        for(int j=0;j<6;j++){draws>>n;win|=1ULL<<(n-1);}draws>>n;
        if(round<1001)continue;
        std::ifstream input(root+"/"+std::to_string(panel)+"-"+std::to_string(round)+".bin",std::ios::binary);
        Pool pool(input);Family family(pool);
        std::array<uint8_t,12000> grades{};
        for(int j=0;j<12000;j++){
            auto m=pool.masks[j];int h=bits(m&win);
            grades[j]=h==6?1:h==5?((m&(1ULL<<(n-1)))?2:3):h==4?4:h==3?5:0;
        }
        for(int id:ids){
            auto a=family.select(id);auto b=pool.middle(a);auto c=pool.final(b);
            if(id==1002)assert(a==pool.appFirst && b==pool.appMiddle && c==pool.appFinal);
            if((round==1001 || round==1253) && id>0 && id<=1000){
                auto copy=a;std::sort(copy.begin(),copy.end());
                assert(std::adjacent_find(copy.begin(),copy.end())==copy.end());
                int q=tailCounts[(id-1)/100];
                assert(a[159-q]<3600 && std::all_of(a.end()-q,a.end(),[](Id x){return x>=3600;}));
            }
            writeCounts(out,a,grades);writeCounts(out,b,grades);writeCounts(out,c,grades);
            for(Id i:c){out.put(i&255);out.put(i>>8);}
        }
        count++;
    }
    out.close();return count==253 && out?0:2;
}
