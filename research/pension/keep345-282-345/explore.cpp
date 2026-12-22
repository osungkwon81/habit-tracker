#include "engine.hpp"
constexpr int cap=24,buckets=10*9*2*4;
struct Entry{Rule x;int score;uint64_t key;};
struct Pool{
    vector<Entry> elite;
    int floor=-1;
    void submit(const Rule& x,int score,int width){
        if(score<floor)return;
        uint64_t key=0;
        for(int g=0;g<groups[x.layout];g++)for(int p=0;p<width;p++)
            key=mix(key+x.choice[g*3+p]+1);
        auto better=[](const Entry& a,const Entry& b){return a.score!=b.score?a.score>b.score:a.key>b.key;};
        Entry e{x,score,key};
        if(elite.size()==cap&&!better(e,elite.back()))return;
        auto it=lower_bound(elite.begin(),elite.end(),e,better);
        if(it!=elite.end()&&it->key==key)return;
        elite.insert(it,e);
        if(elite.size()>cap)elite.pop_back();
        if(elite.size()==cap)floor=elite.back().score;
    }
};
struct Search:Arm{
    Pool pool[buckets];
    mt19937 rng;
    void begin(int n){init(n,true);rng.seed(uint32_t(mix(seed+length)));}
    int draw(int limit){return rng()%limit;}
    int grade(int i,const Rule& x)const{
        auto& t=slots[i];assert(t.r<=282);
        auto v=x.choice+3*t.group(x.layout);
        for(int j=0;j<missing;j++)
            if(choices[i][j][v[j]]!=digit(history[t.r],length+j))return length+j;
        return 6;
    }
    void trial(int b){
        int layout=b%10,mode=b/10%9,aux=b/90%2,metric=b/180;
        Pool& pack=pool[b];
        Rule x;
        x.layout=layout;x.family=40+metric*2+aux;
        int size=groups[layout];
        auto copy=[&](){return pack.elite[draw(pack.elite.size())].x;};
        if(pack.elite.size()<cap||draw(4)==0){
            for(int g=0;g<size;g++)for(int p=0;p<missing;p++)x.choice[3*g+p]=draw(M);
        }else{
            x=copy();Rule y=copy();
            int steps=1+draw(size*missing);
            for(int i=0;i<steps;i++){
                int j=draw(size)*3+draw(missing);
                switch(draw(5)){
                    case 0:x.choice[j]=y.choice[j];break;
                    case 1:x.choice[j]=x.choice[j]/V*V+draw(V);break;
                    case 2:x.choice[j]=x.choice[j]/(W*V)*W*V+draw(W)*V+x.choice[j]%V;break;
                    default:x.choice[j]=draw(M);
                }
            }
        }
        int weighted=0,support=0;
        auto weight=[mode](int i){return !mode?1:mode<=4?int(i!=mode-1):1+2*int(i==mode-5);};
        for(int i:eligible){
            int level=grade(i,x);
            int v=metric==0?points[level]:metric==1?20*(level==6)+level-length:
                metric==2?(level>length)*6+level-length:points[level]*(1+(i%4<2));
            weighted+=v*weight(i/252);
        }
        if(aux){
            for(int block=0;block<4;block++){
                int w=weight(block);
                if(!w)continue;
                for(int j=0;j<63;j++){
                    int level=grade(NUM+63*block+j,x);
                    support+=(points[level]-points[length])*w;
                }
            }
        }
        pack.submit(x,weighted*32+support,missing);
    }
    void save(){
        ofstream out(file("learned")+".lst");
        int id=length*10000000+8000000;
        for(auto& p:pool)for(auto& e:p.elite){e.x.id=++id;e.x.write(out);}
        out.close();assert(out);cout<<length<<" "<<id%1000000<<"\n";
    }
};
int main(int argc,char** argv){
    assert(argc==2);const auto stop=stoll(argv[1]);assert(stop>time(nullptr));
    Search ar[3];for(int i=0;i<3;i++)ar[i].begin(3+i);
    ofstream log("progress.csv");log<<"utc_epoch,trials_per_arm\n"<<time(nullptr)<<",0"<<endl;
    int64_t count=0,next=time(nullptr)+20;
    do{
        for(int pass=0;pass<4;pass++)for(int b=0;b<buckets;b++)for(auto& a:ar)a.trial(b);
        count+=4*buckets;
        if(time(nullptr)>=next){log<<time(nullptr)<<","<<count<<endl;next=time(nullptr)+20;}
    }while(time(nullptr)<stop);
    log<<time(nullptr)<<","<<count<<endl;
    cout<<"Per arm "<<count<<" trials\n";
    for(auto& a:ar)a.save();
}
