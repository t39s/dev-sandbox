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
    if (original === U32_MAX || packed === U32_MAX) {
      let e = extra, found = false;
      while (e+4 <= extra+extraLen) {
        const type = cd.getUint16(e,true), len = cd.getUint16(e+2,true); e+=4;
        if (e+len > extra+extraLen) fail('Повреждённое дополнительное поле ZIP.');
        if (type === 1) {
          let q=e;
          if (original === U32_MAX) { if(q+8>e+len) fail('Нет размера ZIP64.'); original=num64(cd,q); q+=8; }
          if (packed === U32_MAX) { if(q+8>e+len) fail('Нет размера ZIP64.'); packed=num64(cd,q); }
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
    entries.push({name,packed,original,directory,encrypted:!!(flags&1)});
    pos=next;
  }
  if (pos !== size) fail('В каталоге обнаружены неподдерживаемые дополнительные записи.');
  return {entries,total,compressedTotal,legacyNames,zip64:is64};
}
