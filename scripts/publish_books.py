"""Build the bookshelf, book detail pages, and the dedicated RSS feed."""
from html import escape
import json
import re
from urllib.parse import urlsplit
import xml.etree.ElementTree as ET

from book_discovery import enrich, book_schema, catalog_schema
from publish_releases import BOOK_DETAILS, PHOTO_EDITIONS

BOOK_FEED = '/books/rss.xml'
AMAZON_AUTHOR = 'https://www.amazon.com/stores/3ichael-7ambert/author/B0D1BRKGJQ'
STORE_MARKS = {
    'Amazon': 'amazon', 'Apple Books': 'apple', 'Barnes & Noble': 'barnes',
    'Walmart': 'walmart', 'Hoopla': 'hoopla', 'Bookshop.org': 'bookshop',
    'Kobo': 'kobo', 'Readings': 'readings', 'Google Books': 'google',
    'IngramSpark': 'ingram', 'ThriftBooks': 'thriftbooks', 'AbeBooks': 'abebooks',
}
LEGACY_SLUGS = {
    'book-2': 'memorandum-in-a-cruet', 'book-5': 'my-drawings-from-inktober-2023',
    'book-6': 'inktober-2023', 'book-7': 'portraitography-inkd-artistry-of-the-female-figure',
    'book-8': 'the-artwork-of-3ichael-7ambert', 'book-9': 'plastic-photography-in-my-own-world',
    'book-10': 'spread-love-like-wildfire-sheet-music-and-guitar-tablature',
    'book-11': 'the-artwork-of-3ichael-7ambert',
}
READING_GROUPS = (
    ('marks-that-speak', 'pattern-and-pulse', 'pixels-at-play', 'beyond-the-surface'),
    ('mister-mikey', 'carmen-melatonin', 'figure-every-figure-has-a-story', 'dillingham-issue-1'),
    ('deadsexymikey-portraits', 'deadsexymikey', 'deadsexymikey-face-1-001', 'portraitography-2026'),
    ('penpals-book-1', 'penpals-the-midnight-makeover', 'riggins-a-place-for-the-small-things'),
    ('snowlight-book-1', 'odonis-orphane-the-unwritten-line', 'klay-karts-the-unfinished-circuit'),
    ('collision-course-the-space-between', 'xero-temple-comics', 'ex-can-spray-the-great-lid-off'),
    ('hope-and-despair-the-cruet', 'memorandum-in-a-cruet', 'deathwish-the-hour-that-would-never-end'),
    ('water-and-its-reflections', 'where-the-light-falls', 'between-places', 'water-and-light'),
    ('inside-the-bloom', 'small-worlds', 'earth-in-detail', 'plastic-photography-macrocosm'),
    ('colorado-sunrise', 'just-in-case', 'midwest-sunset'),
    ('the-artwork-of-3ichael-7ambert', 'artist-statement', 'portraitography-2026',
     'portraitography-inkd-artistry-of-the-female-figure'),
    ('memorandum-in-a-cruet', 'memorandum-in-a-cruet-the-forbidden-chronicles',
     'memorandum-in-a-cruet-tears-of-resilience', 'memorandum-in-a-cruet-deluxe'),
    ('inktober-2023', 'inktober-2024-a-journey-through-perspective', 'inktober-2025'),
)


def book_slug(title):
    title = title.split(' (The Art of 3ichael 7ambert)')[0]
    return re.sub(r'[^a-z0-9]+', '-', title.lower().replace("'", '').replace('’', '')).strip('-')


def add_links(book, links):
    seen = {link['url'] for link in book['links']}
    for link in links:
        parsed = urlsplit(link['url'])
        if parsed.scheme != 'https' or not parsed.hostname:
            raise ValueError(f'Invalid book listing {link["url"]}')
        if link['url'] not in seen:
            book['links'].append(link)
            seen.add(link['url'])


