const fs=require('fs'),vm=require('vm'),assert=require('assert');
const page=fs.readFileSync('report.html','utf8');
const ids=Array.from(page.matchAll(/\bid="([^"]+)"/g),m=>m[1]);
const items=Object.fromEntries(ids.map(id=>[id,{innerHTML:'',value:'',textContent:'',addEventListener(name,fn){this[name]=fn}}]));
const tabs=['all','late','early'].map(key=>({dataset:{key},setAttribute(){},addEventListener(n,f){this[n]=f}}));
const document={getElementById:id=>items[id],querySelectorAll:s=>tabs};
vm.runInNewContext(page.split('<script>')[1].split('</script>')[0],{document});
const data=JSON.parse(fs.readFileSync('metrics.json','utf8'));
let count=0;
for(const key of Object.keys(data.details)){
    items.sel.value=key; items.sel.change();
    for(const b of tabs){
        b.click();let cur=data.models[key][b.dataset.key];
        assert(items.scope.textContent.includes(cur.range));
        assert(items.summary.innerHTML.includes('→ '+cur.v[7]+'회'));
        for(const element of ['left','right','stages','blocks','valid','controls']){
            let t=items[element].innerHTML;
            assert(t.includes('<table>')&&!/undefined|NaN|null/.test(t));
            assert(t.includes('class="focus"'));
        }
        count++;
    }
}
for (const x of page.matchAll(/href="([^"]+)"/g))assert(fs.statSync(x[1]).size>100);
console.log(count,'views, 4 downloads passed');
