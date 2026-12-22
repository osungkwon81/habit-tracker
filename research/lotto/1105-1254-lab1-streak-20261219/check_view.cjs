const fs=require('fs'),assert=require('assert').strict,vm=require('vm');
const html=fs.readFileSync('결과/회차비교.html','utf8');
const fields=Object.fromEntries(Array.from(html.matchAll(/ id="([^"]+)"/g),x=>[x[1],{
 value:0,selectedIndex:0,rows:[],options:[],add(x){this.options.push(x)},replaceChildren(){this.rows=[]},
 insertRow(){const row=[];this.rows.push(row);return {insertCell(){const cell={};row.push(cell);return cell}}},
 addEventListener(name,cb){this.run=cb}
}]));
const document={getElementById:id=>fields[id],querySelectorAll:()=>['first','second','seed','period','filter'].map(k=>fields[k])};
fields.records.textContent=html.split('type="application/json">')[1].split('</script>')[0];
const input=JSON.parse(fields.records.textContent);
const fragment=html.split('<script>')[1].split('</script>')[0];
vm.runInNewContext(fragment,{document,Option:class{constructor(a,b){this.label=a;this.value=b}}});
const expected=new Map();
for(const line of fs.readFileSync('결과/시드성적.csv','utf8').trim().split(/\r?\n/).slice(1)){
 const [g,s,w,k,pair,high,rise,trip,hit,alone,total]=line.split(',');
 expected.set([s,w,k].join('|'),[hit,pair,high,rise,alone,total].map(Number));
}
let checks=0;
for(const [ix,seed] of input.seeds.entries())for(const [j,key] of input.keys.entries()){
 fields.seed.value=ix;fields.first.value=j;fields.second.value=j;
 for(const [period,w] of ['최근150','최근100','최근50','앞100'].entries()){
    fields.period.value=period;fields.filter.selectedIndex=0;fields.first.run();
    const vals=fields.sum.rows[0].map(x=>x.textContent),[hit,pair,high,rise,alone,total]=expected.get([seed,w,key].join('|'));
    assert.equal(vals[0],key);
    assert.deepEqual([vals[1],vals[2],vals[4],vals[5],vals[6],vals[7]],[hit,pair,high,rise,alone,total]);
    const len=[150,100,50,100][period];
    assert.equal(fields.detail.rows.length,len);
    for(const [i,n] of [len,hit,pair,rise,high,alone].entries()){
       if(i){fields.filter.selectedIndex=i;fields.filter.run()}
       assert.equal(fields.detail.rows.length,n);checks++;
    }
 }
}
process.stdout.write(JSON.stringify({checks:checks,panels:input.seeds.length,methods:input.keys.length,kind:'embedded script and table counts only, no browser'}));
