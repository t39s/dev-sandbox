import {inspectZip} from './zip.js';
const $ = id => document.getElementById(id);
const nf = new Intl.NumberFormat('ru-RU',{maximumFractionDigits:2});
function format(bytes){if(bytes===0)return '0 Б';const units=['Б','КиБ','МиБ','ГиБ','ТиБ'];const i=Math.min(Math.floor(Math.log(bytes)/Math.log(1024)),units.length-1);return nf.format(bytes/(1024**i))+' '+units[i];}
let entries=[],limit=100,run=0;
function render(){
 const query=$('search').value.trim().toLowerCase(),filter=$('filter').value;
 const matching=entries.filter(e=>{
  const name=e.name.toLowerCase(),base=name.split('/').pop();
  return name.includes(query)&&(filter==='all'||(!e.directory&&(filter==='json'?base.endsWith('.json'):/^conversations.*\.json$|^chat\.html$/.test(base))));
 });
 const fragment=document.createDocumentFragment();
 for(const e of matching.slice(0,limit)){
  const li=document.createElement('li'),title=document.createElement('div'),detail=document.createElement('small');
  title.textContent=e.name;detail.textContent=e.directory?'Папка':format(e.original)+' · в ZIP '+format(e.packed)+(e.encrypted?' · зашифрован':'');
  li.append(title,detail);fragment.append(li);
 }
 if(!matching.length){const li=document.createElement('li');li.textContent='Ничего не найдено';fragment.append(li);}
 $('list').replaceChildren(fragment);$('count').textContent=`Показано ${nf.format(Math.min(limit,matching.length))} из ${nf.format(matching.length)}`;$('more').hidden=matching.length<=limit;
}
$('open').addEventListener('click',()=>{$('archive').value='';$('archive').click();});
$('search').addEventListener('input',()=>{limit=100;render();});$('filter').addEventListener('change',()=>{limit=100;render();});$('more').addEventListener('click',()=>{limit+=100;render();});
$('archive').addEventListener('change',async()=>{
 const file=$('archive').files?.[0];if(!file)return;
 const current=++run;entries=[];$('result').hidden=true;$('list').replaceChildren();$('status').textContent='Читаю каталог архива…';
 try{
  const result=await inspectZip(file);if(current!==run)return;
  entries=result.entries;limit=100;$('search').value='';$('filter').value='all';$('filename').textContent=file.name;$('size').textContent=format(file.size);$('files').textContent=nf.format(entries.filter(e=>!e.directory).length);$('expanded').textContent=format(result.total);
  $('warning').hidden=!result.legacyNames;$('warning').textContent=result.legacyNames?'Некоторые имена не помечены UTF-8 и могут отображаться неточно.':'';
  $('status').textContent='Каталог прочитан. Файлы не распакованы.';$('result').hidden=false;render();
 }catch(error){if(current!==run)return;$('status').textContent='Не удалось открыть: '+(error instanceof Error?error.message:'неизвестная ошибка');}
 finally{if(current===run)$('archive').value='';}
});
