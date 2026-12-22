#define INSPECT
#include "tourney.cpp"
struct Upper{
    unsigned membership[L]{};
    Picks line[M][2]{};
};
static_assert(sizeof(Upper)==49280);
struct Gate{Picks ten[48];};
void selectGate(const Input& row,const Upper& src,Gate& out){
    std::vector<ID> band[5];
    for(int i=0;i<L;i++){
        auto x=src.membership[i];bool a=x&(1<<17),b=x&(1<<24);
        if(a)band[0].push_back(i);
        if(b)band[1].push_back(i);
        if(a||b)band[2].push_back(i);
        if(a&&b)band[3].push_back(i);
        band[4].push_back(i);
    }
    assert(band[0].size()==1200&&band[1].size()==1200&&band[3].size()>=10);
    int keep[4]={1,3,6,10};
    for(int t=0;t<4;t++)for(int u=0;u<4;u++)for(int m=0;m<3;m++){
        int count=keep[u],fixed=m==2?10-count:0;
        int key=t*12+u*3+m;
        Picks &line=out.ten[key];Mask unionMask=0,doubled=0;
        RNG r{row.seed^0x555054454E4C3242ULL^Mask(t*7)};
        for(int k=0;k<10;k++){
            if(k<fixed)line[k]=row.end[k];
            else{
                const auto& pool=band[(m==2||k<count)?t:4];
                int item=-1;
                if(!m){
                    do{item=pool[r.roll(pool.size())];}while(std::find(line.begin(),line.begin()+k,item)!=line.begin()+k);
                }else{
                    int n=pool.size(),j=r.roll(n),step=0;
                    do{step=r.roll(n-1)+1;}while(std::gcd(n,step)!=1);
                    int best=100000000;
                    for(int l=0;l<std::min(72,n);l++){
                        int i=pool[j];j+=step;if(j>=n)j-=n;
                        Mask v=row.game[i];int peak=0;
                        for(int p=0;p<k;p++)peak=std::max(peak,bits(v&row.game[line[p]]));
                        if(peak==6)continue;
                        int value=1000*std::max(0,peak-1)+8*bits(doubled&v)+bits(unionMask&v);
                        if(value<best){best=value;item=i;}
                    }
                }
                assert(item>=0);line[k]=item;
            }
            Mask g=row.game[line[k]];doubled|=g&unionMask;unionMask|=g;
        }
    }
}
int main(int argc,char**argv){
    assert(argc==4);
    std::ifstream raw(argv[1],std::ios::binary),input(argv[2],std::ios::binary);
    std::ofstream out(argv[3],std::ios::binary);
    Upper u;Input x;
    while(raw.read((char*)&x,inputSize)){
        assert(input.read((char*)&u,sizeof(u)));
        Gate result{};selectGate(x,u,result);
        out.write((char*)&result,sizeof(result));
    }
    assert(input.peek()==EOF);out.close();assert(out);return 0;
}
