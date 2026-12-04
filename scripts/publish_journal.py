"""Build the studio journal and RSS from the same collection of entries."""
from datetime import date, datetime, time, timezone
from email.utils import format_datetime
from html import escape
import json
import re
from xml.etree import ElementTree as ET

TITLE = 'Studio Journal'
DESCRIPTION = 'Notes on drawing, photography, books, music, and the work behind them.'
PATH = '/journal/'
FEED = PATH + 'feed.xml'
ATOM = 'http://www.w3.org/2005/Atom'


def install_journal(root, output, page, css, origin, author):
    posts = json.loads((root / 'data/journal.json').read_text(encoding='utf-8'))
    posts.sort(key=lambda post: (post['date'], post['slug']), reverse=True)
    routes = [PATH]
    entries = []
    ET.register_namespace('atom', ATOM)
    rss = ET.Element('rss', version='2.0')
    channel = ET.SubElement(rss, 'channel')
    for key, value in (
        ('title', f'Michael Lambert · {TITLE}'),
        ('link', origin + PATH),
        ('description', DESCRIPTION),
        ('language', 'en'),
    ):
        ET.SubElement(channel, key).text = value
    ET.SubElement(channel, f'{{{ATOM}}}link', href=origin + FEED, rel='self',
                  type='application/rss+xml')

    for post in posts:
        slug = post['slug']
        if not re.fullmatch(r'[a-z0-9]+(?:-[a-z0-9]+)*', slug):
            raise ValueError(f'Invalid journal slug: {slug}')
        path = f'{PATH}{slug}/'
        if path in routes:
            raise ValueError(f'Duplicate journal slug: {slug}')
        routes.append(path)
        published = date.fromisoformat(post['date'])
        url = origin + path
        title = escape(post['title'])
        summary = escape(post['summary'])
        label = f'<time datetime="{published}">{published}</time> · {escape(post["category"])}'
        paragraphs = ''.join(f'<p>{escape(paragraph)}</p>' for paragraph in post['body'])
        related = post['related']
        if not re.fullmatch(r'/(?:[a-z0-9-]+/)+', related):
            raise ValueError(f'Invalid journal reference: {related}')
        schema = {
            '@context': 'https://schema.org', '@type': 'BlogPosting', 'headline': post['title'],
            'description': post['summary'], 'datePublished': str(published), 'url': url,
            'author': {'@type': 'Person', 'name': author},
        }
        page(output, path, post['title'], post['summary'],
             f'<h1>{title}</h1><p>{label}</p>{paragraphs}'
             f'<p><a href="{related}">Explore the work</a> · <a href="{PATH}">All journal entries</a></p>',
             css, schema=schema)
        entries.append(f'<section><h2><a href="{path}">{title}</a></h2><p>{label}</p><p>{summary}</p></section>')
        item = ET.SubElement(channel, 'item')
        for key, value in (
            ('title', post['title']), ('link', url), ('guid', url),
            ('description', summary), ('category', post['category']),
            ('pubDate', format_datetime(datetime.combine(published, time(), timezone.utc))),
        ):
            ET.SubElement(item, key).text = value

    follow = (
        '<section id="follow-updates" aria-labelledby="follow-updates-title">'
        '<h2 id="follow-updates-title">Follow the Studio Journal</h2>'
        '<ul>'
        f'<li><a href="{FEED}">Official RSS feed</a></li>'
        '<li><a href="https://michael-lambert-studio-journal.blogspot.com/">Blogger</a></li>'
        '<li><a href="https://3ichael7ambertjournal.wordpress.com/latest-from-the-studio-journal/">WordPress</a></li>'
        '<li><a href="https://rssamp.com/michael-lambert-studio-journal">RSSAmp</a></li>'
        '<li><a href="https://flipboard.com/@michaellamb2026/3ichael-7ambert-studio-journal-9njjmncfy">Flipboard</a></li>'
        '</ul></section>'
    )
    page(output, PATH, TITLE, DESCRIPTION,
         f'<h1>{TITLE}</h1><p>{DESCRIPTION}</p><p><a href="{FEED}">Subscribe via RSS</a></p>'
         + ''.join(entries) + follow, css)
    ET.ElementTree(rss).write(output / FEED.lstrip('/'), encoding='utf-8', xml_declaration=True)
    return routes
