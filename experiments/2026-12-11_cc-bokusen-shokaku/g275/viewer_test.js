const fs=require('fs'),vm=require('vm')
const elements={}, document={getElementById(k){return elements[k]??={}}}
const context=vm.createContext({document})
for(const f of ['replay.js','display.js']){
 if(f==='display.js'){
 document.getElementById('lab').value='D02'
 document.getElementById('time').value=119.6
 }
 vm.runInContext(fs.readFileSync(__dirname+'/'+f,'utf8'),context)
}
for(const name of ['water8','D02'])for(const m of ['G2','A','B','C','plus','P','Q','F']){
 elements.lab.value=name
 elements.left.value=m
 for(const t of [0,38.4,119.6,121,145.8,156.8,169.4,180]){
 vm.runInContext('jump('+t+')',context)
 if(!fs.existsSync(__dirname+'/'+elements.frame.src)||!elements.a.innerHTML.includes('</svg>')||/NaN|undefined/.test(elements.a.innerHTML))throw Error(name+m+t)
 }
}
console.log('128 states OK')

