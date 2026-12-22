"""Generate a local, single-note design study after running build_site.py."""
from pathlib import Path

here = Path(__file__).resolve().parent
site = here.parents[1] / 'site' / 'cloud-native'
html = (site / 'index.html').read_text(encoding='utf8')
html = html.replace('<head>', '<head><base href="../../site/cloud-native/index.html">', 1)
html = html.replace("if (event.pointerType === 'touch'", "if (body.classList.contains('focused') || event.pointerType === 'touch'")
html = html.replace("mode=get('mode')||'full'", "mode='full'")
html = html.replace('</head>', '''<style>''' + (here/'book.css').read_text(encoding='utf8') + '''</style>
<script>
if (!location.hash) history.replaceState(null, '', location.href.split('#')[0]+'#note-06415abcd721');
</script></head>''')
html = html.replace('</body>', '<script>' + (here/'book.js').read_text(encoding='utf8') + '</script></body>')
out = here.parents[1] / 'review-output' / 'book'
out.mkdir(parents=True, exist_ok=True)
(out/'preview.html').write_text(html, encoding='utf8')
