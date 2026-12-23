#!/usr/bin/env python3
"""Publish standalone cycling articles and preserve the legacy briefing archive."""
import argparse
from collections import defaultdict
from html import escape
import json
from pathlib import Path
import re
import shutil
from urllib.parse import unquote, urlsplit

REPO = Path(__file__).resolve().parents[1]
LINK = re.compile(r'(!?)\[([^\]]*)\]\(([^)]+)\)')
BRIEFING = re.compile(r'\d{6}(?:_(?:industry|interest))?\.md')
STANDALONE_ARTICLE = re.compile(r'\d{6}_[a-z0-9][a-z0-9-]*\.md')
ARTICLE_PAGE = re.compile(r'\d{6}(?:_(?:industry|interest))?-\d{2,}\.md')
SECTION = re.compile(r'^(?P<heading>#{2,3}) (?P<title>.+)$|^---[ \t]*$', re.M)
NUMBER = re.compile(r'^\d+[.)]\s+')

# These sections describe how the briefing was compiled or link to other reports.
NOTES = (
    '관련 이미지', '이미지', '추가 출처', '수집 메모', '검색 대상',
    '나머지 브랜드', '브랜드별 확인', '선별', '확인 메모', '확인 결과',
    '확인 범위', '확인 한계', '확인·', '확인 보류', '조사 ',
    '중복', '날짜·중복', '날짜 경계·', '추가 확인 —', '직전 크롤링', '검토·',
    '기존 문서', '같은 날짜의 관련 리포트', '함께 읽기', '함께 확인할 기존 문서',
    '오늘 함께 볼', '오늘 업계 소식', '오늘의 결과', '오늘의 확인 결과',
    '지난밤 신규', '새 보도일', '참고 및 중복 제외', '관심 브랜드·업계',
)
GROUPS = {
    '주요 뉴스', '주요 소식', '신규 주요 뉴스', '핵심 소식', '핵심 결과',
    '함께 확인할 전날 아시아 경기 결과', '추가 확인한 최신 업계 동향',
    '최근 업계 동향 — 지난밤 신규 발표 아님',
}
GROUP_CONTEXT = {
    '추가 확인한 최신 업계 동향': 'Bike Europe의 공개 제목과 소개문을 바탕으로 정리했으며 절대 게시일은 확인되지 않았습니다.',
    '최근 업계 동향 — 지난밤 신규 발표 아님': '최근 업계 동향으로 수록한 기사입니다. 브리핑 대상 시간 이전에 보도됐습니다.',
}
REFERENCE_TITLES = {
    '기간 이전에 놓친 중요 소식 — 지난밤 뉴스 집계에서 제외': 'Specialized와 로라 슈티거, 8년 동행 종료',
    '기간 이전·게시 시점 불확실 소식': 'MAAP Pace Backpack, 사양 확인과 출시 시점 보류',
}


def metadata(title, layout='news', **fields):
    values = {'title': title, **fields}
    return f'---\nlayout: {layout}\n' + ''.join(
        f'{key}: {json.dumps(value, ensure_ascii=False)}\n' for key, value in values.items()
    ) + '---\n\n'


def date_string(day):
    return f'20{day[:2]}-{day[2:4]}-{day[4:]}'


