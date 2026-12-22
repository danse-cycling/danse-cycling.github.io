#!/usr/bin/env python3
"""Publish dated cycling briefings to Jekyll without copying private state."""
from pathlib import Path
import argparse, json, re, shutil
from urllib.parse import unquote, urlsplit

REPO = Path(__file__).resolve().parents[1]
LINK = re.compile(r'(!?)\[([^\]]*)\]\(([^)]+)\)')

def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--source', default='/Users/peter/Documents/1. Bicycle/뉴스')
    args = ap.parse_args()
    source = Path(args.source).resolve()
    dest = REPO / 'news'
    files = {}
    for folder in sorted(source.iterdir()):
        if not folder.is_dir() or not re.fullmatch(r'\d{6}', folder.name):
            continue
        for f in folder.rglob('*'):
            rel = f.relative_to(source)
            if not f.is_file() or f.is_symlink() or any(x.startswith('.') for x in rel.parts):
                continue
            if 'discord' in f.name.lower() or '디스코드' in f.name:
                continue
            if f.suffix.lower() in {'.md', '.jpg', '.jpeg', '.png', '.webp', '.gif', '.svg'}:
                files[f.resolve()] = rel
    missing = set()
    for src, rel in files.items():
        target = dest / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        if src.suffix.lower() != '.md':
            if not target.exists() or src.read_bytes() != target.read_bytes():
                shutil.copyfile(src, target)
            continue
        content = src.read_text()
        # Preserve original articles locally; generate only website link variants.
        def convert(match):
            bang, label, raw = match.groups()
            if '://' in raw or raw.startswith(('#', 'mailto:')):
                return match.group(0)
            u = urlsplit(raw.strip('<>'))
            linked = (src.parent / unquote(u.path)).resolve()
            if linked not in files:
                missing.add(str(src.relative_to(source)) + ': ' + raw)
                return label
            path = u.path[:-3] + '.html' if u.path.endswith('.md') else u.path
            return f'{bang}[{label}]({path}' + (f'#{u.fragment}' if u.fragment else '') + ')'
        content = LINK.sub(convert, content)
        if content.startswith('---\n'):
            content = re.sub(r'\A---\n.*?\n---\n', '', content, count=1, flags=re.S)
        heading = next((line[2:] for line in content.splitlines() if line.startswith('# ')), src.stem)
        metadata = '---\nlayout: news\ntitle: ' + json.dumps(heading, ensure_ascii=False) + '\n---\n\n'
        content = "\n".join(line.rstrip() for line in content.splitlines()).rstrip() + "\n"
        target.write_text(metadata + content)
    dates = sorted((rel for rel in files.values() if rel.name == rel.parent.name + '.md'), reverse=True)
    # HTML extension keeps this index out of the existing ride-card selector.
    links = '\n'.join(f'<li><a href="{r.parent.name}/{r.stem}.html">20{r.stem[:2]}.{r.stem[2:4]}.{r.stem[4:]} 브리핑</a></li>' for r in dates)
    (dest / 'index.html').write_text('---\nlayout: news\ntitle: 사이클링 뉴스\n---\n<h1>사이클링 뉴스</h1>\n<p>프로 사이클링과 자전거 업계의 주요 소식을 날짜별로 모았습니다.</p>\n<ul>\n' + links + '\n</ul>\n')
    for f in dest.rglob('*.md'):
        for _, _, raw in LINK.findall(f.read_text()):
            if '://' in raw or raw.startswith(('#', 'mailto:')):
                continue
            path = unquote(urlsplit(raw).path)
            target = f.parent / path
            if target.suffix == '.html': target = target.with_suffix('.md')
            assert target.is_file(), f'Broken generated link: {f}: {raw}'
    print(f'Published {len(dates)} daily briefings and {len(files)} files to {dest}')
    print(f'Omitted {len(missing)} unavailable local references; originals preserved.')

if __name__ == '__main__':
    main()
