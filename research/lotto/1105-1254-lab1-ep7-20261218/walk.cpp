#include "../1105-1254-lab1-l7273-20261218/increment.hpp"
struct WalkTicket {U m;int price,base,lab;};
struct Shape {Game z;int left,lab,common;};
struct Stepper{
    Scope& s;
    Ten base,lab,alt;
    vector<WalkTicket> pool;
    vector<Shape> candidates;
    int known=0;
    long long probes=0,evaluated=0;
    set<Ten> visited;
    map<Ten,int> index;
    vector<vector<int>> graph;
    Stepper(Scope& src):s(src),base(s.ref.g[1]),lab(s.ref.g[2]),alt(s.ref.g[1]){
        auto in=[](U m,const Ten& q){return int(find(q.begin(),q.end(),m)!=q.end());};
        for(U m:s.bank)pool.push_back({m,s.pl.conflict(m),in(m,base),in(m,lab)});
        stable_sort(pool.begin(),pool.end(),[](auto& a,auto& b){return a.price<b.price;});
        for(int i=1;i<3;i++)store(s.ref.g[i],s.ref.v[i]);
    }
    int store(Ten g,Score z){
        if(!ok(z,s.ref.v[1]))return -1;
        g=sortKey(g);
        auto pos=index.find(g);if(pos!=index.end())return pos->second;
        int co=0;
        for(U m:g)if(find(lab.begin(),lab.end(),m)!=lab.end()&&find(alt.begin(),alt.end(),m)!=alt.end())co++;
        int ix=int(candidates.size());
        candidates.push_back({{g,z},retain(g,base),retain(g,lab),co});
        graph.push_back({});index.emplace(g,ix);return ix;
    }
    int score(const Shape& a,int mode)const{
        int i=a.z.v.a-s.ref.v[1].a,j=a.z.v.j-s.ref.v[1].j;
        switch(mode%7){
            case 0:return j*32+i/1024;
            case 1:return 6*j+i;
            case 2:return j+i;
            case 3:return 16*min(i,j)+j+i/8;
            case 4:return 4*j+i+1200*a.common;
            case 5:return i*4+j;
            default:return 4*j+i+900*a.lab+600*a.left;
        }
    }
    void extend(int at){
        Shape x=candidates[at];
        if(!visited.insert(x.z.g).second)return;
        auto g=x.z.g;
        int deg[10]{},edge=0,own[10]{},kept[10]{};
        for(int i=0;i<10;i++){
            own[i]=find(base.begin(),base.end(),g[i])!=base.end();
            kept[i]=find(lab.begin(),lab.end(),g[i])!=lab.end();
            for(int j=0;j<i;j++)if(g[i]&g[j]){edge++;deg[i]++;deg[j]++;}
        }
        // Search directions include L72 and L73 tickets even at tied or atypical prices.
        int len[10][10]{};
        vector<U> options[10];
        for(auto& m:pool){
            int required=-1,b=0,links=0,i=0;
            for(;i<10;i++){
                int z=bits(m.m&g[i]);
                if(z>1){if(z==6||required>=0)break;required=i;}
                else if(z){b++;links|=1<<i;}
            }
            if(i<10)continue;
            for(int r=(required<0?0:required);r<(required<0?10:required+1);r++){
                if(x.left-own[r]+m.base<5||x.lab-kept[r]+m.lab<3)continue;
                int d=b-((links>>r)&1);
                if(edge-deg[r]+d>30)continue;
                probes++;
                if(len[r][d]<3){len[r][d]++;options[r].push_back(m.m);}
                else if(m.lab||m.base||find(alt.begin(),alt.end(),m.m)!=alt.end())options[r].push_back(m.m);
            }
        }
        for(int r=0;r<10;r++){
            Avoid q;q.attach(s.pl.row.anchor);
            for(int k=0;k<10;k++)if(r!=k)q.add(g[k]);
            int f=x.z.v.j-q.gain(g[r]);
            for(U m:options[r]){
                Ten u=g;u[r]=m;int self=linearArea(u);if(self<s.ref.v[1].a)continue;
                u=sortKey(u);auto it=index.find(u);int k;
                if(it==index.end()){
                    int joint=f+q.gain(m);evaluated++;
                    k=store(u,{self,joint});
                }else k=it->second;
                if(k>=0&&k!=at)graph[at].push_back(k);
            }
        }
    }
    void climb(int mode,int minKeep,int protect,int init){
        auto valid=[&](int ix){
            const auto& a=candidates[ix];
            return a.left>=minKeep&&a.lab>=protect;
        };
        auto best=[&](int a,int b){
            if(!valid(a))return false;
            int x=score(candidates[a],mode),y=score(candidates[b],mode);
            return x>y||(x==y&&candidates[a].z.v.j>candidates[b].z.v.j);
        };
        int cur=0,limit=init==0?1:init==1?known:int(candidates.size());
        for(int i=1;i<limit;i++)if(best(i,cur))cur=i;
        for(int t=0;t<5;t++){
            extend(cur);
            int next=cur;
            for(int j:graph[cur])if(best(j,next))next=j;
            if(cur==next)break;
            cur=next;
        }
    }
    void emitOptions(ostream& out,int seed,int round){
        known=int(candidates.size());
        for(int i=0;i<7;i++)climb(i,7,6,0);
        for(int i=0;i<7;i++)climb(i,7,4,1);
        for(int i=0;i<7;i++)climb(i,5,3,2);
        set<int> listed;
        for(int band=0;band<2;band++){
            int limit=band==0?32:16,begin=0;
            auto use=[&](int ix){
                if(begin>=limit||!listed.insert(ix).second)return;
                auto& v=candidates[ix];assert(ok(v.z.v,s.ref.v[1]));
                for(U b:v.z.g)assert(seen.present(b)&&s.pl.disjoint(b));
                if((seed==2101&&begin%10==0)||(!band&&!begin&&round%27==0)){
                    Score c=s.exact(v.z.g);assert(c.a==v.z.v.a&&c.j==v.z.v.j);
                }
                emit(out,v.z);begin++;
            };
            for(int m=0;m<8&&begin<limit;m++){
                map<int,pair<int,int>> highest;
                for(int i=known;i<int(candidates.size());i++){
                    if(listed.count(i))continue;
                    auto& q=candidates[i];
                    if(int(q.left<7)!=band)continue;
                    int bin=m==0?q.lab:m==1?q.common:m==2?q.left:m==3?q.z.v.a/1600:m==4?q.z.v.j/120:m==5?q.z.v.a/320:0;
                    int val=score(q,m)+1;
                    if(val>highest[bin].first)highest[bin]={val,i};
                }
                vector<pair<int,int>> best;
                for(auto& [_,q]:highest)best.push_back(q);
                sort(best.rbegin(),best.rend());
                for(auto [_,i]:best)use(i);
            }
            for(int i=known;i<int(candidates.size())&&begin<limit;i++)if(int(candidates[i].left<7)==band)use(i);
            while(begin<limit){emit(out,candidates[0].z);begin++;}
        }
    }
};
int main(int argc,char** argv){
    string p=argv[1];array<ifstream,3> inputs;int width[]={36,48,24};
    for(int i=0;i<3;i++){string dir=i==0?"runs/X/":"../1105-1254-lab1-l7273-20261218/runs/"+string(1,i==1?'D':'E')+"/";inputs[i].open(dir+p+".bin",ios::binary);assert(inputs[i]);}
    long long total=0,visits=0,scored=0,available=0;
    int rc=batch(argc,argv,[&](Scope& s,int t,ostream& dst){
        Stepper w(s);
        for(int i=0;i<3;i++)for(int k=0;k<width[i];k++){
            Game g;assert(inputs[i].read((char*)&g,sizeof(g)));w.store(g.g,g.v);
        }
        w.emitOptions(dst,atoi(p.c_str()),t);
        total+=w.probes;visits+=w.visited.size();scored+=w.evaluated;available+=w.candidates.size()-w.known;
    });
    cout<<"walk "<<p<<" "<<total<<" "<<visits<<" "<<scored<<" "<<available<<endl;return rc;
}
