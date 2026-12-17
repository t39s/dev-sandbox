"""Render vetted bilingual fragments; no source HTML is executed or copied."""
import argparse
import base64
import html
import json
from pathlib import Path
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[1]
KINDS = {'article-title', 'section-title', 'metadata', 'reading', 'caption', 'gloss'}
CHEVRON = '<svg aria-hidden="true" class="chevron" fill="none" stroke="currentColor" stroke-linecap="round" stroke-linejoin="round" stroke-width="2" viewBox="0 0 24 24"><path d="m6 9 6 6 6-6"></path></svg>'

def esc(s):
    if not isinstance(s, str):
        raise ValueError('Expected string')
    return html.escape(s, quote=True)

def url(s):
    if not isinstance(s, str) or any(c.isspace() or ord(c)<32 for c in s):
        raise ValueError('Invalid URL')
    p = urlsplit(s)
    if p.scheme not in {'http','https'} or not p.hostname or p.username or p.password:
        raise ValueError('Only HTTP(S) URLs without credentials are allowed')
    return esc(s)

def index(x):
    if type(x) is not int:
        raise ValueError('Index must be an integer')
    return x

def anchor(u, content):
    return f'<a href="{url(u)}" rel="noopener noreferrer" target="_blank">{content}</a>'

def english(source, start, end, links):
    pos, out = start, []
    for link in links:
        a, b = index(link['start']), index(link['end'])
        if b <= start or a >= end:
            continue
        if a < start or b > end:
            raise ValueError('Link crosses fragment boundary; split link annotation')
        out += [esc(source[pos:a]), anchor(link['url'], esc(source[a:b]))]
        pos = b
    out.append(esc(source[pos:end]))
    return ''.join(out).strip()

def image_uri(base, rel):
    path = (base / rel).resolve()
    if not path.is_relative_to(base.resolve()) or not path.is_file():
        raise ValueError('Image path must resolve to a file inside input directory')
    if path.stat().st_size > 30 * 1024 * 1024:
        raise ValueError('Image exceeds 30 MiB; review before embedding')
    b = path.read_bytes()
    mime = ('png' if b.startswith(b'\x89PNG\r\n\x1a\n') else 'jpeg' if b.startswith(b'\xff\xd8\xff') else 'gif' if b[:6] in (b'GIF87a',b'GIF89a') else 'webp' if b[:4]==b'RIFF' and b[8:12]==b'WEBP' else None)
    if not mime:
        raise ValueError('Only raster image formats PNG/JPEG/GIF/WebP allowed')
    return f'data:image/{mime};base64,'+base64.b64encode(b).decode('ascii')

def render(data, base):
    blocks = []
    for i, block in enumerate(data['blocks']):
        kind = block['kind']
        if kind == 'media':
            parts = []
            if block.get('image'):
                src = image_uri(base, block['image'])
                parts.append(f'<figure><img alt="{esc(block.get("alt", ""))}" aria-label="Увеличить изображение" class="zoomable" loading="lazy" role="button" src="{src}" tabindex="0"/></figure>')
            for link in block.get('links', []):
                parts.append('<p class="media-note">'+anchor(link['url'],esc(link['label']))+'</p>')
            if not parts:
                raise ValueError('Empty media block')
            blocks.append('<div class="media">'+''.join(parts)+'</div>')
            continue
        if kind not in KINDS:
            raise ValueError(f'Unsupported block kind: {kind}')
        source = block['source_en']
        if not isinstance(source,str) or not source.strip():
            raise ValueError('Empty source block')
        links = sorted(block.get('links',[]), key=lambda x:index(x['start']))
        prev = 0
        for link in links:
            a,b = index(link['start']),index(link['end'])
            if not prev <= a < b <= len(source):
                raise ValueError('Invalid/overlapping source links')
            url(link['url']); prev=b
        pos, parts = 0, []
        for j, f in enumerate(block['fragments']):
            a,b=index(f['start']),index(f['end']); ru=f['ru']
            if a!=pos or not a<b<=len(source) or not source[a:b].strip() or not isinstance(ru,str) or not ru.strip():
                raise ValueError(f'Invalid coverage or empty text: block {i}, fragment {j}')
            en=english(source,a,b,links)
            parts.append(f'<details class="fragment" id="fragment-{i}-{j}"><summary><span class="ru">{esc(ru.strip())}</span>{CHEVRON}</summary><div class="english" lang="en">{en}</div></details>')
            pos=b
        if pos!=len(source):
            raise ValueError(f'Incomplete source coverage in block {i}')
        role = ' role="heading" aria-level="1"' if kind=='article-title' else ' role="heading" aria-level="2"' if kind=='section-title' else ''
        blocks.append(f'<div class="{kind}"{role}>'+''.join(parts)+'</div>')
    if not blocks:
        raise ValueError('Empty document')
    template=(ROOT/'template.html').read_text(encoding='utf-8')
    # Single replacement pass: source text containing a placeholder is literal.
    import re
    values={'TITLE':esc(data['title']), 'SOURCE_URL':url(data['source_url']), 'SOURCE_LABEL':esc(data.get('source_label','Оригинальная статья')), 'BODY':'\n'.join(blocks)}
    return re.sub(r'\{\{(TITLE|SOURCE_URL|SOURCE_LABEL|BODY)\}\}',lambda m:values[m[1]],template)

def main():
    p=argparse.ArgumentParser(description=__doc__); p.add_argument('input',type=Path);p.add_argument('output',type=Path);a=p.parse_args()
    data=json.loads(a.input.read_text(encoding='utf-8'));a.output.write_text(render(data,a.input.resolve().parent),encoding='utf-8')

if __name__=='__main__':main()
