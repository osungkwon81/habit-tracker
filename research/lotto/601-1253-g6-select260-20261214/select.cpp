#include "frozen.hpp"
constexpr int signs=24, cases=504;
using Counts=std::array<int,signs>;
using Lines=std::array<Row,cases>;
struct Choose{
    const Deck& bank;
    const Profile& h;
    const std::vector<Mask>& history;
    Mask seed;
    Ranked ranked;
    PacketRanks packets;
    Counts scores[L]{};
    Order order[signs];
    Row t3;
    std::array<int,E> block{};
    std::array<int,L> randomOrder{};
    std::array<int,L> shapeBin{};
    int salt[L]{};
    Lines lines{};
    int next=0,lastUse[L]{},batch[E]{},counter=0;
    Choose(const Deck& v,const Profile& prior,const std::vector<Mask>& hist,Mask s):bank(v),h(prior),history(hist),seed(s),
        ranked(v,Source{s,0},prior),packets(ranked){
        packets.order(block.data(),packets.total,E);
        for(int j=0;j<N;j++)t3[j]=10*block[j/10]+j%10;
        Random r{s^0x5532363047524336ull};
        std::iota(randomOrder.begin(),randomOrder.end(),0);
        for(int i=0;i<L;i++)std::swap(randomOrder[i],randomOrder[i+r.roll(L-i)]);
        for(int i=0;i<L;i++)salt[randomOrder[i]]=i;
        calculate();
        for(int k=0;k<signs;k++){
            auto& a=order[k];
            std::iota(a.begin(),a.end(),0);
            std::sort(a.begin(),a.end(),[&](int x,int y){
                return scores[x][k]==scores[y][k]?salt[x]<salt[y]:scores[x][k]>scores[y][k];
            });
        }
    }
    static int tri(int a,int b,int c){return a+choose[b][2]+choose[c][3];}
    template<typename Fn> static inline void triplesOf(Mask x,Fn op){
        for(;x;x&=x-1)for(Mask y=x&(x-1);y;y&=y-1)for(Mask z=y&(y-1);z;z&=z-1)
            op(tri(firstBit(x),firstBit(y),firstBit(z)));
    }
    void calculate(){
        int past[14190]{},pop[14190]{},conditional[45]{},follow[45]{},neighbor[45]{},iflast[45]{};
        int freq[650]{},lag[45]{};
        for(int t=0;t<312;t++){
            int pos=int(history.size())-1-t;
            Mask g=history[pos];
            triplesOf(g,[&](int k){++past[k];});
            if(t==0)continue;
            int overlap=bits(g&h.last);
            int similarity=overlap*overlap;
            int comp=bits(g&h.hot)+bits(g&h.delayed);
            int n=bits(h.last&h.hot)+bits(h.last&h.delayed);
            for(Mask f=history[pos+1];f;f&=f-1){
                int b=firstBit(f);
                follow[b]+=similarity;
                conditional[b]+=(comp==n);
                iflast[b]+=overlap>0?3:-2;
            }
        }
        for(int i=0;i<45;i++){
            lag[i]=std::abs(std::min(h.gap[i],30)-7);
            neighbor[i]=(i?h.c16[i-1]:0)+(i<44?h.c16[i+1]:0);
        }
        for(Mask g:bank)triplesOf(g,[&](int k){++pop[k];});
        for(int i=0;i<L;i++){
            Mask g=bank[i];
            const auto& f=ranked.f[i];auto& s=scores[i];
            s[0]=f.total;s[1]=f.data;s[2]=f.shape;s[3]=f.spread;s[4]=f.delay;s[5]=f.opposite;
            int sum=0,odd=0;
            for(Mask u=g;u;u&=u-1){
                int b=firstBit(u);sum+=b+1;odd+=(b+1)&1;
                s[6]+=h.c16[b];s[7]+=h.c156[b];s[8]-=h.heat[b];
                s[9]-=lag[b];s[14]+=follow[b];s[15]+=iflast[b];
                s[16]+=conditional[b];s[17]+=neighbor[b];s[18]+=h.c16[b]*13-h.c52[b]*4;
                for(Mask q=u&(u-1);q;q&=q-1){
                    int a=firstBit(q);
                    s[10]+=h.pairs156[b][a];
                    s[19]+=156*h.pairs156[b][a]-h.c156[b]*h.c156[a];
                }
            }
            s[11]=-s[10];
            triplesOf(g,[&](int k){s[12]+=past[k];s[20]-=pop[k];});
            s[13]=-s[12];
            int bin=(sum/9)*14+odd*2+int(bool(h.last&g));
            ++freq[bin];shapeBin[i]=bin;s[21]=-f.shape;
            s[22]=-std::abs(bits(g&h.hot)-2)-std::abs(bits(g&h.cold)-2)-std::abs(bits(g&h.delayed)-2);
        }
        for(int i=0;i<L;i++)scores[i][23]=-freq[shapeBin[i]];
    }
    struct Fill{
        Choose& z;Row cur{};int n=0;
        explicit Fill(Choose& x):z(x){++z.counter;}
        void take(int i){if(n<N && z.lastUse[i]!=z.counter){z.lastUse[i]=z.counter;cur[n++]=i;}}
        void packet(int b){for(int i=0;i<10;i++)take(10*b+i);}
        void save(){assert(n==N && z.next<cases);z.lines[z.next++]=cur;}
    };
    void singles(int k){
        auto& a=order[k];
        for(int m=0;m<12;m++){
            Fill f(*this);
            Random r{seed^(0x53454c4341534500ull+m)};
            if(m==0){
                for(int i=0;i<N;i++)f.take(a[i]);
            }else if(m==1){
                for(int i=0;f.n<N;i++){
                    int b=a[i]/10;if(batch[b]!=counter){batch[b]=counter;f.take(a[i]);}
                }
            }else if(m==2 || m==3){
                int cap=m==2?1560:L;
                for(int i=0;i<N;i++){int l=i*cap/N,u=(i+1)*cap/N;f.take(a[l+r.roll(u-l)]);}
            }else if(m==4){
                int cap[7]={18,57,83,66,28,7,1};
                for(int i:a){
                    int u=bits(bank[i]&h.hot);if(cap[u]){--cap[u];f.take(i);}
                    if(f.n==N)break;
                }
            }else if(m==5){
                int seen[650]{};
                for(int i:a){if(seen[shapeBin[i]]++<3)f.take(i);if(f.n==N)break;}
            }else if(m==6){
                for(int i=0;i<130;i++)f.take(a[i]);
                for(int i=0;i<130;i++)f.take(a[L-1-i]);
            }else if(m==7){
                for(int i=0;i<100;i++)f.take(a[i]);
                for(int i=0;i<160;i++){
                    int l=100+i*(L-100)/160,u=100+(i+1)*(L-100)/160;
                    f.take(a[l+r.roll(u-l)]);
                }
            }else{
                int retain=std::array<int,4>{80,150,210,240}[m-8];
                for(int i=0;i<retain;i++)f.take(t3[i]);
            }
            for(int i=0;f.n<N;i++)f.take(a[i]);
            f.save();
        }
    }
    void whole(int k){
        int sum[E]{},low[E],high[E];
        for(int b=0;b<E;b++){
            int small=INT_MAX,big=INT_MIN;
            for(int j=b*10;j<b*10+10;j++){
                int s=scores[j][k];small=std::min(small,s);big=std::max(big,s);sum[b]+=s;
            }
            low[b]=sum[b]+10*small;high[b]=sum[b]+10*big;
        }
        int idx[E];
        for(int m=0;m<6;m++){
            Fill f(*this);
            packets.order(idx,m==1?low:m==2?high:sum,E);
            if(m<=2){for(int i=0;i<26;i++)f.packet(idx[i]);}
            if(m==3){
                for(int j=0;j<13;j++){f.packet(idx[j]);f.packet(idx[E-1-j]);}
            }
            if(m==4){
                for(int j=0;j<18;j++)f.packet(block[j]);
                for(int j=0;f.n<N;j++)f.packet(idx[j]);
            }
            if(m==5){
                int freq[45]{};bool chosen[E]{};
                for(int j=0;j<26;j++){
                    int best=-1,minimum=INT_MAX;
                    for(int u=0;u<160;u++){
                        int b=idx[u];if(chosen[b])continue;
                        int val=u;
                        for(Mask q=packets.repeated[b];q;q&=q-1)val+=11*freq[firstBit(q)];
                        if(val<minimum){best=b;minimum=val;}
                    }
                    chosen[best]=true;f.packet(best);
                    for(Mask q=packets.repeated[best];q;q&=q-1)++freq[firstBit(q)];
                }
            }
            f.save();
        }
    }

