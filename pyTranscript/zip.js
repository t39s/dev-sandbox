// Read the ZIP central directory, never the compressed payload.
const LIMIT = 32 * 1024 * 1024;
const MAX_ENTRIES = 100000;
const U32_MAX = 0xffffffff;
const U16_MAX = 0xffff;
const decoder = new TextDecoder('utf-8');
const fail = message => { throw new Error(message); };
const num64 = (view, offset) => {
  const n = view.getBigUint64(offset, true);
  if (n > BigInt(Number.MAX_SAFE_INTEGER)) fail('Размер или смещение ZIP слишком велико.');
  return Number(n);
};
async function read(blob, offset, length) {
  if (!Number.isSafeInteger(offset) || !Number.isSafeInteger(length) || offset < 0 || length < 0 || length > blob.size - offset) fail('Повреждённая структура ZIP.');
  return new DataView(await blob.slice(offset, offset + length).arrayBuffer());
}
export async function inspectZip(blob) {
  if (blob.size < 22) fail('Это не ZIP-архив или файл неполный.');
  const tailOffset = Math.max(0, blob.size - 65557);
  const tail = await read(blob, tailOffset, blob.size - tailOffset);
  let end = -1;
  for (let i = tail.byteLength - 22; i >= 0; i--) {
    if (tail.getUint32(i,true) === 0x06054b50 && i + 22 + tail.getUint16(i+20,true) === tail.byteLength) { end = i; break; }
  }
  if (end < 0) fail('Конец каталога ZIP не найден. Возможно, архив повреждён или имеет другой формат.');
  const endOffset = tailOffset + end;
  const disk = tail.getUint16(end+4,true), cdDisk = tail.getUint16(end+6,true);
  const diskEntries = tail.getUint16(end+8,true);
  let count = tail.getUint16(end+10,true), size = tail.getUint32(end+12,true), offset = tail.getUint32(end+16,true);
  let directoryBoundary = endOffset;
  const is64 = count === U16_MAX || diskEntries === U16_MAX || size === U32_MAX || offset === U32_MAX;
  if (disk !== 0 || cdDisk !== 0 || diskEntries !== count) fail('Многотомные ZIP-архивы не поддерживаются.');
  if (is64) {
    const locator = await read(blob, endOffset - 20, 20);
    if (locator.getUint32(0,true) !== 0x07064b50 || locator.getUint32(4,true) !== 0 || locator.getUint32(16,true) !== 1) fail('Некорректный или многотомный ZIP64.');
    const recordOffset = num64(locator,8);
    const rec = await read(blob,recordOffset,56);
    if (rec.getUint32(0,true) !== 0x06064b50 || num64(rec,4) < 44 || recordOffset > endOffset - 20 - 56 || rec.getUint32(16,true) !== 0 || rec.getUint32(20,true) !== 0 || num64(rec,24) !== num64(rec,32)) fail('Некорректный или многотомный ZIP64.');
    count = num64(rec,32); size = num64(rec,40); offset = num64(rec,48);
    directoryBoundary = recordOffset;
  }
  if (size > LIMIT || count > MAX_ENTRIES) fail('Каталог слишком большой для этой мобильной версии (32 МиБ или 100 000 записей).');
  if (offset > directoryBoundary || size > directoryBoundary - offset || count > Math.floor(size / 46)) fail('Некорректные границы каталога ZIP.');
  const cd = await read(blob,offset,size);
  const bytes = new Uint8Array(cd.buffer, cd.byteOffset,cd.byteLength);
  const entries = [];
  let pos = 0, total = 0, compressedTotal = 0, legacyNames = 0;
  for (let n=0; n<count; n++) {
    if (pos+46 > size || cd.getUint32(pos,true) !== 0x02014b50) fail('Повреждённая запись каталога ZIP.');
    const flags = cd.getUint16(pos+8,true), nameLen = cd.getUint16(pos+28,true), extraLen = cd.getUint16(pos+30,true), commentLen = cd.getUint16(pos+32,true);
    let packed = cd.getUint32(pos+20,true), original = cd.getUint32(pos+24,true);
    const start = pos+46, extra = start+nameLen, next = extra+extraLen+commentLen;
    if (next > size || !nameLen || cd.getUint16(pos+34,true) !== 0) fail('Не удалось прочитать запись каталога ZIP.');
    let localOffset = cd.getUint32(pos+42,true);
    if (original === U32_MAX || packed === U32_MAX || localOffset === U32_MAX) {
      let e = extra, found = false;
      while (e+4 <= extra+extraLen) {
        const type = cd.getUint16(e,true), len = cd.getUint16(e+2,true); e+=4;
        if (e+len > extra+extraLen) fail('Повреждённое дополнительное поле ZIP.');
        if (type === 1) {
          let q=e;
          if (original === U32_MAX) { if(q+8>e+len) fail('Нет размера ZIP64.'); original=num64(cd,q); q+=8; }
          if (packed === U32_MAX) { if(q+8>e+len) fail('Нет размера ZIP64.'); packed=num64(cd,q); q+=8; }
          if (localOffset === U32_MAX) { if(q+8>e+len) fail('Нет смещения ZIP64.'); localOffset=num64(cd,q); }
          found=true; break;
        }
        e+=len;
      }
      if (!found) fail('Не найдено дополнительное поле ZIP64.');
    }
    const nameBytes=bytes.subarray(start,extra);
    if (!(flags & 0x800) && nameBytes.some(b=>b>=128)) legacyNames++;
    const name=decoder.decode(nameBytes);
    const directory=name.endsWith('/');
    if (!directory) {
      total+=original; compressedTotal+=packed;
      if(!Number.isSafeInteger(total)||!Number.isSafeInteger(compressedTotal)) fail('Суммарный размер слишком велик.');
    }
    entries.push({name,packed,original,directory,encrypted:!!(flags&1),localOffset,flags,method:cd.getUint16(pos+10,true),crc:cd.getUint32(pos+16,true),time:cd.getUint16(pos+12,true),date:cd.getUint16(pos+14,true),needed:cd.getUint16(pos+6,true)});
    pos=next;
  }
  if (pos !== size) fail('В каталоге обнаружены неподдерживаемые дополнительные записи.');
  return {entries,total,compressedTotal,legacyNames,zip64:is64,directoryOffset:offset};
}