def split_briefing(rel, content, files):
    """Move article sections out, retaining headings, context and notes at the old URL."""
    sections = list(SECTION.finditer(content))
    archived = [content[:sections[0].start()]] if sections else [content]
    articles = {}
    group = ''
    for index, section in enumerate(sections):
        end = sections[index + 1].start() if index + 1 < len(sections) else len(content)
        chunk = content[section.start():end]
        level, title = section.group('heading', 'title')
        if level is None:
            group = ''
            archived.append(chunk)
            continue

        if level == '##':
            group = title if title in GROUPS else ''
            is_article = not group and not title.startswith(NOTES)
        else:
            is_article = bool(group) or title.startswith('같은 날 인터뷰 —')

        body = content[section.end():end].strip()
        if not is_article or not body:
            archived.append(chunk)
            continue

        article_title = REFERENCE_TITLES.get(title, NUMBER.sub('', title))
        path = rel.with_name(f'{rel.stem}-{len(articles) + 1:02}.md')
        label = title.replace('[', r'\[').replace(']', r'\]')
        archived.append(f'{level} [{label}]({path.with_suffix(".html").name})\n\n')

        fields = {'briefing_date': date_string(rel.parent.name)}
        if rel.stem != rel.parent.name:
            fields['briefing_url'] = rel.with_suffix('.html').name
        image_readme = f'{rel.parent.name}_images/README.md'
        if rel.parent / image_readme in files and re.search(r'!\[[^\]]*\]\(', body):
            if image_readme.replace('.md', '.html') not in body:
                fields['image_sources_url'] = image_readme.replace('.md', '.html')

        if group in GROUP_CONTEXT:
            body = f'> {GROUP_CONTEXT[group]}\n\n{body}'
        articles[path] = (article_title, metadata(article_title, **fields) + body + '\n')

    return ''.join(archived).rstrip() + '\n', articles


def render_index(by_date):
    lines = [
        metadata('사이클링 뉴스', layout='news-index').rstrip(),
        '<ul class="news-list" id="news-list" role="list">',
    ]
    for day, reports in sorted(by_date.items(), reverse=True):
        date = date_string(day)
        row_id = f' id="news-{day}"'
        # New article files come first, newest collection batch first. Stable
        # sorting preserves the numbered editorial order within each batch.
        def collection_order(item):
            path = item[0]
            standalone = bool(STANDALONE_ARTICLE.fullmatch(path.name)) and not BRIEFING.fullmatch(path.name)
            return standalone, path.stem.split('-', 1)[0] if standalone else ''
        reports = sorted(reports, key=collection_order, reverse=True)
        for _, articles in reports:
            for path, (title, _) in articles.items():
                lines.append(
                    f'<li{row_id}><a href="{path.with_suffix(".html")}">'
                    f'<time datetime="{date}">{date.replace("-", ".")}</time>'
                    f'<span class="news-headline">{escape(title)}</span>'
                    '<span class="news-arrow" aria-hidden="true">→</span></a></li>'
                )
                row_id = ''
    lines.append('</ul>')
    # HTML extension keeps the news index out of the ride-card selector.
    return '\n'.join(lines) + '\n'


def daily_redirect(day, has_articles):
    url = f'../#news-{day}' if has_articles else '../'
    return (
        '<!doctype html>\n'
        '<html lang="ko">\n'
        '<meta charset="utf-8">\n'
        f'<meta http-equiv="refresh" content="0;url={url}">\n'
        '<title>사이클링 뉴스</title>\n'
        f'<p><a href="{url}">사이클링 뉴스 목록</a></p>\n'
        '</html>\n'
    )


