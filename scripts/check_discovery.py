"""Verify public pages, navigation, metadata and media after all templates have run."""
from pathlib import Path
from urllib.parse import urlsplit, urljoin, unquote
import json
from zipfile import ZipFile
import xml.etree.ElementTree as ET

from bs4 import BeautifulSoup

from publish_sketchbook import ORIGIN
from music_discovery import catalog, work_path


def validate(output):
    tree = ET.parse(output / 'sitemap.xml')
    urls = [loc.text for loc in tree.findall('./{*}url/{*}loc')]
    assert len(set(urls)) == len(urls), 'Duplicate canonical sitemap entry'
    assert all(u.startswith(ORIGIN + '/') and '?' not in u and '#' not in u for u in urls)
    paths = {urlsplit(url).path for url in urls}
    assert {'/books/', '/music/', '/music/a-rockets-intensity/', '/music/releases/'} <= paths
    kits = (
        ('/press/', 'michael-lambert-press-kit', 7, '/music/a-rockets-intensity/epk/'),
        ('/music/a-rockets-intensity/epk/', 'a-rockets-intensity-press-kit', 2, '/press/'),
    )
    for route, stem, image_count, partner in kits:
        assert route in paths, f'Missing press kit sitemap entry {route}'
        folder = output / route.strip('/')
        doc = BeautifulSoup((folder / 'index.html').read_text(encoding='utf8'), 'html.parser')
        assert doc.select_one('link[rel=canonical]')['href'] == ORIGIN + route
        assert doc.select_one('meta[property="og:url"]')['content'] == ORIGIN + route
        assert doc.select_one('#editorial-use') and 'No advance permission needed' in doc.get_text()
        assert doc.select_one('a[href="' + partner + '"]')
        assert doc.select_one('a[href="' + route + stem + '.zip"][download]')
        assert doc.select_one('a[href="' + route + stem + '.txt"][download]')
        with ZipFile(folder / (stem + '.zip')) as bundle:
            assert bundle.testzip() is None
            assert len(bundle.namelist()) == image_count + 1
            assert all(name.endswith('.webp') or name == stem + '.txt' for name in bundle.namelist())
            facts = bundle.read(stem + '.txt')
            assert facts == (folder / (stem + '.txt')).read_bytes()
            assert b'No advance permission needed' in facts and b'IMAGE CREDITS' in facts
    titles, descriptions = set(), set()
    fragments = {}
    links = set()
    graph = {path: set() for path in paths}
    private = {'/reader/', '/contact/thanks/'}
    for path in private:
        assert path not in paths
        page = BeautifulSoup((output / path.strip('/') / 'index.html').read_text(encoding='utf8'), 'html.parser')
        assert any('noindex' in m['content'] for m in page.select('meta[name=robots]')), path
    for path in sorted(paths):
        markup = (output / path.strip('/') / 'index.html').read_text(encoding='utf8')
        page = BeautifulSoup(markup, 'html.parser')
        assert [a['href'] for a in page.select('link[rel=canonical]')] == [ORIGIN + path], path
        assert len(page.select('h1')) == 1, path
        assert not any('noindex' in m['content'] for m in page.select('meta[name=robots]')), path
        assert page.select_one('meta[property="og:url"]')['content'] == ORIGIN + path, path
        title = page.title.get_text(strip=True)
        description = page.select_one('meta[name=description]')['content'].strip()
        assert title and title not in titles, path
        assert description and description not in descriptions, path
        titles.add(title)
        descriptions.add(description)
        graphs = [json.loads(tag.string) for tag in page.select('script[type="application/ld+json"]')]
        assert graphs, path
        fragments[path] = {tag['id'] for tag in page.select('[id]')}
        for node in page.select('a[href], link[href], img[src], script[src], meta[property="og:image"]'):
            raw = node.get('href') or node.get('src') or node.get('content')
            if not raw:
                continue
            url = urlsplit(urljoin(ORIGIN + path, raw))
            if url.netloc != urlsplit(ORIGIN).netloc:
                continue
            target = unquote(url.path) or '/'
            if target.endswith('/'):
                assert target in paths or target in private, (path, raw)
                if node.name == 'a' and target in paths:
                    graph[path].add(target)
                    links.add((target, unquote(url.fragment)))
            else:
                assert (output / target.lstrip('/')).is_file(), (path, raw)
    seen = set()
    pending = ['/']
    while pending:
        current = pending.pop()
        if current not in seen:
            seen.add(current)
            pending.extend(graph[current] - seen)
    assert seen == paths, f'Unreachable pages: {paths - seen}'
    for filename, kind in [('image-sitemap.xml', 'image'), ('video-sitemap.xml', 'video')]:
        entries = ET.parse(output / filename).getroot()
        assert len(entries), filename
        for entry in entries:
            assert entry.findtext('{*}loc') in urls, filename
            assert entry.findall('{*}' + kind), (filename, entry.findtext('{*}loc'))
    robots = (output / 'robots.txt').read_text(encoding='utf8').splitlines()
    for filename in ['sitemap.xml', 'video-sitemap.xml', 'image-sitemap.xml']:
        assert f'Sitemap: {ORIGIN}/{filename}' in robots, filename
    for target, fragment in links:
        assert target in paths, target
        assert not fragment or fragment in fragments[target], target + '#' + fragment
    work_routes = [work_path(work) for work in catalog()[0]]
    assert len(work_routes) == len(set(work_routes)), 'Music entries share a canonical page'
    assert set(work_routes) <= paths, 'Music entries missing from sitemap'
    assert set(work_routes) <= {target for target, fragment in links if not fragment}, 'Unlinked music entries'
    print(f'Checked canonical URLs, metadata, links and structured data for {len(titles)} public pages and three sitemaps.')


if __name__ == '__main__':
    validate(Path(__file__).resolve().parents[1] / 'dist')
