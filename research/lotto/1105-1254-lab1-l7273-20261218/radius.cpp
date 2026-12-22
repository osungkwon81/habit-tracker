#include "increment.hpp"
// Exact common coverage of three six-number games, by their Venn cell sizes.
int common3[7][7][7][7];
int compute(const array<int,8>& cell,int idx,int rest,int a,int b,int c){
    if(!idx)return (a>=3&&b>=3&&c>=3)?C[cell[0]][rest]:0;
    if(min({a,b,c})+rest<3)return 0;
    int sum=0;
    for(int i=0;i<=min(cell[idx],rest);i++)
        sum+=C[cell[idx]][i]*compute(cell,idx-1,rest-i,a+(idx&1?i:0),b+(idx&2?i:0),c+(idx&4?i:0));
    return sum;
}
void init3(){
    for(int x=0;x<=6;x++)for(int y=0;y<=6;y++)for(int z=0;z<=6;z++)for(int h=0;h<=min({x,y,z});h++){
        array<int,8> cell={27+x+y+z-h,6-x-y+h,6-x-z+h,x-h,6-y-z+h,y-h,z-h,h};
        if(*min_element(cell.begin(),cell.end())<0)continue;
        common3[x][y][z][h]=compute(cell,7,6,0,0,0);
    }
    assert(common3[6][6][6][6]==SINGLE&&common3[1][1][1][0]==64);
    for(int x=0;x<=6;x++)assert(common3[x][6][x][x]==cost[x]);
}
struct Full{
    Scope& s;map<Ten,Score> passed;
    int checked=0,self=0,omitted=0,exact=0,kept=0;
    Full(Scope& source):s(source){}
    void explore(Ten t,int root){
        Ten model=s.ref.g[root];auto& ref=s.ref;
        int counts[5]{};
        for(int i=0;i<10;i++){
            Avoid q;q.attach(s.pl.row.anchor);
            array<U,29> list;
            copy(s.pl.row.anchor.begin(),s.pl.row.anchor.end(),list.begin());
            for(int j=0,n=20;j<10;j++)if(i!=j){list[n++]=model[j];q.add(model[j]);}
            U bad[45]{};
            for(int j=20;j<29;j++)for(U y=list[j];y;y&=y-1)bad[low(y)]|=list[j];
            int base=ref.v[root].j-q.gain(model[i]);
            int pc[29][29];U shared[29][29];
            for(int j=0;j<29;j++)for(int k=0;k<j;k++){
                shared[j][k]=list[j]&list[k];
                pc[j][k]=bits(shared[j][k]);
            }
            t=model;
            for(U m:s.bank){
                if(m==model[i])continue;
                U ball=m;
                while(ball){U b=bad[low(ball)];ball&=ball-1;if(b&ball)break;}
                if(ball)continue;
                checked++;
                t[i]=m;
                int area=linearArea(t);
                if(area<ref.v[1].a)continue;
                self++;
                int upper=base+SINGLE,c[29];
                for(int j=0;j<29;j++){c[j]=bits(list[j]&m);upper-=cost[c[j]];}
                // Truncating inclusion and exclusion here gives an upper bound.
                if(upper<ref.v[1].j){
                    for(int j=0;j<29;j++){
                        for(int k=0;k<j;k++){
                            if(c[j]+c[k]+pc[j][k]<3)continue;
                            int h=bits(m&shared[j][k]);
                            upper+=common3[c[j]][c[k]][pc[j][k]][h];
                        }
                        if(upper>=ref.v[1].j)break;
                    }
                }
                if(upper<ref.v[1].j){
                    if(omitted%4096==0)assert(base+q.gain(m)<=upper);
                    omitted++;continue;
                }
                int value=base+q.gain(m);exact++;
                if(value<ref.v[1].j)continue;
                kept++;
                auto key=sortKey(t);
                if(passed.count(key))assert(passed[key].j==value&&passed[key].a==area);
                passed[key]={area,value};
            }
        }
    }
    void emitResult(ostream& dst,ostream& diag,int round,int seed){
        set<Ten> start;
        for(int i:{1,2,0}){
            if(start.insert(sortKey(s.ref.g[i])).second)explore(s.ref.g[i],i);
        }
        vector<Game> z;for(auto& [m,v]:passed)z.push_back({m,v});
        set<Ten> used;int n=0,strict=0,direct=0,best=0,bestA=0;
        for(auto& g:z){
            if(retain(g.g,s.ref.g[1])<9)continue;
            direct++;
            if(g.v.a>s.ref.v[1].a&&g.v.j>s.ref.v[1].j)strict++;
            best=max(best,g.v.j-s.ref.v[1].j);bestA=max(bestA,g.v.a-s.ref.v[1].a);
        }
        diag<<round+1105<<' '<<start.size()<<' '<<checked<<' '<<self<<' '<<omitted<<' '<<exact<<' '<<kept<<' '<<z.size()<<' '<<direct<<' '<<strict<<' '<<best<<' '<<bestA<<'\n';
        auto offer=[&](const Game& p){
            if(n>=24||!used.insert(p.g).second)return;
            if((seed==2101&&n%7==0)||(round%33==0&&n==0)){Score q=s.exact(p.g);assert(q.a==p.v.a&&q.j==p.v.j);}
            emit(dst,p);n++;
        };
        for(int mode=0;mode<5;mode++){
            map<int,pair<long long,int>> bins;
            for(int i=0;i<int(z.size());i++){
                auto& p=z[i];if(used.count(p.g))continue;
                int r=retain(p.g,s.ref.g[1]),k=retain(p.g,s.ref.g[0]);
                int a=p.v.a-s.ref.v[1].a,j=p.v.j-s.ref.v[1].j;
                int h=mode==0?r:mode==1?k:mode==2?r:mode==3?a/1024:j/80;
                long long w=1+10000000LL*(mode==2?min(a,j):mode==4?a:j)+a+j;
                if(w>bins[h].first)bins[h]={w,i};
            }
            vector<pair<long long,int>> b;for(auto& x:bins)b.push_back(x.second);
            sort(b.rbegin(),b.rend());for(auto [q,i]:b)offer(z[i]);
        }
        sort(z.begin(),z.end(),[](auto& a,auto& b){return tie(a.v.j,a.v.a)>tie(b.v.j,b.v.a);});
        for(auto& p:z)offer(p);
        while(n<24){emit(dst,Game{s.ref.g[1],s.ref.v[1]});n++;}
    }
};
int main(int argc,char** argv){
    ofstream diag(string(argv[2])+".audit");assert(diag);
    return batch(argc,argv,[&](Scope& s,int t,ostream& dst){
        if(!t)init3();
        Full u(s);u.emitResult(dst,diag,t,atoi(argv[1]));
    });
}