def publish(source, dest):
    source = source.resolve()
    dest = dest.resolve()
    if source == dest:
        raise ValueError('Use the original briefing folder as the source.')
    files = {}
    for folder in sorted(source.iterdir()):
        if not folder.is_dir() or not re.fullmatch(r'\d{6}', folder.name):
            continue
        for file in sorted(folder.rglob('*')):
            rel = file.relative_to(source)
            if not file.is_file() or file.is_symlink() or any(part.startswith('.') for part in rel.parts):
                continue
            if 'discord' in file.name.lower() or '디스코드' in file.name:
                continue
            if file.suffix.lower() in {'.md', '.jpg', '.jpeg', '.png', '.webp', '.gif', '.svg'}:
                files[file.resolve()] = rel
    public_paths = set(files.values())
    missing = set()
    pages = {}
    by_date = defaultdict(list)
    daily_briefings = []
    for src, rel in files.items():
        if src.suffix.lower() != '.md':
            continue

        def convert(match):
            bang, label, raw = match.groups()
            if '://' in raw or raw.startswith(('#', 'mailto:')):
                return match.group(0)
            url = urlsplit(raw.strip('<>'))
            local_path = (src.parent / unquote(url.path)).resolve()
            if local_path.suffix == '.html' and local_path not in files:
                local_path = local_path.with_suffix('.md')
            if local_path not in files:
                missing.add(f'{rel}: {raw}')
                return label
            path = url.path[:-3] + '.html' if url.path.endswith('.md') else url.path
            query = f'?{url.query}' if url.query else ''
            fragment = f'#{url.fragment}' if url.fragment else ''
            return f'{bang}[{label}]({path}{query}{fragment})'

        content = re.sub(r'\A---\n.*?\n---\n', '', src.read_text(), count=1, flags=re.S).lstrip('\n')
        content = LINK.sub(convert, content)
        content = '\n'.join(line.rstrip() for line in content.splitlines()).rstrip() + '\n'
        title = next((line[2:] for line in content.splitlines() if line.startswith('# ')), src.stem)
        standalone = (len(rel.parts) == 2
                      and rel.name.startswith(rel.parent.name + '_')
                      and STANDALONE_ARTICLE.fullmatch(rel.name)
                      and not BRIEFING.fullmatch(rel.name))
        if standalone:
            # The news layout renders the headline and date for article pages.
            body = re.sub(r'\A# [^\n]+\n*', '', content, count=1)
            page = metadata(title, briefing_date=date_string(rel.parent.name)) + body
            pages[rel] = page
            by_date[rel.parent.name].append((rel, {rel: (title, page)}))
            continue
        if len(rel.parts) == 2 and rel.stem.split('_', 1)[0] == rel.parent.name and BRIEFING.fullmatch(rel.name):
            content, articles = split_briefing(rel, content, public_paths)
            by_date[rel.parent.name].append((rel, articles))
            for path, (_, page) in articles.items():
                pages[path] = page
            if rel.stem == rel.parent.name:
                daily_briefings.append(rel)
                continue
        pages[rel] = metadata(title) + content.rstrip() + '\n'

    redirects = {
        rel.with_suffix('.html'): daily_redirect(
            rel.stem, any(articles for _, articles in by_date[rel.stem])
        )
        for rel in daily_briefings
    }
    assets = {rel: src for src, rel in files.items() if src.suffix.lower() != '.md'}
    for path, page in pages.items():
        for _, _, raw in LINK.findall(page):
            if '://' in raw or raw.startswith(('#', 'mailto:')):
                continue
            linked = (dest / path.parent / unquote(urlsplit(raw).path)).resolve().relative_to(dest)
            if linked in redirects:
                continue
            if linked.suffix == '.html':
                linked = linked.with_suffix('.md')
            if linked not in pages and linked not in assets:
                raise ValueError(f'Broken generated link: {path}: {raw}')

    for rel, src in assets.items():
        target = dest / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        if not target.exists() or src.read_bytes() != target.read_bytes():
            shutil.copyfile(src, target)
    for rel, page in {**pages, **redirects}.items():
        target = dest / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(page)
    for reports in by_date.values():
        for rel, _ in reports:
            for old in (dest / rel.parent).glob(f'{rel.stem}-*.md'):
                if ARTICLE_PAGE.fullmatch(old.name) and old.relative_to(dest) not in pages:
                    old.unlink()
    dest.mkdir(parents=True, exist_ok=True)
    (dest / 'index.html').write_text(render_index(by_date))
    for rel in daily_briefings:
        (dest / rel).unlink(missing_ok=True)
    count = sum(len(items) for reports in by_date.values() for _, items in reports)
    print(f'Published {count} articles across {len(by_date)} dates to {dest}')
    print(f'Omitted {len(missing)} unavailable local references; originals preserved.')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source', default='/Users/peter/Documents/1. Bicycle/뉴스')
    args = parser.parse_args()
    publish(Path(args.source), REPO / 'news')


if __name__ == '__main__':
    main()