def load_books(root, output, reader_summaries):
    books = {}

    def entry(slug, title, category):
        if not re.fullmatch(r'[a-z0-9]+(?:-[a-z0-9]+)*', slug):
            raise ValueError(f'Invalid book slug {slug}')
        return books.setdefault(slug, {
            'slug': slug, 'title': title, 'category': category,
            'links': [], 'covers': [], 'description': '',
        })

    for item in json.loads((root / 'data/amazon-books.json').read_text(encoding='utf-8')):
        title = item['title'].split(' (The Art of 3ichael 7ambert)')[0]
        slug = item.get('slug', book_slug(title))
        book = entry(slug, title, item['category'])
        book['description'] = book['description'] or item.get('description', '')
        editions = item['editions']
        for edition in editions:
            if not re.fullmatch(r'[A-Z0-9]{10}', edition['id']):
                raise ValueError(f'Invalid Amazon identifier {edition["id"]}')
        if editions:
            cover = f'/assets/media/books/{editions[0]["id"]}.webp'
            if (output / cover.lstrip('/')).is_file() and cover not in book['covers']:
                book['covers'].append(cover)
        add_links(book, [
            {'label': 'Amazon', 'format': edition.get('format', ''),
             'url': f'https://www.amazon.com/dp/{edition["id"]}'}
            for edition in editions
        ])
        add_links(book, item.get('links', []))

    for item in json.loads((root / 'data/books.json').read_text(encoding='utf-8')):
        ident = item['id']
        slug = LEGACY_SLUGS.get(ident, ident if not ident.startswith('book-') else book_slug(item['title']))
        book = entry(slug, item['title'], item['category'])
        book['description'] = book['description'] or item['description']
        cover = f'/assets/media/{ident}-480.webp'
        if (output / cover.lstrip('/')).is_file() and (not book['covers'] or ident in BOOK_DETAILS):
            book['covers'].insert(0, cover)
        add_links(book, [
            {**link, 'label': {'Publisher shop': 'IngramSpark', 'Google Play': 'Google Books'}.get(link['label'], link['label'])}
            for link in item['links']
            if not (link['label'] == 'Amazon' and any(x['label'] == 'Amazon' for x in book['links']))
        ])
        if item.get('film'):
            book['film'] = item['film']
        if slug in BOOK_DETAILS:
            description, label, url, related, related_label = BOOK_DETAILS[slug]
            book.update(description=description, related=(related, related_label))
            if url:
                add_links(book, [{'label': label, 'url': url}])

    for edition in json.loads((output / 'reader/editions.json').read_text(encoding='utf-8')):
        ident = edition['id']
        slug = LEGACY_SLUGS.get(ident, ident)
        # The reader's established short URLs also identify the print catalog records.
        catalog_slug = book_slug(edition['title'])
        if slug != catalog_slug and catalog_slug in books and slug not in books:
            books[slug] = books.pop(catalog_slug)
            books[slug]['slug'] = slug
        book = entry(slug, edition['title'], edition.get('category', 'Photography'))
        book['reader'] = edition
        book['description'] = reader_summaries.get(ident, book['description'])
        if ident in PHOTO_EDITIONS:
            isbn, format_name, book['description'] = PHOTO_EDITIONS[ident]
            add_links(book, [{
                'label': 'Readings', 'format': format_name,
                'url': f'https://www.readings.com.au/product/{isbn}/plastic-photography--michael-andrew-lambert--2026--{isbn}',
            }])
    for slug, links in json.loads((root / 'data/edition-links.json').read_text(encoding='utf8')).items():
        add_links(books[slug], links)
    for comic in json.loads((root / 'data/studio-books.json').read_text(encoding='utf8')):
        ident = comic['id']
        slug = {'moly-bart-skid':'moly-bart-skid-the-heart-under-the-mountain',
                'mikeyland':'mikeyland-an-inked-odyssey', 'kingdom-kitty':'kingdom-kitty-the-unwritten-door',
                'deathwish':'deathwish-therapy'}.get(ident, book_slug(comic['title']))
        book = entry(slug, comic['title'], 'Comics')
        book['reader'] = dict(comic, studio=True)
        book['covers'].insert(0,'https://www.drunkyetistudio.com/comics/reader/covers/' + ident + '.webp')
    for slug, book in books.items():
        # Keep the print artwork on the shelf even when the digital interior starts with a title leaf.
        cover = '/assets/media/edition-covers/' + slug + '.webp'
        if (output / cover.lstrip('/')).is_file():
            book['covers'].insert(0,cover)
    # Keep volume-specific print listings, with links into the collected web edition.
    artwork = 'the-artwork-of-3ichael-7ambert'
    collection = books[artwork]['reader']
    starts = {name: n for n, name in collection['contents']}
    first_sections = {
        'the-complete-collection': 'Opening pages', 'volumes-1-2-3-4-5-6': 'Opening pages',
        'volumes-1-2-3': 'Volume I', 'volumes-4-5-6': 'Volume IV',
        'volumes-i-ii': 'Volume I', 'volumes-iii-iv': 'Volume III', 'volumes-v-vi': 'Volume V',
        **{'volume-' + v.lower(): 'Volume ' + v for v in ('II', 'III', 'IV', 'V', 'VI')},
    }
    for suffix, section in first_sections.items():
        books[artwork + '-' + suffix]['reader'] = dict(collection, start=starts[section])
    enrich(root, books)
    return books


