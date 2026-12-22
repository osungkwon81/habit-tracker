#include "../lab2-6h-20261220/inputs.hpp"
using LL=long long;
struct View{
    Frame f;
    const Past& past;
    int use1[45]{},use2[45]{},base[45]{},trend[4][8][45]{};
    bool clash(U m)const{return hasTicket(f.first,m)||hasTicket(f.second,m);}
    View(const Frame& h,const Past& p):f(h),past(p){
        auto& ridge=model.at(f.t-505)[13];
        for(int i=0;i<45;i++){
            for(U m:f.first)use1[i]+=int((m>>i)&1);
            for(U m:f.second)use2[i]+=int((m>>i)&1);
            for(int j=0;j<45;j++)base[i]+=ridge[i]>ridge[j];
            for(int w=0;w<4;w++)for(int mode=0;mode<8;mode++){
                auto& d=past.at(w);
                for(int j=0;j<45;j++)trend[w][mode][i]+=d.trend(i,mode)>d.trend(j,mode);
            }
        }
        Rng r{f.seed^0x63acfb1437cd3177ULL};
        for(int attempt=0;;attempt++){
            assert(attempt<100);
            auto v=r.perm();
            stable_sort(v.begin(),v.end(),[&](U a,U b){return base[low(a)]<base[low(b)];});
            for(int i=14;i>0;i--)swap(v[i],v[r.roll(i+1)]);
            for(int i=44;i>15;i--)swap(v[i],v[15+r.roll(i-14)]);
            auto a=permuteAll(direct(1),v);bool skip=false;
            for(U m:a)skip|=hasTicket(f.first,m);
            if(!skip){assert(a==f.third);break;}
        }
    }
    Ten generate(const Spec& s)const{
        int b=s[0];if(b<0)return f.third;
        int w=s[1],mode=s[2];bool shift=false;
        if(b==3){
            int last=bits(draws[f.t-1].win&draws[f.t-2].win),before=0;
            for(int j=2;j<s[8]+2;j++)before+=bits(draws[f.t-j].win&draws[f.t-j-1].win);
            shift=last*s[8]>before;
            if(shift)mode^=1,w=s[7];
        }
        int attr[45]{};
        for(int i=0;i<45;i++)attr[i]=base[i]*100+trend[w][mode][i]*s[3]+
             (s[4]*use1[i]+s[5]*use2[i])*6+s[6]*abs(base[i]-trend[w][mode][i]);
        Rng rng{f.seed^(b==0||b==3?0x63acfb1437cd3177ULL:0x3920b3cba11c9ceeULL)};
        if(b==0||b==3){
            for(int attempt=0;attempt<100;attempt++){
                auto p=rng.perm();stable_sort(p.begin(),p.end(),[&](U x,U y){return attr[low(x)]<attr[low(y)];});
                for(int i=14;i>0;i--)swap(p[i],p[rng.roll(i+1)]);
                for(int i=44;i>15;i--)swap(p[i],p[15+rng.roll(i-14)]);
                Ten a=permuteAll(direct(b==0?1:s[shift?11:10]),p);bool skip=false;
                for(U x:a)skip|=clash(x);
                if(!skip)return a;
            }
            throw runtime_error("원본과 중복");
        }
        auto price=[&](U x){
            int v=0;
            for(U a=x;a;a&=a-1){
                v+=attr[low(a)];
                for(U d=a&(a-1);d;d&=d-1)v+=s[7]*past.at(w).pair[low(a)][low(d)];
            }
            for(U a:f.first)v+=s[4]*(cost[bits(x&a)]-400)/100;
            for(U a:f.second)v+=s[5]*(cost[bits(x&a)]-400)/100;
            return v;
        };
        if(b==1){
            array<pair<int,int>,10> keep;
            for(int j=0;j<10;j++){
                int order=s[11]==0?j:s[11]==1?9-j:s[11]==2?j%5*2+j/5:s[11]==3?min(j,9-j):s[11]==4?rng.roll(10):0;
                keep[j]={price(f.third[j])+order*3500+rng.roll(1+s[9]),j};
            }
            sort(keep.begin(),keep.end());Ten ans{};
            for(int j=0;j<s[10];j++)ans[j]=f.third[keep[j].second];
            for(int j=s[10];j<10;j++){
                int best=INT_MAX;U m=0;
                for(int trial=0;trial<s[8]||!m;trial++){
                    if(trial>12000)throw runtime_error("교체 불가");
                    U x=rng.draw();if(hasTicket(f.third,x)||clash(x))continue;
                    bool ok=true;int shared=0;
                    for(int n=0;n<j;n++){
                        int d=bits(ans[n]&x);if(d>1){ok=false;break;}shared+=d;
                    }
                    if(!ok)continue;
                    int v=price(x)+shared*(700+s[6]*90)+rng.roll(1+s[9]);
                    if(v<best)best=v,m=x;
                }
                ans[j]=m;
            }
            return ans;
        }
        Ten ans=f.third;int val[10];U twice=0,seen=0;
        for(int i=0;i<10;i++){twice|=seen&ans[i];seen|=ans[i];val[i]=price(ans[i]);}
        for(int t=0;t<s[8];t++){
            int a=rng.roll(45),d=rng.roll(44);if(d>=a)++d;
            U x=U(1)<<a,y=U(1)<<d;
            if(s[10]==1&&bool(x&twice)!=bool(y&twice))continue;
            if(s[10]==2&&bool(x&twice)==bool(y&twice))continue;
            U change=x|y;int delta[10]{},sum=0;bool pass=true;
            for(int i=0;i<10;i++)if(bits(ans[i]&change)==1){
                U m=ans[i]^change;if(clash(m)){pass=false;break;}
                delta[i]=price(m)-val[i];sum+=delta[i];
            }
            if(!pass||sum>=0&&(sum>s[9]*(s[8]-t)/s[8]||rng.roll(9)))continue;
            for(int i=0;i<10;i++)if(bits(ans[i]&change)==1){ans[i]^=change;val[i]+=delta[i];}
            if(bool(x&twice)!=bool(y&twice))twice^=change;
        }
        return ans;
    }
};
struct Board{Ten g;int own,full,four,high,kept,pad;};
struct Tot{
    int n=0,hits[3]{},upper[3]{},grades[5]{},orig=0;
    LL area=0,all=0;
    U sig=0xfa12a0c4dd013799ULL;
    void apply(const View& v,const Spec& s,ostream* save=nullptr,bool audit=false){
        Ten g=v.generate(s);const auto& f=v.f;Pack pack;
        copy_n(f.first.begin(),10,pack.begin());copy_n(f.second.begin(),10,pack.begin()+10);copy_n(g.begin(),10,pack.begin()+20);
        assert(validPack(pack));
        int a=linearArea(g),u=area30(pack),kept=0;
        assert(a<=1875065&&a>0&&u>a);
        if(s[0]==0||s[0]==2||s[0]<0)assert(a==1875065);
        Ten key=g;sort(key.begin(),key.end());
        for(U m:key){kept+=hasTicket(f.third,m);sig=sig*0xa67c039fcc80a111ULL^m;}
        if(s[0]==1)assert(kept==s[10]);
        ++n;area+=a;all+=u;orig+=kept;
        if(save){
            Board out{g,a,u,upperArea(pack,4),upperArea(pack,5),kept,0};static_assert(sizeof(Board)==104);
            if(audit){
                assert(census(pack)==(Totals{out.full,out.four,out.high}));
                assert(byEnumeration(g)==a);
            }
            emit(*save,out);return;
        }
        int high=0;auto goal=draws.at(f.t);
        for(U m:g){
            int h=bits(m&goal.win);high=max(high,h);
            if(h>=3)grades[h==6?4:h==5?2+bool(m&goal.bonus):h-3]++;
        }
        int index=(f.t-655)%150/50;assert(index>=0&&index<3);
        hits[index]+=high>=3;upper[index]+=high>=4;
    }
    void show(){
        cout<<n<<" "<<sig<<" "<<orig<<" "<<area<<" "<<all;
        for(int v:hits)cout<<" "<<v;
        for(int v:upper)cout<<" "<<v;
        for(int v:grades)cout<<" "<<v;
        cout<<endl;
    }
};
int main(int argc,char**argv){
    loadData();bool screen=string(argv[1])=="screen";
    int idx=screen?stoi(argv[2]):2;
    auto frames=load(idx);int first=frames.front().t;
    vector<Past> history;history.reserve(301);
    for(int t=first;t<=frames.back().t;t++)history.emplace_back(t);
    if(screen){
        vector<View> scenes;scenes.reserve(frames.size());
        for(auto& f:frames)scenes.emplace_back(f,history.at(f.t-first));
        string rule;while(cin>>rule){
            auto s=parseSpec(rule);Tot z;
            for(auto& scene:scenes)z.apply(scene,s);
            z.show();
        }
        return 0;
    }
    assert(string(argv[1])=="freeze");auto spec=parseSpec(argv[2]);string path=argv[3];
    assert(!filesystem::exists(path));ofstream out(path+".part",ios::binary);assert(out);int audit=0;Tot z;
    for(int i=0;i<frames.size();i++){
        auto& f=frames[i];View scene(f,history.at(f.t-first));
        bool check=i==0||i==17400||(i>=2400&&i<17400&&(i-2400)/150==(i%150*37+19)%100);
        z.apply(scene,spec,&out,check);audit+=check;
    }
    out.close();assert(out&&audit==152);filesystem::rename(path+".part",path);
    cout<<audit<<" ";z.show();
}
