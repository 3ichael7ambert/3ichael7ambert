"""Publish opt-in RSS subscriptions from the existing sketchbook collections."""
from collections import defaultdict
from copy import deepcopy
from email.utils import parsedate_to_datetime
from html import escape
import json
import re
from urllib.parse import urljoin, urlsplit
from xml.etree import ElementTree as ET

from bs4 import BeautifulSoup

from publish_books import BOOK_FEED, READING_GROUPS
from publish_journal import FEED as JOURNAL_FEED

DIRECTORY = '/feeds/'
ATOM = 'http://www.w3.org/2005/Atom'
MEDIA = 'http://search.yahoo.com/mrss/'


def install_feeds(root, output, page, css, origin, video_items, motion_items):
    ET.register_namespace('atom', ATOM)
    ET.register_namespace('media', MEDIA)
    feeds = defaultdict(list)
    directory = output / 'feeds'
    directory.mkdir(exist_ok=True)
    brand = '3ichael 7ambert'

    def json_data(name):
        return json.loads((root / 'data' / f'{name}.json').read_text(encoding='utf-8'))

    def existing(path):
        return ET.parse(output / path.lstrip('/')).findall('./channel/item')

    def item(title, url, description, category=None, image=None):
        entry = ET.Element('item')
        address = urljoin(origin + '/', url)
        for key, value in [('title', title), ('link', address), ('guid', address), ('description', description)]:
            ET.SubElement(entry, key).text = value
        if category:
            ET.SubElement(entry, 'category').text = category
        if image:
            ET.SubElement(entry, f'{{{MEDIA}}}thumbnail', url=urljoin(origin + '/', image))
        return entry

    def register(group, title, path, section, description, entries=None):
        if entries is not None:
            if not entries:
                return
            feed = ET.Element('rss', version='2.0')
            channel = ET.SubElement(feed, 'channel')
            ET.SubElement(channel, 'title').text = f'{brand} · {title}'
            ET.SubElement(channel, 'link').text = origin + section
            ET.SubElement(channel, 'description').text = description
            ET.SubElement(channel, 'language').text = 'en-US'
            ET.SubElement(channel, f'{{{ATOM}}}link', href=origin + path, rel='self',
                          type='application/rss+xml')
            seen = set()
            for entry in entries:
                key = entry.findtext('guid')
                if key not in seen:
                    channel.append(deepcopy(entry))
                    seen.add(key)
            ET.ElementTree(feed).write(output / path.lstrip('/'), encoding='utf-8', xml_declaration=True)
        feeds[group].append((title, path, section, description))

    books = existing(BOOK_FEED)
    journal = existing(JOURNAL_FEED)
    register('Journal', 'Studio Journal', JOURNAL_FEED, '/journal/', 'All studio journal posts.')
    register('Books', 'All books', BOOK_FEED, '/books/', 'The full book catalog.')
    for group, prefix, entries, section in [
        ('Books', 'books', books, '/books/'), ('Journal', 'journal', journal, '/journal/'),
    ]:
        categories = sorted({entry.findtext('category') for entry in entries if entry.findtext('category')})
        for category in categories:
            slug = re.sub('[^a-z0-9]+', '-', category.lower()).strip('-')
            title = 'Other books' if category == 'Books' else f'{category} {group.lower()}'
            register(group, title, f'/feeds/{prefix}-{slug}.xml', section,
                     f'{category} entries from the {group.lower()}.',
                     [entry for entry in entries if entry.findtext('category') == category])

    shelf = BeautifulSoup((output / 'books/index.html').read_text(encoding='utf-8'), 'html.parser')
    readable = {tag['href'] for tag in shelf.select('[data-readable="true"]')}
    register('Books', 'Read online', '/feeds/read-online.xml', '/books/',
             'Books you can read in full on this site.',
             [entry for entry in books if urlsplit(entry.findtext('link')).path in readable])
    for heading, slug, group in zip(
        ('Colorado Sunrise sequence', 'Artwork and Portraitography', 'Memorandum in a Cruet', 'Inktober'),
        ('colorado-sunrise', 'portraitography', 'memorandum', 'inktober'), READING_GROUPS,
    ):
        members = {f'/books/{name}/' for name in group}
        register('Books', heading, f'/feeds/series-{slug}.xml', '/books/reading-guide/',
                 f'Books in the {heading} collection.',
                 [entry for entry in books if urlsplit(entry.findtext('link')).path in members])

    media = json_data('media')
    artwork = []
    for work in json_data('gallery') + json_data('new-work') + json_data('book-gallery'):
        sources = media.get(work['id'], {})
        image = work.get('large') or '/' + sources['1600']
        thumb = work.get('thumb') or '/' + sources['480']
        artwork.append(item(work['title'], image, work['alt'], work['category'], thumb))
    register('Art', 'Visual portfolio', '/feeds/art.xml', '/art/', 'Drawings, photography, and visual work.', artwork)
    for category in sorted({entry.findtext('category') for entry in artwork}):
        entries = [entry for entry in artwork if entry.findtext('category') == category]
        if len(entries) >= 3:
            slug = re.sub('[^a-z0-9]+', '-', category.lower()).strip('-')
            register('Art', category, f'/feeds/art-{slug}.xml', '/art/',
                     f'{category} from the visual portfolio.', entries)
    register('Art', '360° panoramas', '/feeds/panoramas.xml', '/art/panoramas/', 'Spherical photography and panoramas.',
             [item(work['title'], work['image'], work['group'], work['group'], work['thumb'])
              for work in json_data('panorama-additions')])
    register('Art', 'Depth photography', '/feeds/depth.xml', '/art/depth/', 'Photographs paired with depth maps.',
             [item(work['title'], work['image'], work['alt'], image=work['thumb'])
              for work in json_data('depth-gallery')])

    videos = [item(video['title'], video['address'], video['description'], video['format'], video['thumbnail'])
              for video in video_items]
    films = [item(video['title'], video['address'], video['description'], video['format'], video['thumbnail'])
             for video in motion_items]
    register('Music & video', 'Music videos and visualizers', '/feeds/music-videos.xml', '/music/', 'Official music videos and visualizers.', videos)
    register('Music & video', 'Films, animation and VR', '/feeds/motion.xml', '/art/motion/', 'Film, animation, stop motion, and virtual reality.', films)
    projects = []
    for key, title, section in [('games', 'Independent games', '/play/'), ('music', 'Music and soundtracks', '/music/')]:
        entries = [item(work['title'], work['url'], work['description'], work['category'])
                   for work in json_data('featured')[key]]
        register('Projects' if key == 'games' else 'Music & video', title, f'/feeds/{key}.xml', section,
                 f'Selected {title.lower()} from the sketchbook.', entries)
        projects.extend(entries)
    worlds = [item(world['title'], '/worlds/#' + world['id'], world['setting'], 'Worlds')
              for world in json_data('worlds')]
    register('Projects', 'Worlds and characters', '/feeds/worlds.xml', '/worlds/', 'Original worlds and their characters.', worlds)
    register('Journal', 'Sketchbook digest', '/feeds/digest.xml', DIRECTORY,
             'Journal, book, art, music, game, and world entries in one subscription.',
             sorted(journal, key=lambda entry: parsedate_to_datetime(entry.findtext('pubDate')), reverse=True)
             + books + artwork + videos + films + projects + worlds)

    opml = ET.Element('opml', version='2.0')
    ET.SubElement(ET.SubElement(opml, 'head'), 'title').text = f'{brand} RSS subscriptions'
    body = ET.SubElement(opml, 'body')
    sections = []
    listings = defaultdict(list)
    for group, subscriptions in feeds.items():
        outline = ET.SubElement(body, 'outline', text=group)
        rows = []
        for title, path, section, summary in subscriptions:
            ET.SubElement(outline, 'outline', type='rss', text=title, title=title,
                          xmlUrl=origin + path, htmlUrl=origin + section)
            rows.append(f'<li><a href="{path}">{escape(title)}</a> — {escape(summary)}</li>')
            listings[section].append((title, path))
            if section != DIRECTORY:
                listings[DIRECTORY].append((title, path))
        sections.append(f'<section><h2>{escape(group)}</h2><ul>{"".join(rows)}</ul></section>')
    ET.ElementTree(opml).write(directory / 'subscriptions.opml', encoding='utf-8', xml_declaration=True)
    page(output, DIRECTORY, 'RSS subscriptions', 'Subscribe to feeds for books, artwork, videos, games, and the studio journal.',
         '<h1>RSS subscriptions</h1><p>Choose a feed to add to your reader, or import the complete list.</p>'
         '<p><a class="button" href="/feeds/subscriptions.opml" download>Download all feeds (OPML)</a></p>'
         '<p><a href="https://www.drunkyetistudio.com/news/feeds/">Drunk Yeti Studio feeds</a></p>'
         + ''.join(sections), css)

    for section, subscriptions in {'/': [('Sketchbook digest', '/feeds/digest.xml')], **listings}.items():
        source = output / section.strip('/') / 'index.html'
        soup = BeautifulSoup(source.read_text(encoding='utf-8'), 'html.parser')
        for title, path in subscriptions:
            if not soup.head.find('link', href=lambda href: href in (path, origin + path)):
                soup.head.append(soup.new_tag('link', rel='alternate', type='application/rss+xml',
                                              title=f'{brand} · {title}', href=origin + path))
        if section != DIRECTORY:
            anchor = soup.new_tag('a', href=DIRECTORY)
            anchor.string = 'All RSS feeds'
            soup.footer.append(anchor)
        source.write_text(str(soup), encoding='utf-8')
    return DIRECTORY
