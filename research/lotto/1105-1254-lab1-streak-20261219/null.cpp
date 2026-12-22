#define REPLAY_ONLY
#include "evaluate.cpp"
struct Menu{
   array<U,20> anchor;
   U seed;
   vector<Game> games;
};
struct Train{
   long long a=0,j=0;
   int stats[3][3]{};
};
struct Q {array<int,3> v{};};
int main(int argc,char**argv){
 assert(argc==5);ios::sync_with_stdio(false);cin.tie(nullptr);
 int start=stoi(argv[1]),stop=stoi(argv[2]),atoms=stoi(argv[3]),n=stoi(argv[4]);
 vector<Choice> rules;
 ifstream policy("cases/policies.txt");Choice r;
 while(policy>>r.first>>r.then>>r.gate)rules.push_back(r);
 assert(rules.size()==n);
 ifstream seed("state/sourceSeeds",ios::binary),fixed("state/anchors",ios::binary);
 vector<Menu> data(71*150);
 for(int h=0;h<71;h++){
    string k=to_string(2101+h);
    ifstream bank("work/united/"+k+".bin",ios::binary),index("cases/"+k+".ix",ios::binary);
    for(int t=0;t<150;t++){
       auto& m=data[h*150+t];take(fixed,m.anchor);take(seed,m.seed);
       Cards cards;Basis b;take(bank,b);take(bank,cards);assert(b.count==12000);
       m.games.resize(atoms);
       for(auto& row:m.games){unsigned char v;take(index,v);row=cards[v];}
    }
 }
 for(int trial=start;trial<stop;trial++){
    array<array<U,2>,150> y{};
    if(trial<0){
       ifstream f("state/train",ios::binary);assert(f.read((char*)&y,100*16));
    }else{
       Rng rng{0x15A8DD2FA028A230ULL^U(trial+1)*0xBA9EC14DE26BF435ULL};
       for(auto& row:y){row[0]=rng.draw();do{row[1]=1ULL<<rng.roll(45);}while(row[0]&row[1]);}
    }
    vector<Train> result(n);vector<Past> prev(n*71);
    auto outcome=[&](const Menu& m,int t,vector<int>& grades){
        auto [win,bonus]=y[t];
        for(int j=0;j<m.games.size();j++){
           int high=0;for(auto card:m.games[j].g)high=max(high,rankHit(card,win,bonus));
           grades[j]=high;
        }
        for(auto card:m.anchor)if(bits(card&win)>=3)return true;
        return false;
    };
    vector<int> grades(atoms);
    for(int h=0;h<71;h++){
       Past* past=prev.data()+h*n;
       for(int t=0;t<100;t++){
          auto& m=data[h*150+t];bool fixedWin=outcome(m,t,grades);
          for(int j=0;j<n;j++){
             auto& st=past[j];auto& p=rules[j];
             int code=st.use(p.gate,m.seed)?p.then:p.first;
             auto& row=result[j];auto score=m.games[code].v;
             row.a+=score.a;row.j+=score.j;
             int x=grades[code],i=t/50+1;
             row.stats[0][0]+=st.grade&&x;
             row.stats[0][1]+=x>=2;
             row.stats[0][2]+=st.grade&&x>st.grade;
             row.stats[i][0]+=t%50!=0&&st.grade&&x;
             row.stats[i][1]+=x>=2;
             row.stats[i][2]+=t%50!=0&&st.grade&&x>st.grade;
             st.advance(x,fixedWin);
          }
       }
    }
    int best=-1,positive=0,held=0,success=0;
    tuple<double,double,double,long long,int> highest;
    double f=.2255,g=113500./ALL,h3=2350./ALL,h2=70./ALL,h1=10./ALL;
    double prob[]={f*f,g,(f-g)*g+(g-h3)*h3+(h3-h2)*h2+(h2-h1)*h1};
    for(int j=0;j<n;j++){
        Train& a=result[j];double lo=1e5,half=1e5,sum=0;
        for(int s=0;s<3;s++)for(int m=0;m<3;m++){
            double q=(a.stats[s][m]/71.-result[0].stats[s][m]/71.)/sqrt(((s?50:100)-(m!=1))*prob[m]);
            if(!s){lo=min(lo,q);sum+=q;}else half=min(half,q);
        }
        positive+=lo>0;
        if(a.a<result[0].a||a.j<result[0].j)continue;
        held++;success+=lo>0;
        if(!j)continue;
        auto rank=make_tuple(lo,half,sum,a.j,-j);
        if(best==-1||rank>highest){best=j;highest=rank;}
    }
    assert(best>=1);
    Q later[2];int hits[2]{};
    if(trial>=0){
       for(int h=0;h<71;h++){
          Past s[]={prev[h*n],prev[h*n+best]};
          for(int t=100;t<150;t++){
             auto& m=data[h*150+t];bool fixedWin=outcome(m,t,grades);
             for(int j=0;j<2;j++){
                auto& p=rules[j?best:0];auto& st=s[j];
                int g0=grades[st.use(p.gate,m.seed)?p.then:p.first];
                later[j].v[0]+=t>100&&st.grade&&g0;
                later[j].v[1]+=g0>=2;
                later[j].v[2]+=t>100&&st.grade&&g0>st.grade;
                hits[j]+=g0>0;st.advance(g0,fixedWin);
             }
          }
       }
    }
    cout<<trial<<" "<<best<<" "<<positive<<" "<<held<<" "<<success;
    for(int j:{0,best})for(int m=0;m<3;m++)cout<<" "<<result[j].stats[0][m];
    for(int j:{0,1})for(int m=0;m<3;m++)cout<<" "<<later[j].v[m];
    cout<<" "<<hits[0]<<" "<<hits[1]<<endl;
 }
}