// Only root-level conversation JSON names from the known ChatGPT export format.
export const isConversationJSON = e => !e.directory && /^conversations(?:-\d+)?\.json$/i.test(e.name);

// Copy compressed bytes as Blob slices. Rebuild ordinary ZIP headers, with sizes
// and CRC from the central directory; no decompression or recompression.
export async function makeConversationZip(blob, catalog) {
  const selected = catalog.entries.filter(isConversationJSON);
  if (!selected.length) fail('Файлы conversations*.json не найдены.');
  if (selected.length >= U16_MAX) fail('Слишком много файлов для нового ZIP.');
  const parts = [], directory = [], names = new Set();
  const encode = new TextEncoder();
  let offset = 0, centralSize = 0;
  for (const e of selected) {
    if (names.has(e.name.toLowerCase())) fail('Повторяющееся имя файла бесед.');
    names.add(e.name.toLowerCase());
    if ((e.flags & ~0x080e) || ![0,8].includes(e.method)) fail('Неподдерживаемое сжатие или шифрование файла бесед.');
    if (e.method === 0 && e.packed !== e.original) fail('Некорректный размер несжатого файла.');
    if (e.packed >= U32_MAX || e.original >= U32_MAX) fail('Файл слишком большой для нового ZIP32.');
    if (e.localOffset > catalog.directoryOffset - 30) fail('Некорректное смещение файла.');
    const local = await read(blob,e.localOffset,30);
    if(local.getUint32(0,true)!==0x04034b50 || local.getUint16(6,true)!==e.flags || local.getUint16(8,true)!==e.method) fail('Локальный заголовок не совпадает с каталогом.');
    if(!(e.flags & 8) && (local.getUint32(14,true)!==e.crc || ![e.packed,U32_MAX].includes(local.getUint32(18,true)) || ![e.original,U32_MAX].includes(local.getUint32(22,true)))) fail('Размер или CRC заголовка не совпадает с каталогом.');
    const name=encode.encode(e.name), nameLen=local.getUint16(26,true);
    const start=e.localOffset+30+nameLen+local.getUint16(28,true);
    if(nameLen!==name.length || start>catalog.directoryOffset || e.packed>catalog.directoryOffset-start) fail('Некорректные границы файла.');
    const raw=await read(blob,e.localOffset+30,nameLen);
    if(name.some((b,i)=>raw.getUint8(i)!==b)) fail('Имя в локальном заголовке не совпадает с каталогом.');
    const flags=(e.flags & 6)|0x800;
    const h=new Uint8Array(30+name.length), v=new DataView(h.buffer);
    v.setUint32(0,0x04034b50,true);v.setUint16(4,20,true);v.setUint16(6,flags,true);v.setUint16(8,e.method,true);
    v.setUint16(10,e.time,true);v.setUint16(12,e.date,true);v.setUint32(14,e.crc,true);v.setUint32(18,e.packed,true);v.setUint32(22,e.original,true);
    v.setUint16(26,name.length,true);h.set(name,30);
    const c=new Uint8Array(46+name.length), cv=new DataView(c.buffer);
    cv.setUint32(0,0x02014b50,true);cv.setUint16(4,20,true);cv.setUint16(6,20,true);cv.setUint16(8,flags,true);cv.setUint16(10,e.method,true);
    cv.setUint16(12,e.time,true);cv.setUint16(14,e.date,true);cv.setUint32(16,e.crc,true);cv.setUint32(20,e.packed,true);cv.setUint32(24,e.original,true);
    cv.setUint16(28,name.length,true);cv.setUint32(42,offset,true);c.set(name,46);
    parts.push(h,blob.slice(start,start+e.packed));directory.push(c);
    offset+=h.length+e.packed;centralSize+=c.length;
    if(offset+centralSize+22>=U32_MAX) fail('Новый ZIP превышает предел ZIP32.');
  }
  const end=new Uint8Array(22), v=new DataView(end.buffer);
  v.setUint32(0,0x06054b50,true);v.setUint16(8,selected.length,true);v.setUint16(10,selected.length,true);v.setUint32(12,centralSize,true);v.setUint32(16,offset,true);
  return new Blob([...parts,...directory,end],{type:'application/zip'});
}