def route_for(book):
    return f'/books/{book["slug"]}/'


def cover_for(book):
    if book['covers']:
        return book['covers'][0]
    if 'reader' in book and not book['reader'].get('text'):
        return f'/reader/pages/{book["reader"]["id"]}/1.webp'
    return ''


def cover_image(book, *, card=False):
    cover = cover_for(book)
    if not cover:
        return ''
    alt = '' if card else 'Cover or opening page of ' + book['title']
    return (f'<img src="{cover}" width="240" height="320" alt="{escape(alt, quote=True)}" '
            f'{"loading=lazy " if card else ""}decoding="async">')


def retailer_links(book):
    if not book['links']:
        return ''
    items = []
    for link in book['links']:
        label = link['label']
        mark = STORE_MARKS.get(label)
        logo = (f'<img src="/assets/media/books/store-{mark}.webp" width="20" height="20" '
                'alt="" loading="lazy">' if mark else '')
        detail = f'<small>{escape(link["format"])}</small>' if link.get('format') else ''
        items.append(f'<li><a href="{escape(link["url"], quote=True)}">{logo}'
                     f'<span>{escape(label)}{detail}</span></a></li>')
    return '<h2>Find an edition</h2><ul class="book-retailers">' + ''.join(items) + '</ul>'


def reader_section(book):
    if 'reader' not in book:
        return '', ''
    edition = book['reader']
    ident, pages = edition['id'], edition['pages']
    url = ('https://www.drunkyetistudio.com/comics' if edition.get('studio') else '') + f'/reader/?book={ident}'
    if 'start' in edition:
        start = edition['start']
        button = f'<p><a class="button" href="{url}&amp;page={start}">Read in the complete collection</a></p>'
        return button, (f'<p>Opens on page {start} of the {pages}-page collection. '
                        'Choose Volumes to switch sections. Print pagination may differ.</p>')
    button = (f'<p><a class="button" href="{url}">Read online</a> '
              f'<span>{pages:,} pages</span></p>')
    if edition.get('studio'):
        return button, '<p>This edition opens in the Drunk Yeti comic reader.</p>'
    if ident == 'fl-studio-from-first-beat-to-finished-track':
        return button, '<p>Text edition with 30 chapters and an alphabetical guide to 140 tools. Print illustrations are omitted.</p>'
    if edition.get('text'):
        return button, '<p>Adjust the type size and jump to a chapter in the reader.</p>'
    preview = ''.join(
        f'<a href="{url}&amp;page={number}"><img src="/reader/pages/{ident}/{number}.webp" '
        f'width="240" height="320" loading="lazy" decoding="async" alt="Read from page {number}">'
        f'<span>Page {number}</span></a>'
        for number in (2, 5, 9) if number <= pages
    )
    return button, '<h2>Inside the book</h2><div class="book-previews">' + preview + '</div>'


