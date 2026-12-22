constexpr int variants=27;
struct GuardRecord{
    int32_t fair[variants];
    uint16_t picks[variants][10];
    uint16_t kept[variants];
    uint16_t pad[3];
};
static_assert(sizeof(GuardRecord)==708);
GuardRecord mix(const Input& src){
    auto e=std::make_unique<Engine>(src);
    Ten pick[variants]{},empty{};
    auto from=[&](int w,int k){
        auto first=e->greedy(0,w,empty);
        return e->replace(e->greedy(0,0,first,k),0,0,k,6);
    };
    auto initial=e->greedy(0,3000,empty);
    for(int k=0;k<=10;k++)pick[k]=e->replace(e->greedy(0,0,initial,k),0,0,k,6);
    std::iota(pick[11].begin(),pick[11].end(),0);
    int n=12;
    for(int weight:{500,1500,5000,9000})for(int pin:{3,5,7})pick[n++]=from(weight,pin);
    GuardRecord result{};int score[24];
    bool saved[260]{};
    for(int j:pick[5])saved[j]=true;
    for(int i=0;i<24;i++){
        result.fair[i]=countUnion(e->masks(pick[i]));
        score[i]=e->simulated(pick[i],0);
        for(int j:pick[i])result.kept[i]+=saved[j];
    }
    assert(result.fair[11]==areaK6 && result.fair[5]<=areaK6);
    for(int k=1;k<=3;k++){
        int cutoff=result.fair[5]+((areaK6-result.fair[5])*k+3)/4;
        int winner=-1;
        auto key=[&](int t){return std::make_tuple(result.kept[t],score[t],result.fair[t]);};
        for(int i=0;i<24;i++)if(result.fair[i]>=cutoff && (winner<0 || key(i)>key(winner)))winner=i;
        assert(winner>=0);
        pick[n]=pick[winner];result.fair[n]=result.fair[winner];result.kept[n]=result.kept[winner];n++;
    }
    for(int j=0;j<variants;j++){
        std::copy_n(pick[j].begin(),10,result.picks[j]);
        std::sort(pick[j].begin(),pick[j].end());
        assert(pick[j].front()>=0 && pick[j].back()<260 && std::adjacent_find(pick[j].begin(),pick[j].end())==pick[j].end());
    }
    return result;
}
int main(int argc,char** argv){
    if(argc!=6)return 2;
    tables();
    for(int k=1;k<=5;k++)independent::counts[k].resize(choose[45][k]);
    std::ios::sync_with_stdio(false);
    std::ifstream stream(argv[1]),input(argv[2],std::ios::binary);
    int p=std::stoi(argv[3]),a=std::stoi(argv[4]),b=std::stoi(argv[5]);
    std::vector<Mask> history;
    auto metric=std::make_unique<Metric>();
    for(int r=a;r<=b;r++){
        while(int(history.size())<r-1){
            int j,v;stream>>j;assert(int(history.size())+1==j);
            Mask w=0;for(int k=0;k<6;k++){stream>>v;w|=ball(v-1);}
            stream>>v;assert(stream && bits(w)==6);history.push_back(w);
        }
        Profile h(history);Mask seed=(0x145B2ull+1000003ull*r)^(0x42414C3230313400ull+p-1);
        Source z{seed,0};
        Deck d;
        std::streamoff width=sizeof(d)+sizeof(double)+sizeof(OutputRow)*filters;
        input.seekg(std::streamoff(r-a)*types*width);
        double orig;OutputRow baseline;
        input.read((char*)d.data(),sizeof(d));input.read((char*)&orig,8);
        input.read((char*)&baseline,sizeof(baseline));assert(input);
        metric->fill(d);assert(std::abs(metric->variance()-orig)<1e-8);
        auto initial=std::make_unique<Ranked>(d,z,h);
        PacketRanks ranking(*initial);
        int ix[26];ranking.select(0,ix);
        bool frozen[E]{};Input series{};series.seed=seed;
        for(int k=0;k<26;k++){
            assert(ix[k]==baseline.block[k]);frozen[ix[k]]=true;
            for(int y=0;y<10;y++)series.game[10*k+y]=d[10*ix[k]+y];
        }
        int minimum=ranking.total[ix[25]];
        for(int pass=0;pass<3;pass++){
            double before=metric->variance();
            metric->improve<5>(d,seed^(0x47415244454e4530ull+pass),std::array<int,3>{24,72,96}[pass],false,frozen,h,minimum);
            auto sorted=std::make_unique<Ranked>(d,z,h);
            PacketRanks after(*sorted);int ix2[26];after.select(0,ix2);
            for(int k=0;k<26;k++){
                assert(ix[k]==ix2[k]);
                for(int y=0;y<10;y++)assert(series.game[10*k+y]==d[10*ix2[k]+y]);
            }
            double var=metric->variance();assert(var<=before);
            if(p==2 && r%17==0){
                auto dist=independent::solve(d);
                Money check=0;for(int k=0;k<6;k++)check+=dist[k]*(pairs[k]-pairs[0]);
                assert(check==metric->cost);
            }
            std::cout.write((const char*)d.data(),sizeof(d));std::cout.write((char*)&var,sizeof(var));
        }
        GuardRecord answer=mix(series);
        assert(std::equal(answer.picks[5],answer.picks[5]+10,baseline.picks[0]));
        assert(std::equal(answer.picks[11],answer.picks[11]+10,baseline.picks[3]));
        std::cout.write((char*)&answer,sizeof(answer));metric->clear(d);
    }
    std::cout.flush();return std::cout?0:4;
}
