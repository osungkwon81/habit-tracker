const fs=require('fs'),vm=require('vm'),assert=require('assert');
const page=fs.readFileSync('report.html','utf8'),data=JSON.parse(fs.readFileSync('metrics.json','utf8'));
const ids=Array.from(page.matchAll(/\bid="([^"]+)"/g),m=>m[1]);
const items=Object.fromEntries(ids.map(id=>[id,{innerHTML:'',value:'',textContent:'',addEventListener(name,fn){this[name]=fn}}]));
const tabs=['all','late','early'].map(k=>k);
function btn(dataset){return{dataset,setAttribute(){},addEventListener(n,f){this[n]=f}}}
const switcher=['recent','full','build','dev'].map(k=>btn({k})),groups=['R','B','H'].map(g=>btn({g}));
const document={getElementById:id=>items[id],querySelectorAll:s=>s==='#tabs button'?switcher:groups};
vm.runInNewContext(page.split('<script>')[1].split('</script>')[0],{document});
let count=0;
for(const key of data.selected){
    items.model.value=key;items.model.change();
    for(const b of switcher)for(const g of groups){
        b.click();g.click();let cur=data.models[key][b.dataset.k];
        assert(items.range.textContent.includes(String(cur.n)));
        assert(items.events.innerHTML.includes('추가 '+cur.gain.length+'회'));
        for(const elem of ['first','four','checks','stages']){
            let t=items[elem].innerHTML;
            assert(t.includes('<table>')&&!/undefined|NaN|null/.test(t));
            assert(t.includes('class="active"'));
        }
        count++;
    }
}
for(const match of page.matchAll(/href="([^"]+)"/g))assert(fs.statSync(match[1]).size>100);
console.log(count,'views, 4 downloads checked');
