from base import *
original=(WORK/'model.cpp').read_text().split('int main(int argc')[0]
assert digest(WORK/'model')==json.loads((HERE/'build.json').read_text())['compiled']
part=original[original.index('int cnt=0,odd='):original.index('f[i]={data,shape')]
price='int individual(Mask g,const Profile& h){'+part+'return total;}\n'
original=original.replace('struct Metric {',price+'struct Metric {')
original=original.replace('int budget,bool preserve){','int budget,bool preserve,const bool* frozen,const Profile& h,int minimum){')
original=original.replace('for(auto b:jobs){','for(auto b:jobs){if(frozen[b])continue;')
original=original.replace('Mask* p=d.data()+10*b;','Mask* p=d.data()+10*b;Set original;std::copy_n(p,10,original.begin());')
original=original.replace('for(int j=0;j<10;j++)add(p[j]);','int finalScore=0;for(int j=0;j<10;j++)finalScore+=individual(p[j],h);if(finalScore>=minimum)std::copy_n(original.begin(),10,p);for(int j=0;j<10;j++)add(p[j]);')
out=WORK/'guard.cpp'
out.write_text(original+(HERE/'guard.cpp').read_text())
subprocess.run(['clang++','-mcpu=native','-std=c++17','-O3',out,'-o',WORK/'guard'],check=True)
with (HERE/'guard-build.json').open('x') as f:json.dump({'source':digest(out),'compiled':digest(WORK/'guard'),'time':time.strftime('%H:%M:%S')},f)
print('ready',time.strftime('%H:%M:%S'))
