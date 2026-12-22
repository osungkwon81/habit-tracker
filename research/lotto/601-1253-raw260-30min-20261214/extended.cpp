constexpr int E=1200;
struct Load {
    int singles[45]{},duos[45][45]{},trios[45][45][45]{};
    template<bool update> int value(Mask x,bool triples){
        int a[6],i=0;
        for(Mask m=x;m;m&=m-1)a[i++]=firstBit(m);
        int total=0;
        for(int b=0;b<6;b++){
            int v=a[b];
            if constexpr(update)++singles[v];else total+=singles[v];
            for(int c=0;c<b;c++){
                int w=a[c];
                if constexpr(update)++duos[w][v];else total+=8*duos[w][v];
                if(triples)for(int k=0;k<c;k++){
                    int& count=trios[a[k]][w][v];
                    if constexpr(update)++count;else total+=32*count;
                }
            }
        }
        return total;
    }
};
bool present(const Unique& seen,Mask x){
    int j=(x*0x9e3779b97f4a7c15ull)>>49;
    while(seen.table[j] && seen.table[j]!=x)j=(j+1)&32767;
    return seen.table[j]==x;
}
template<class T>void shufflePart(T* x,int n,Random& rng){
    for(int i=1;i<n;i++)std::swap(x[i],x[rng.roll(i+1)]);
}
Set packet(Random& rng,Mask special){
    int a[45];
    if(special){
        int a1=0,b=15;
        for(int i=0;i<45;i++)a[(special&ball(i))?a1++:b++]=i;
        assert(a1==15 && b==45);
        shufflePart(a,15,rng);shufflePart(a+15,30,rng);
    }else{
        std::iota(a,a+45,0);shufflePart(a,45,rng);
    }
    Set out{};int pos=0;
    for(int i=0;i<6;i++)for(int j=0;j<i;j++){
        Mask x=ball(a[pos++]);out[i]|=x;out[j]|=x;
    }
    for(int j=0;j<6;j++)out[j]|=ball(a[pos++]);
    for(int j=6;j<10;j++)for(int i=0;i<6;i++)out[j]|=ball(a[pos++]);
    assert(pos==45);
    shufflePart(out.data(),10,rng);
    return out;
}
void newRaw(Deck& pool,int id,const Source& src,const Profile& stats){
    Unique seen;auto load=std::make_unique<Load>();
    Random rng{src.seed^0x74696d65646c3530ull};
    if(id==3){
        for(Mask& m:pool){
            int best=INT_MAX;
            for(int trial=0;trial<8;trial++){
                Mask v;do{v=uniform(rng);}while(present(seen,v));
                int score=load->value<false>(v,true);if(score<best){m=v;best=score;}
            }
            assert(seen.add(m));load->value<true>(m,true);
        }return;
    }
    const int tries=id==5?5:id==6?8:1;
    for(int block=0;block<E;block++){
        Mask spec=id==7?std::array<Mask,4>{src.focus,stats.hot,stats.delayed,0}[block%4]:0;
        int best=INT_MAX;
        Set winner{};
        for(int t=0;t<tries;){
            Set tmp=packet(rng,spec);
            if(std::any_of(tmp.begin(),tmp.end(),[&](Mask m){return present(seen,m);}))continue;
            ++t;int cost=0;
            if(tries>1)for(Mask m:tmp)cost+=load->value<false>(m,id==6);
            if(cost<best){winner=tmp;best=cost;}
        }
        Mask all=0;
        for(int i=0;i<10;i++){
            Mask m=winner[i];all|=m;
            assert(seen.add(m));
            pool[10*block+i]=m;
            if(tries>1)load->value<true>(m,id==6);
        }
        assert(all==full);
    }
}
Row make260(const Ranked& f,int id,int method){
    Row v{};int n=0;
    Random rng{f.seed^0x73656c6563743236ull};
    if(method==0){
        int oneBall[45]{},repeat[45][45]{};
        for(int level=0;level<13;level++){
            int l=L*level/13,r=L*(level+1)/13;
            for(int p=0;p<20;p++){
                int win=-1,rank=INT_MAX;
                for(int j=l+p*(r-l)/20;j<l+(p+1)*(r-l)/20;j++){
                    int k=f.ix[j],penalty=0;
                    for(Mask x=f.f[k].mask;x;x&=x-1){
                        penalty+=oneBall[firstBit(x)];
                        for(Mask y=x&(x-1);y;y&=y-1)penalty+=12*repeat[firstBit(x)][firstBit(y)];
                    }
                    if(penalty<rank){rank=penalty;win=k;}
                }
                v[n++]=win;
                for(Mask x=f.f[win].mask;x;x&=x-1){
                    ++oneBall[firstBit(x)];
                    for(Mask y=x&(x-1);y;y&=y-1)++repeat[firstBit(x)][firstBit(y)];
                }
            }
        }
    }else if(method==1){
        for(int k=0;k<100;k++)v[n++]=f.ix[k];
        for(int k=0;k<100;k++)v[n++]=f.ix[100+k*15+rng.roll(15)];
        for(int k=0;k<60;k++){
            int l=1600+k*10400/60,h=1600+(k+1)*10400/60;
            v[n++]=f.ix[l+rng.roll(h-l)];
        }
    }else if(id>=4){
        std::array<int,E> idx;std::iota(idx.begin(),idx.end(),0);
        if(method==2)shufflePart(idx.data(),E,rng);
        else{
            int points[E]{};
            for(int k=0;k<L;k++)points[k/10]+=f.f[k].total;
            std::partial_sort(idx.begin(),idx.begin()+26,idx.end(),[&](int a,int b){
                return points[a]==points[b]?a<b:points[a]>points[b];
            });
        }
        for(int j=0;j<26;j++)for(int k=0;k<10;k++)v[n++]=idx[j]*10+k;
    }else{
        Order sorted=f.ix;
        if(method==2)shufflePart(sorted.data(),L,rng);
        bool used[L]{};
        for(int b=0;b<26;b++){
            Mask all=0,again=0;
            for(int i=0;i<10;i++){
                int win=-1,pen=INT_MAX;
                for(int j=0;j<(method==2?1500:900);j++){
                    int ix=sorted[j];if(used[ix])continue;
                    Mask g=f.f[ix].mask;
                    int cost=bits(g&all)*2000+bits(g&again)*6000+j;
                    if(cost>=pen)continue;
                    for(int k=0;k<i;k++)cost+=std::max(0,bits(g&f.f[v[n-1-k]].mask)-1)*8500;
                    if(cost<pen){pen=cost;win=ix;if(cost==j)break;}
                }
                assert(win>=0);v[n++]=win;used[win]=true;
                Mask g=f.f[win].mask;again|=all&g;all|=g;
            }
        }
    }
    assert(n==260);
    Row y=v;std::sort(y.begin(),y.end());
    assert(y.front()>=0 && y.back()<L && std::adjacent_find(y.begin(),y.end())==y.end());
    return v;
}
constexpr int areaK6=10*194130-30*400-15*3700+20*64-15;
struct Outcome {uint16_t index[260];int q,area;};
static_assert(sizeof(Outcome)==528);
int main(int argc,char** argv){
    if(argc!=7)return 3;
    tables();
    std::string root=std::string(argv[1])+"/",panel=argv[2],tag=argv[5],oldtag=argv[6];
    int a=std::stoi(argv[3]),b=std::stoi(argv[4]);
    std::ifstream hist(root+"draws.tsv"),cached(root+oldtag+"-"+panel+".raw",std::ios::binary);
    if(oldtag!="-")assert(cached);
    std::ofstream varianceFile;
    if(panel=="2"){
        varianceFile.open(root+tag+".hist",std::ios::binary);
        for(int k=1;k<=5;k++)variance::counts[k].resize(choose[45][k]);
    }
    std::array<std::ofstream,32> sink;
    for(int i=0;i<32;i++){
        sink[i].open(root+tag+"x"+std::to_string(i)+"-"+panel+".in",std::ios::binary);
        assert(sink[i]);
    }
    std::vector<Mask> past;
    for(int r=a;r<=b;r++){
        while((int)past.size()<r-1){
            int j,v;hist>>j;assert(int(past.size())+1==j);
            Mask g=0;for(int i=0;i<6;i++){hist>>v;g|=ball(v-1);}
            hist>>v;assert(hist && bits(g)==6);past.push_back(g);
        }
        auto src=std::make_unique<Source>(root+panel+"-"+std::to_string(r)+".bin");
        Profile h(past);
        for(int id=0;id<8;id++){
            Deck d;
            if(id<=2){
                int k=std::array<int,3>{0,4,15}[id];
                if(oldtag=="-")populate(d,k,*src,h,past);
                else{
                    auto offset=(std::streamoff(r-a)*16+k)*(96000+560*8);
                    cached.seekg(offset);cached.read((char*)d.data(),sizeof(d));assert(cached);
                }
                if(id==0)assert(d==src->raw);
            }else newRaw(d,id,*src,h);
            auto ranked=std::make_unique<Ranked>(d,*src,h);
            if(panel=="2"){
                auto histogram=variance::solve(d);
                varianceFile.write((char*)histogram.data(),sizeof(histogram));assert(varianceFile);
            }
            std::cout.write((char*)d.data(),sizeof(d));
            for(int method=0;method<4;method++){
                Row ix=make260(*ranked,id,method);
                Outcome rec{};std::copy_n(ix.begin(),260,rec.index);rec.q=-1;
                ToDeep in{};in.seed=src->seed;int pts[26]{};
                for(int i=0;i<260;i++){
                    auto& v=ranked->f[ix[i]];
                    in.g[i]=v.mask;pts[i/10]+=v.total;
                    in.score[i][0]=v.total/1000.;in.score[i][1]=v.data/10.;
                    in.score[i][2]=v.shape/10.;in.score[i][3]=v.spread/10.;
                }
                if(method>=2)for(int j=0;j<26;j++){
                    Set pack;std::copy_n(in.g+j*10,10,pack.begin());
                    int score=id>=4?areaK6:countUnion(pack);
                    if(id>=4 && j==0)assert(countUnion(pack)==areaK6);
                    if(rec.q<0 || score>rec.area || (score==rec.area && pts[j]>pts[rec.q])){
                        rec.area=score;rec.q=j;
                    }
                }
                sink[4*id+method].write((char*)&in,sizeof(in));
                std::cout.write((char*)&rec,sizeof(rec));
            }
        }
    }
    for(auto& s:sink){s.close();assert(s);}
    std::cout.flush();return std::cout?0:5;
}