def related_links(book, books):
    links = []
    for group in READING_GROUPS:
        if book['slug'] in group:
            links.extend((route_for(books[slug]), books[slug]['title'])
                         for slug in group if slug != book['slug'] and slug in books)
    if 'related' in book:
        links.append(book['related'])
    if not links:
        return ''
    items = ''.join(f'<li><a href="{url}">{escape(label)}</a></li>' for url, label in links)
    music = {
        'mister-mikey': ('mister-mikeys-music-box-2024', 'Mister Mikey’s Music Box'),
        'hope-and-despair-the-cruet': ('hope-and-despair-ii-2018', 'Hope and Despair II'),
        'memorandum-in-a-cruet': ('memorandum-in-a-cruet-dx-2017', 'Memorandum in a Cruet [DX]'),
    }.get(book['slug'])
    listening = f'<p>Listen to <a href="/music/releases/{music[0]}/">{music[1]}</a></p>' if music else ''
    return (f'<h2>Related reading</h2><ul>{items}</ul>{listening}'
            '<p><a href="/books/reading-guide/">Find more books by subject</a></p>')


def write_feed(output, books, origin):
    media = 'http://search.yahoo.com/mrss/'
    atom = 'http://www.w3.org/2005/Atom'
    ET.register_namespace('media', media)
    ET.register_namespace('atom', atom)
    rss = ET.Element('rss', version='2.0')
    channel = ET.SubElement(rss, 'channel')
    ET.SubElement(channel, 'title').text = '3ichael 7ambert · Books'
    ET.SubElement(channel, 'link').text = origin + '/books/'
    ET.SubElement(channel, 'description').text = 'Books by 3ichael 7ambert and comics from Drunk Yeti Studio.'
    ET.SubElement(channel, 'language').text = 'en-US'
    ET.SubElement(channel, f'{{{atom}}}link', rel='self', type='application/rss+xml', href=origin + BOOK_FEED)
    for book in books.values():
        item = ET.SubElement(channel, 'item')
        address = origin + route_for(book)
        ET.SubElement(item, 'title').text = book['title']
        ET.SubElement(item, 'link').text = address
        ET.SubElement(item, 'guid', isPermaLink='true').text = address
        ET.SubElement(item, 'category').text = book['category']
        ET.SubElement(item, 'description').text = book['description'] or f'{book["title"]} by 3ichael 7ambert.'
        if cover := cover_for(book):
            ET.SubElement(item, f'{{{media}}}thumbnail', url=cover if cover.startswith('https:') else origin + cover)
    ET.ElementTree(rss).write(output / BOOK_FEED.lstrip('/'), encoding='utf-8', xml_declaration=True)


