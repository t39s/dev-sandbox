from pathlib import Path
p=Path(__file__).resolve().parent
s=(p/'template.html').read_text(encoding='utf-8')
for name in ['model','view']:
    s=s.replace('/* '+name.upper()+' */',(p/(name+'.js')).read_text(encoding='utf-8'))
(p/'index.html').write_text(s,encoding='utf-8')
