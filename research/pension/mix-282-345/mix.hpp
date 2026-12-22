#pragma once
#include <algorithm>
#include <array>
#include <cassert>
#include <cmath>
#include <cstdint>
#include <ctime>
#include <fstream>
#include <iostream>
#include <map>
#include <numeric>
#include <random>
#include <set>
#include <sstream>
#include <string>
#include <vector>
using namespace std;
constexpr int TEN[]={1,10,100,1000,10000,100000,1000000};
constexpr int K=32;
int digit(int v,int p){return v/TEN[p]%10;}
int dist10(int a,int b){int d=abs(a-b);return min(d,10-d);}
int adjust(int a){return (a%10+10)%10;}
int signedDiff(int a,int b){return adjust(a-b+5)-5;}
int level(int x,int y){
    for(int p=0;p<6;p++)if(digit(x,p)!=digit(y,p))return p;
    return 6;
}
using Ops=array<unsigned char,K>;
Ops compute(int a,int b,int c,int d){
    Ops q{};
    q[0]=a;q[1]=b;q[2]=c;q[3]=d;
    int count[10]={};
    for(int j=0;j<4;j++)count[q[j]]++;
    for(int j=0;j<4;j++){
        int best=j;
        for(int h=0;h<4;h++)if(count[q[h]]>count[q[best]])best=h;
        q[4+j]=q[best];
    }
    q[8]=b==c||b==d?b:c==d?c:a;
    q[9]=b==c&&c==d?b:a;
    q[10]=b==c?b:a;q[11]=b==d?b:a;q[12]=c==d?c:a;
    q[13]=b==c?d:b==d?c:c==d?b:a;
    q[14]=min({b,c,d});q[15]=max({b,c,d});q[16]=b+c+d-q[14]-q[15];
    for(int h=0;h<3;h++){
        int best=1000,idx=0;
        for(int j=0;j<4;j++){
            int v=0;
            for(int t=(h==1);t<4;t++)v+=dist10(q[j],q[t])*(h==2&&t==0?2:1);
            if(v<best){best=v;idx=j;}
        }
        q[17+h]=q[idx];
    }
    q[20]=adjust(b+c-a);q[21]=adjust(b+d-a);q[22]=adjust(c+d-a);
    q[23]=adjust(b+c+d-2*a);
    q[24]=adjust(b+c-d);q[25]=adjust(b+d-c);q[26]=adjust(c+d-b);
    q[27]=(b+c+d+1)/3;
    q[28]=adjust(a+(int)lround((signedDiff(b,a)+signedDiff(c,a)+signedDiff(d,a))/3.));
    q[29]=adjust(a+(int)lround((signedDiff(b,a)+signedDiff(c,a)+signedDiff(d,a))/4.));
    int x=signedDiff(b,a),y=signedDiff(c,a),z=signedDiff(d,a);
    q[30]=adjust(a+x+y+z-min({x,y,z})-max({x,y,z}));
    q[31]=adjust(a+(int)lround((signedDiff(b,a)+signedDiff(c,a)+signedDiff(d,a))/2.));
    return q;
}
struct Ticket{
    int x[4]={},previous=0,k=0,r=0;
    Ops q[6]{};
    int group(int g)const{
        int last=x[0]%10;
        switch(g){
            case 0:return 0;
            case 1:return k/2;
            case 2:return k%2;
            case 3:return k;
            case 4:return last%2;
            case 5:return last/5;
            case 6:return (last%2)*2+k/2;
            case 7:return (last/5)*2+k/2;
            case 8:return dist10(last,previous%10)<=2;
            default:return last%4;
        }
    }
    int from(const string& path,int g)const{
        int val=x[0]%10,i=5*group(g);
        for(int p=1;p<=5;p++)val+=TEN[p]*q[p][(unsigned char)path[i+p-1]-'A'];
        return val;
    }
};
constexpr int GROUPS[]={1,2,2,4,2,2,4,4,2,4};
struct Draw{
    int r=0,prev=0,y=-1,slot=-1,base=0;
    Ticket t[4];
};
vector<Draw> loadFeatures(string name,int lo,int hi){
    vector<Draw> data;
    ifstream src(name+".dat");
    for(int r=lo;r<=hi;r++){
        Draw d;src>>d.r>>d.prev;
        assert(src&&d.r==r);
        int used=0;
        for(int i=0;i<4;i++)for(int k=0;k<4;k++){
            auto& t=d.t[k];t.k=k;t.previous=d.prev;t.r=d.r;src>>t.x[i];
            assert(src&&t.x[i]>=0&&t.x[i]<TEN[6]&&t.x[i]%10==t.x[0]%10);
            if(i==0)used|=1<<(t.x[0]%10);
        }
        assert(__builtin_popcount(used)==4);
        for(Ticket& t:d.t)for(int p=1;p<=5;p++)
            t.q[p]=compute(digit(t.x[0],p),digit(t.x[1],p),digit(t.x[2],p),digit(t.x[3],p));
        data.push_back(d);
    }
    int extra;assert(!(src>>extra));
    return data;
}
void labels(vector<Draw>& data,string name){
    ifstream f(name+"-truth.dat");int prev=-1;
    for(Draw& d:data){
        int r,g;f>>r>>g>>d.y;assert(f&&r==d.r&&g>=1&&g<=5&&d.y>=0&&d.y<TEN[6]);
        if(prev!=-1)assert(prev==d.prev);
        prev=d.y;
        for(int i=0;i<4;i++){
            int n=level(d.y,d.t[i].x[0]);
            if(n>0){assert(d.slot==-1);d.slot=i;d.base=n;}
        }
    }
    int v;assert(!(f>>v));
}
string stamp(string bits){
    string s;
    for(unsigned char v:bits)s+="ABCDEFGHIJKLMNOPQRSTUVWXYZabcdef"[v-'A'];
    return s;
}
string unstamp(string bits){
    for(char& v:bits)if(v>='a')v=v-'a'+'A'+26;
    return bits;
}