    void diversify(int k){
        auto& a=order[k];
        for(int m=0;m<4;m++){
            Fill f(*this);int balls[45]{},edges[45][45]{},threes[14190]{};
            int cap=(m==0 || m==2)?2080:L;
            for(int j=0;j<N;j++){
                int l=cap*j/N,u=cap*(j+1)/N,idx=-1,mincost=INT_MAX;
                for(int y=l;y<u;y++){
                    int i=a[y],c=y-l;
                    for(Mask q=bank[i];q;q&=q-1){
                        int b=firstBit(q);c+=balls[b]*(m==0?10:2);
                        if(m)for(Mask r=q&(q-1);r;r&=r-1)c+=edges[b][firstBit(r)]*9;
                    }
                    if(m>=2)triplesOf(bank[i],[&](int t){c+=100*threes[t];});
                    if(c<mincost){idx=i;mincost=c;}
                }
                f.take(idx);
                for(Mask q=bank[idx];q;q&=q-1){
                    int b=firstBit(q);++balls[b];
                    for(Mask r=q&(q-1);r;r&=r-1)++edges[b][firstBit(r)];
                }
                triplesOf(bank[idx],[&](int t){++threes[t];});
            }
            f.save();
        }
    }
    void build(){
        lines[next++]=t3;
        std::copy_n(randomOrder.begin(),N,lines[next++].begin());
        for(int k=0;k<signs;k++)singles(k);
        for(int k:{23,1,2,3,4,5,8,10,12,14,18,20})whole(k);
        for(int k:{0,1,2,3,5,7,10,13,14,19,20,23})diversify(k);
        assert(next==410);
        for(int j=0;j<2;j++)for(int t=0;t<47;t++){
            Fill f(*this);int l=L*t/47;
            for(int i=0;i<N;i++)f.take((j?randomOrder:order[0])[(l+i)%L]);
            f.save();
        }
        assert(next==cases);
    }
};
struct Entry{
    uint16_t idx[N],picks[10];
    int fair;
};
static_assert(sizeof(Entry)==544);
Entry compress(const Deck& d,const Row& row,Mask seed,int* used,int mark){
    Input src{};src.seed=seed;
    Entry out;
    for(int j=0;j<N;j++){
        int i=row[j];assert(i>=0 && i<L && used[i]!=mark);used[i]=mark;
        out.idx[j]=i;src.game[j]=d[i];
    }
    auto engine=std::make_unique<Engine>(src);
    Ten empty{};
    auto first=engine->greedy(0,1500,empty);
    auto chosen=engine->replace(engine->greedy(0,0,first,3),0,0,3,6);
    bool seen[N]{};
    for(int i=0;i<10;i++){
        int v=chosen[i];assert(v>=0 && v<N && !seen[v]);seen[v]=true;
        assert(i>=3 || v==first[i]);out.picks[i]=v;
    }
    out.fair=countUnion(engine->masks(chosen));
    return out;
}
int main(int argc,char** argv){
    if(argc!=6)return 2;
    tables();std::ios::sync_with_stdio(false);
    std::ifstream stream(argv[1]),banks(argv[2],std::ios::binary);
    int p=std::stoi(argv[3]),a=std::stoi(argv[4]),b=std::stoi(argv[5]);
    std::vector<Mask> hist;
    for(int r=a;r<=b;r++){
        while(int(hist.size())<r-1){
            int no,n;stream>>no;assert(no==int(hist.size())+1);
            Mask g=0;for(int i=0;i<6;i++){stream>>n;g|=ball(n-1);}
            stream>>n;assert(stream && bits(g)==6);hist.push_back(g);
        }
        Deck bank;banks.read((char*)bank.data(),sizeof(bank));assert(banks);
        Profile h(hist);
        Mask seed=(0x145B2ull+1000003ull*r)^(0x42414C3230313400ull+p-1);
        auto rule=std::make_unique<Choose>(bank,h,hist,seed);
        rule->build();
        int used[L]{};
        for(int t=0;t<cases;t++){
            auto z=compress(bank,rule->lines[t],seed,used,t+1);
            std::cout.write((char*)&z,sizeof(z));
        }
    }
    assert(banks.peek()==EOF);
    std::cout.flush();return std::cout?0:4;
}
