#include "mix.hpp"
struct Rule{
    int id,f,a,b,c,d,e;
    string bits;
};
struct Sample{
    int n=0,res[10]={};
};
struct Response{
    Sample set[5][4];
};
using Table=array<Response,10>;
Table rules[8][3][3]{};
int context(const Ticket& t,int ctx){
    int a=t.x[0];
    switch(ctx){
        case 0:return 0;
        case 1:return t.k;
        case 2:return a%2;
        case 3:return a%10;
        case 4:return t.k/2;
        case 5:return dist10(a%10,t.previous%10);
        case 6:return (int)(level(a,t.x[1])>=2)+2*(level(t.x[2],t.x[3])>=2);
        default:return a%10>=5;
    }
}
void fit(){
    auto train=loadFeatures("train",2,282);labels(train,"train");
    for(auto& d:train)for(auto& t:d.t){
        for(int ctx=0;ctx<8;ctx++)for(int w=0;w<3;w++){
            if(d.r<=282-array<int,3>{63,126,281}[w])continue;
            int key=context(t,ctx);
            for(int h=0;h<3;h++){
                if(h!=0&&d.slot!=t.k)continue;
                Response& v=rules[ctx][w][h][key];
                for(int p=1;p<=5;p++){
                    int actual=digit(d.y,p);
                    for(int s=0;s<4;s++){
                        if(h==2&&level(t.x[s],d.y)<p)continue;
                        Sample& l=v.set[p-1][s];l.n++;
                        l.res[adjust(actual-t.q[p][s])]++;
                    }
                }
            }
        }
    }
    if(ifstream("responses.bin"))throw runtime_error("Existing model");
    ofstream f("responses.bin",ios::binary);
    f.write((char*)rules,sizeof rules);f.close();assert(f);
}
int response(const Ticket& t,const Rule& u){
    Response& v=rules[u.a][u.b][u.c][context(t,u.a)];
    int x=t.x[0]%10;
    for(int p=1;p<=5;p++){
        auto& q=t.q[p];double scores[10]={};
        for(int i=0;i<4;i++){
            Sample& sm=v.set[p-1][i];
            if(u.f==6)scores[q[i]]+=(10.*sm.res[0]+u.d)/(10*(sm.n+u.d));
            else for(int j=0;j<10;j++)scores[adjust(q[i]+j)]+=(10.*sm.res[j]+u.d)/(10*(sm.n+u.d));
        }
        int best=q[0];
        for(int i=0;i<10;i++)if(scores[i]>scores[best]+1.e-10)best=i;
        if(scores[best]<scores[q[0]]+u.e/100.)best=q[0];
        x+=TEN[p]*best;
    }
    return x;
}
int distinct(int a){
    int z=0;
    for(int i=0;i<6;i++)z|=1<<digit(a,i);
    return __builtin_popcount(z);
}
bool gate(const Ticket& t,int g){
    int a=t.x[0],b=t.x[1],c=t.x[2],d=t.x[3];
    switch(g){
        case 0:return true;
        case 1:case 2:case 3:case 4:return t.k==g-1;
        case 5:return t.k<2;
        case 6:return t.k>=2;
        case 7:return a%2==0;
        case 8:return a%2==1;
        case 9:return a%10<5;
        case 10:return a%10>=5;
        case 11:return b==a;
        case 12:return c==a||d==a;
        case 13:return level(a,b)==1&&level(a,c)==1&&level(a,d)==1;
        case 14:return level(a,b)>=2&&level(a,c)>=2&&level(a,d)>=2;
        case 15:return level(c,d)>=2&&level(a,c)==1;
        case 16:return level(b,c)>=2&&level(a,b)==1;
        case 17:return level(b,d)>=2&&level(a,b)==1;
        case 18:return level(b,c)>=3||level(b,d)>=3||level(c,d)>=3;
        case 19:return level(a,b)>=3||level(a,c)>=3||level(a,d)>=3;
        case 20:return level(a,b)<=2&&level(a,c)<=2&&level(a,d)<=2;
        case 21:return distinct(a)==6;
        case 22:return distinct(a)==5;
        case 23:return distinct(a)==4;
        case 24:return distinct(a)<=3;
        case 25:return dist10(a%10,t.previous%10)==0;
        case 26:return dist10(a%10,t.previous%10)==1;
        case 27:return dist10(a%10,t.previous%10)==2;
        case 28:return dist10(a%10,t.previous%10)>=4;
        case 29:return dist10(digit(a,1),digit(t.previous,1))<=1;
        case 30:return digit(a,1)==a%10;
        default:{
            int n=0;
            for(int p=1;p<=5;p++)n+=(t.q[p][8]!=t.q[p][0]);
            return n==g-31;
        }
    }
}
int carry(const Ticket& t,const Rule& u){
    int a=t.x[0];if(!gate(t,u.a))return a;
    int m=TEN[u.b],x=a/10%m,y=t.x[1]/10%m,z=t.x[2]/10%m,w=t.x[3]/10%m;
    int k=x;
    switch(u.c){
        case 0:k=y+z-x;break;
        case 1:k=y+w-x;break;
        case 2:k=z+w-x;break;
        case 3:k=y+z+w-2*x;break;
        case 4:k=y+z-w;break;
        case 5:k=y+w-z;break;
        case 6:k=z+w-y;break;
        case 7:k=(y+z+w+1)/3;break;
        case 8:k=(x+y+z+w+2)/4;break;
        case 9:k=(2*x+y+z+w+2)/5;break;
        case 10:k=(2*y+z+w+2)/4;break;
        case 11:k=(2*z+y+w+2)/4;break;
        case 12:k=(2*w+y+z+2)/4;break;
    }
    return a+10*((k+2*m)%m-x);
}
int predict(const Ticket& t,const Rule& u){
    if(u.f<=3||(u.f>=10&&u.f<=12)||u.f==14)return t.from(u.bits,u.a);
    if(u.f==6||u.f==9)return response(t,u);
    if(u.f==15)return carry(t,u);
    if(u.f==7&&!gate(t,u.a))return t.x[0];
    int val=t.x[0]%10;
    int blockCount=0;
    if(u.f==13)for(int p=1;p<=u.b;p++){
        auto& q=t.q[p];
        if(q[1]!=q[0]&&q[2]!=q[0]&&q[3]!=q[0])blockCount++;
    }
    for(int p=1;p<=5;p++){
        auto& q=t.q[p];int out=q[0];
        if(u.f==4){
            int votes[10]={};votes[q[0]]+=u.a;votes[q[1]]+=u.b;votes[q[2]]+=u.c;votes[q[3]]+=u.d;
            out=q[u.e];
            for(int s=0;s<4;s++)if(votes[q[s]]>votes[out])out=q[s];
        }else if(u.f==5){
            int pick=q[u.a],n=(q[1]==pick)+(q[2]==pick)+(q[3]==pick);
            if(p<=u.d)out=n>=u.c?pick:q[u.b];
        }else if(u.f==7){
            if(u.c>>(p-1)&1)out=q[u.b];
        }else if(u.f==8){
            out=q[u.c>>(p-1)&1?u.a:u.b];
        }else if(u.f==13){
            int overlap=(q[0]==q[1])+(q[0]==q[2])+(q[0]==q[3]);
            bool change=u.d==0?blockCount>0:u.d==1?blockCount==0:u.d==2?blockCount==u.b:
                u.d==3?blockCount==1:u.d==4?p<=u.b:p>u.b;
            if(change&&overlap<u.c)out=q[u.a];
        }else throw runtime_error("Unrecognized rule");
        val+=TEN[p]*out;
    }
    return val;
}
int main(int argc,char**argv){
    if(argc==2&&string(argv[1])=="fit"){fit();return 0;}
    if(argc!=3)return 2;
    ios::sync_with_stdio(false);
    ifstream file("responses.bin",ios::binary);file.read((char*)rules,sizeof rules);assert(file);
    bool train=string(argv[1])=="train";
    if(!train&&string(argv[1])!="later")return 4;
    vector<Draw> inputs=loadFeatures(argv[1],train?2:283,train?282:345);
    ifstream specs(argv[2]);Rule u;
    vector<uint32_t> buffer(4*inputs.size()+1);
    while(specs>>u.id>>u.f>>u.a>>u.b>>u.c>>u.d>>u.e>>u.bits){
        if(u.bits!="-"){u.bits=unstamp(u.bits);assert(int(u.bits.size())==GROUPS[u.a]*5);}
        int idx=0;buffer[idx++]=u.id;
        for(auto& d:inputs)for(auto& t:d.t){
            int x=predict(t,u);
            assert(x>=0&&x<1000000&&x%10==t.x[0]%10);
            buffer[idx++]=x;
        }
        cout.write((char*)buffer.data(),sizeof(uint32_t)*idx);
    }
    assert(specs.eof()&&cout);
}