def install_books(root, output, page, css, origin, author, author_id, reader_summaries):
    books = load_books(root, output, reader_summaries)
    ordered = sorted(books.values(), key=lambda book: ('reader' not in book, book['title'].casefold()))
    cards = []
    for book in ordered:
        title = escape(book['title'])
        category = escape(book['category'])
        credit = book.get('credit', author)
        description = book['description'] or f'{book["title"]} by {credit.rstrip(".")}.'
        cover = cover_for(book)
        read, preview = reader_section(book)
        route = route_for(book)
        schema = {'@context': 'https://schema.org', '@type': 'Book', 'name': book['title'],
                  'genre': book['category'], 'description': description, 'url': origin + route,
                  'author': {'@type': 'Person', '@id': author_id, 'name': author}}
        if cover:
            schema['image'] = cover if cover.startswith('https:') else origin + cover
        if 'reader' in book and 'start' not in book['reader']:
            schema['numberOfPages'] = book['reader']['pages']
        cover_markup = cover_image(book)
        detail = f'<p>{escape(book["description"])}</p>' if book['description'] else ''
        variants = book['covers'][1:]
        alternate = ''.join(
            f'<a href="{path}"><img src="{path}" width="160" height="220" loading="lazy" '
            f'alt="Alternate cover of {escape(book["title"], quote=True)}"></a>' for path in variants
        )
        cover_gallery = f'<h2>Across editions</h2><div class="book-previews">{alternate}</div>' if alternate else ''
        film = ''
        if book.get('film'):
            film_url = escape(book['film'], quote=True)
            film = (f'<section aria-labelledby="book-film"><h2 id="book-film">Animated storybook</h2>'
                    f'<p><a class="button" href="{film_url}">Watch {title} on YouTube</a></p></section>')
        content = f'<div><p>{category} · {escape(credit)}</p>{detail}{film}{read}{retailer_links(book)}</div>'
        spread = f'<div class="book-spread">{cover_markup}{content}</div>' if cover_markup else content
        schema = book_schema(book, schema, origin, route, author_id)
        page(output, route, book['title'], description,
             f'<nav aria-label="Breadcrumb"><a href="/">Home</a> / <a href="/books/">Books</a></nav><h1>{title}</h1>'
             f'{spread}{preview}{cover_gallery}{related_links(book, books)}', css,
             schema=schema, **({'image': cover, 'image_alt': 'Cover or opening page of '+book['title']} if cover else {}))
        readable = ' · Read online' if 'reader' in book else ''
        reader = book.get('reader', {})
        ident = '' if 'start' in reader else reader.get('id', '')
        if 'start' in reader:
            readable = ' · In collection'
        cards.append(
            f'<a data-edition="{ident}" class="edition-card" data-release-card data-shelf="{category}" '
            f'data-readable="{str(bool(read)).lower()}" href="{route}">{cover_image(book, card=True)}'
            f'<span>{title}</span><small>{category}{readable}</small></a>'
        )
    shelves = sorted({book['category'] for book in ordered})
    options = ''.join(f'<option>{escape(shelf)}</option>' for shelf in shelves)
    count = sum('reader' in book for book in ordered)
    title = 'Books by Michael Lambert & Drunk Yeti comics'
    description = (f'Browse {len(ordered)} books and comics, with {count} available to read online. '
                   'Explore photography, art, memoirs, poetry, graphic novels and music guides.')
    page(output, '/books/', title, description,
         '<h1>Books</h1><p class="page-intro">Graphic memoirs, art and photography collections, poetry, '
         'and practical guides from 3ichael 7ambert alongside comics from Drunk Yeti Studio.</p>'
         '<nav class="book-catalog-nav" aria-label="Bookshelf links">'
         '<a class="button" href="/books/reading-guide/">Reading guide</a>'
         f'<a href="{BOOK_FEED}">Subscribe to books RSS</a>'
         f'<a href="{AMAZON_AUTHOR}">Amazon author page</a>'
         '<a href="https://www.hoopladigital.com/publisher/3ichael-7ambert/10216095048/titles">Hoopla library catalog</a></nav>'
         '<details class="books-elsewhere"><summary>More booksellers and libraries</summary><nav class="book-catalog-nav">'
         '<a href="https://www.goodreads.com/author/list/40770710.Michael_Andrew_Lambert">Goodreads</a>'
         '<a href="https://www.foyles.co.uk/author/4166670/3ichael-7ambert">Foyles</a>'
         '<a href="https://www.thriftbooks.com/a/michael-andrew-lambert/6908025/">ThriftBooks</a>'
         '<a href="https://www.abebooks.com/book-search/author/michael-andrew-lambert/">AbeBooks</a>'
         '<a href="https://www.thenile.com.au/author/michael-andrew-lambert">The Nile</a>'
         '<a href="https://www.buscalibre.us/libros/autor/michael-andrew-lambert">Buscalibre</a>'
         '</nav></details><div class="resume-book" hidden></div>'
         '<div class="book-filters" data-book-filters hidden>'
         '<label>Find a book <input type="search" data-release-search></label>'
         f'<label>Subject <select data-book-shelf><option value="">All subjects</option>{options}</select></label>'
         '<label><input type="checkbox" data-book-readable> Read online</label></div>'
         f'<p role="status" data-release-status>{len(ordered)} books · {count} readable online</p>'
         f'<div class="edition-grid">{"".join(cards)}</div>', css,
         schema=catalog_schema(ordered,origin,title,description))
    write_feed(output, books, origin)
    return ['/books/', *(route_for(book) for book in ordered)]
