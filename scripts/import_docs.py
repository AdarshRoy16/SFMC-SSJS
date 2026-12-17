"""Convert a local checkout of the attributed upstream SSJS docs to GitHub Markdown."""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BASE = 'https://mateuszdabrowski.pl'
PREFIX = '/docs/salesforce/marketing-cloud-engagement/ssjs/'
source = Path(sys.argv[1]) / 'docs/salesforce/marketing-cloud-engagement/ssjs'
files = sorted(source.rglob('*.mdx'))
assert files, 'No upstream SSJS documentation found'

def attr(block, key):
    match = re.search(r'\b' + key + r'''=["'](.*?)["']''', block, re.S)
    return match.group(1) if match else ''

for src in files:
    relative = src.relative_to(source).with_suffix('.md')
    dest = ROOT / 'docs' / relative
    dest.parent.mkdir(parents=True, exist_ok=True)
    raw = src.read_text()
    metadata, body = raw.split('---', 2)[1:]
    title = re.search(r'^title: (.+)$', metadata, re.M).group(1)
    url = BASE + PREFIX + str(src.relative_to(source).with_suffix('')) + '/'
    blocks = []
    def stash(m):
        blocks.append(m[0])
        return f'FENCEDBLOCK{len(blocks)-1}END'
    body = re.sub(r'```[^\n]*\n.*?```', stash, body, flags=re.S)
    images = dict(re.findall(r"import (\w+) from ['\"](/static/[^'\"]+)['\"]", body))
    body = re.sub(r'^import .+\n', '', body, flags=re.M)
    body = re.sub(r':product\[([^\]]+)\](?:\{[^}]*\})?', r'\1', body)
    body = re.sub(r'<LeadText\b.*?/>', '', body, flags=re.S)
    body = re.sub(r'<Tabs\b.*?>|</Tabs>|</TabItem>', '', body, flags=re.S)
    body = re.sub(r'<TabItem\b[^>]*>', lambda m: '\n#### ' + attr(m[0], 'value').title() + '\n', body)
    body = re.sub(r'<Diagram\b.*?/>', lambda m: '\n> ' + (attr(m[0], 'caption') or attr(m[0], 'alt')) + '\n\n[View diagram in original article](' + url + ')\n', body, flags=re.S)
    body = re.sub(r'<Image\b.*?/>', lambda m: '\n[Image: ' + attr(m[0], 'alt') + '](' + BASE + images.get(re.search(r'img=\{(\w+)\}', m[0])[1], '').removeprefix('/static') + ')\n', body, flags=re.S)
    def button(m):
        b = m[0]
        pairs = [(attr(b, 'text'), attr(b, 'link')), (attr(b, 'textLeft'), attr(b, 'linkLeft')), (attr(b, 'textRight'), attr(b, 'linkRight'))]
        return '\n' + '\n'.join(f'[{t}]({BASE + u if u.startswith("/") else u})' for t, u in pairs if t and u) + '\n'
    body = re.sub(r'<Button(?:Row)?\b.*?/>', button, body, flags=re.S)
    body = re.sub(r'<DownloadFile\b.*?</DownloadFile>', '[Download SQL Studio plugin](https://github.com/MateuszDabrowski/sqlstudio/tree/main/plugin)', body, flags=re.S)
    body = re.sub(r'<DocCardList\s*/>', '[Browse all topics](../README.md)', body)
    body = re.sub(r'<p className="[^"]*">|</p>', '', body)
    body = re.sub(r'^:::(\w+)(.*)$', r'\n**\1\2**\n', body, flags=re.M)
    body = re.sub(r'^:::\s*$', '', body, flags=re.M)
    def link(m):
        target = m[1]
        path, sep, anchor = target.partition('#')
        if path.startswith('docs/'):
            path = '/' + path
        if path.startswith(PREFIX) and path.endswith('.mdx'):
            import os
            target = os.path.relpath(ROOT / 'docs' / path.removeprefix(PREFIX).replace('.mdx', '.md'), dest.parent)
            return '](' + target + (sep + anchor if sep else '') + ')'
        if path.startswith('/'):
            path = path.removesuffix('.mdx')
            return '](' + BASE + path + ('/' if not Path(path).suffix and not path.endswith('/') else '') + (sep + anchor if sep else '') + ')'
        return m[0]
    body = re.sub(r'\]\(([^)]+)\)', link, body)
    attribution = f'> Adapted from [{title}]({url}) by [Mateusz Dąbrowski]({BASE}/), licensed under [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/). Formatting adapted for GitHub; interactive diagrams are linked to the original.\n'
    for i, block in enumerate(blocks):
        body = body.replace(f'FENCEDBLOCK{i}END', block)
    dest.write_text('# ' + title + '\n\n' + attribution + '\n' + body.strip() + '\n')
print(f'Imported {len(files)} articles')
