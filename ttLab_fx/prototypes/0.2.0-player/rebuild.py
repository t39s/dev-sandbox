from pathlib import Path
import re
p=Path(__file__).parent
s=(p/'index.html').read_text()
s=re.sub(r'<script>.*?</script><script>.*?</script>',lambda m:'<script>'+ (p/'contract.js').read_text()+'</script><script>'+ (p/'view.js').read_text()+'</script>',s,flags=re.S)
(p/'index.html').write_text(s)
