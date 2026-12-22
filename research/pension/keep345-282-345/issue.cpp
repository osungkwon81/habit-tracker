#include "engine.hpp"
constexpr int control=99;
void makeRules(int n){
    ofstream out("fixed"+to_string(n)+".lst");
    mt19937 rng(uint32_t(mix(seed^2026)));
    int idx=n*10000000;
    for(int v=0;v<M;v++){
        Rule x;x.id=++idx;x.family=v/(W*V);
        fill_n(x.choice,3,v);
        x.write(out);
    }
    for(int f=0;f<21;f++){
        for(int layout=1;layout<10;layout++){
            int count=f==20?2000:200;
            for(int j=0;j<count;j++){
                Rule x;x.id=++idx;x.family=f;x.layout=layout;
                for(int i=0;i<3*groups[layout];i++)
                    x.choice[i]=f==20?rng()%M:f*W*V+rng()%(W*V);
                x.write(out);
            }
        }
    }
    for(int f=21;f<=28;f++)for(int j=0;j<6144;j++){
        Rule x;x.id=++idx;x.family=f;
        x.choice[0]=j%W;x.choice[1]=j/W%8;x.choice[2]=j/W/8;
        x.write(out);
    }
    for(int j=0;j<32768;j++){
        Rule x;x.id=++idx;x.family=control;x.write(out);
    }
    out.close();assert(out);cout<<n<<" "<<idx%10000000<<"\n";
}
int issue(const Arm& a,const Ticket& t,const Rule& x){
    if(x.family!=control&&(x.family<=20||x.family>=40))return a.assemble(t,x);
    uint64_t key=mix(seed+uint64_t(x.id%10000000)*23058431ULL+uint64_t(t.i)*16777619ULL);
    int range=D[a.missing];
    if(x.family==control)return t.s+int(unit(key)*range)*a.base;
    int len=min(t.cut,period[x.choice[0]]),mode=x.choice[1],var=x.choice[2];
    int orig=a.history[t.cut]/a.base,b=a.history[t.cut-int(unit(key)*len)];
    int second=a.history[t.cut-int(unit(key)*len)],u=b/a.base,v=second/a.base;
    int z=0;
    switch(x.family){
        case 21:{ // Whole prefix from a historical window, possibly recent-biased
            double draw=unit(key);
            if(mode&1)draw*=draw;
            if(mode&2)draw=1-draw;
            int j=min(int(draw*len),len-1);
            z=a.history[t.cut-j]/a.base;
            if(mode&4)z+=t.mid-digit(a.history[t.cut-j],a.length-1);
            break;
        }
        case 22:{
            int multiplier=array<int,8>{1,-1,t.h,2,1+t.k,1+t.mid,t.s%10+1,1+t.h%7}[mode];
            z=(var&1?orig:u)+(u-v)*multiplier;break;
        }
        case 23:{ // Tournament among historical neighbours
            int best=1000000;
            for(int j=0;j<3+mode;j++){
                int sample=a.history[t.cut-int(unit(key)*len)],distance=0;
                for(int k=0;k<a.length;k++){
                    int diff=ring(digit(sample,k),digit(t.s,k));
                    distance+=var&1?diff*diff:diff;
                }
                if(distance<best){best=distance;z=sample/a.base;}
            }
            break;
        }
        case 24:{
            int sum=sumdigits(t.s),diff=sum-sumdigits(b%a.base);
            z=u+array<int,8>{diff,-diff,10*diff,9*diff,t.s-b%a.base,b%a.base-t.s,t.mid-digit(b,a.length-1),t.s%10-b%10}[mode];
            break;
        }
        case 25:{ // Recombine historical chunks without referring to A prefixes
            for(int p=0;p<a.missing;p++){
                int j=a.history[t.cut-int(unit(key)*len)];
                int y=digit(j,a.length+p),shift=digit(t.s,(mode+p)%a.length)-digit(j,(mode+p)%a.length);
                z+=D[p]*mod(y+(mode<3?0:mode<6?shift:-shift));
            }
            break;
        }
        case 26:{
            int last=t.mid;
            for(int p=0;p<a.missing;p++){
                int selected=int(unit(key)*10);
                for(int j=0;j<mode+2;j++){
                    int sample=a.history[t.cut-int(unit(key)*len)];
                    if(digit(sample,a.length+p-1)==last){
                        selected=digit(sample,a.length+p);break;
                    }
                }
                last=selected;z+=D[p]*last;
            }
            break;
        }
        case 27:{
            int anchor=(t.h-1+var)%len;
            int old=a.history[t.cut-anchor];
            z=old/a.base+(mode&1?u-v:orig-u)+(mode&2?t.k+1:0)*(mode&4?t.mid:1);
            break;
        }
        case 28:{
            int y=t.s+u+v;
            for(int p=0;p<a.missing;p++){
                int predicted=mod((mode&1?-1:1)*sumdigits(y)+(mode&2?digit(b,a.length+p):0)
                    +(mode&4?t.h:0)+var);
                z+=D[p]*predicted;y=y*10+predicted;
            }
            break;
        }
        default:throw runtime_error("Unknown family");
    }
    return t.s+mod(z,range)*a.base;
}
int main(int argc,char** argv){
    ios::sync_with_stdio(false);
    if(argc==1){for(int n=3;n<=5;n++)makeRules(n);return 0;}
    assert(argc==3||argc==4);
    Arm a;a.init(stoi(argv[1]),true);ifstream in(argv[2]);assert(in);
    Rule x;
    while(x.read(in)){
        if(argc==4&&x.id!=stoi(argv[3]))continue;
        array<uint32_t,NUM+1> out;
        out[0]=x.id;
        for(int i=0;i<NUM;i++){
            const auto& t=a.slots[i];int y=issue(a,t,x);
            assert(y>=0&&y<1000000&&y%a.base==t.s);
            out[1+i]=y;
        }
        cout.write((char*)out.data(),sizeof(out));assert(cout);
    }
    assert(in.eof());
}
