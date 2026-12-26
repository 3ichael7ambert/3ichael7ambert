"""Build the public sketchbook chapters, media watch pages, and crawl indexes."""
from hashlib import sha256
from urllib.parse import urlencode
from html import escape
import json
import re
import shutil
import xml.etree.ElementTree as ET

from bs4 import BeautifulSoup

from publish_client_pages import CONTACT, EMAIL, WORK, install_client_pages
from publish_tours import install_tours
from publish_worlds import install_worlds
from publish_reading_guide import install_reading_guide
from publish_releases import install_discography
from listening import records
from music_discovery import install_releases, listing_schema
from publish_books import BOOK_FEED, install_books
from publish_creative_tools import BRUSHES, FONTS, GREEN_SCREEN, MEDIA, SOUNDFONTS, TOOLS, install_creative_tools
from publish_portfolio import install_portfolio
from publish_press import install_press
from press_downloads import build_press_downloads, editorial_section
from publish_journal import FEED, install_journal
from publish_feeds import install_feeds
from publish_studio import install_studio, theme_control, featured_cards

ORIGIN = 'https://3ichael7ambert.com'
AUTHOR = 'Michael Andrew Lambert Jr.'
BYLINE = '3ichael 7ambert'
PROFILE = ORIGIN + '/#michael-lambert'
PORTRAIT = '/assets/media/identity-480.webp'
DEFAULT_SHARE = MEDIA + 'sketchbook-share.jpg'
SITEMAP_NS = 'http://www.sitemaps.org/schemas/sitemap/0.9'
VIDEO_NS = 'http://www.google.com/schemas/sitemap-video/1.1'
HOME_DESCRIPTION = ('The living sketchbook of Michael Andrew Lambert Jr. (3ichael 7ambert). '
                    'Explore art, books, music, games, creative tools and professional services.')
CHAPTERS = (
    ('introduction', 'Cover'),
    ('design', 'Art & photography'),
    ('games', 'Games'),
    ('music', 'Music & visualizers'),
    ('book', 'Books'),
    ('clothing', 'Store'),
    ('background', 'About & skills'),
    ('contact', 'Contact'),
)
FOLIOS = (('/explore/', 'Explore'), ('/art/', 'Art'), ('/play/', 'Play'), ('/books/', 'Books'),
          ('/worlds/', 'Worlds'), ('/music/', 'Music'), (TOOLS, 'Creative tools'), ('/store/', 'Shop'),
          ('/journal/', 'Journal'), ('/about/', 'About'), ('/press/', 'Press'), ('/skills/', 'Skills'),
          (WORK, 'Services'), (CONTACT, 'Contact'))
BOOK_SUMMARIES = {
    'book-2': 'A collection of poems and reflections by 3ichael 7ambert.',
    'book-6': 'Drawings from the 2023 Inktober project, gathered in a single illustrated volume.',
    'book-11': 'An extended collection of artwork by 3ichael 7ambert, spanning traditional and digital media.',
    'a-world-within': 'The Plastic Photography series explores image-making through perspective and scale.',
    'after-dark': 'A Plastic Photography collection centered on light and darkness after sunset.',
    'color-studies': 'A Plastic Photography collection that traces the relationships between colors.',
    'lines-in-shape': 'A Plastic Photography collection exploring the lines, silhouettes and shapes within a frame.',
    'nature-recreated': 'A Plastic Photography collection that reshapes familiar views of nature.',
    'quiet-moments': 'A Plastic Photography collection that lingers on quiet subjects and scenes.',
    'seasons-of-change': 'A Plastic Photography collection that follows changes in the natural world through the seasons.',
    'selected-works': 'A selection from the Plastic Photography series by 3ichael 7ambert.',
    'the-early-years': 'Early work from the Plastic Photography series by 3ichael 7ambert.',
    'water-and-light': 'A Plastic Photography collection centered on water, reflections and changing light.',
}


def markup(value):
    return json.dumps(value, ensure_ascii=False, separators=(',', ':')).replace('<', '\\u003c')


def nav(items):
    return ''.join(f'<a href="{escape(url, quote=True)}">{escape(label)}</a>' for url, label in items)


def seo_fields(title, description, path, image=DEFAULT_SHARE, image_alt=None):
    address = ORIGIN + path
    image_url = image if image.startswith('https://') else ORIGIN + image
    fields = [('description', description), ('og:type', 'website'), ('og:site_name', BYLINE),
              ('og:title', title), ('og:description', description), ('og:url', address),
              ('og:image', image_url), ('robots', 'max-image-preview:large'),
              ('twitter:card', 'summary_large_image'), ('twitter:title', title),
              ('twitter:description', description), ('twitter:image', image_url)]
    if image == DEFAULT_SHARE:
        image_alt = 'A living sketchbook by 3ichael 7ambert, with an original color illustration'
    if image_alt:
        fields.extend((('og:image:alt', image_alt), ('twitter:image:alt', image_alt)))
    if image.startswith(MEDIA) and image.endswith('-share.jpg'):
        fields.extend((('og:image:width', '1200'), ('og:image:height', '630'), ('og:image:type', 'image/jpeg')))
    return fields


def canonical_meta(title, description, path, image, image_alt):
    tags = ''.join(
        f'<meta {"property" if key.startswith("og:") else "name"}="{key}" content="{escape(value, quote=True)}">'
        for key, value in seo_fields(title, description, path, image, image_alt)
    )
    return f'<link rel="canonical" href="{ORIGIN}{path}">{tags}'


def page(output, path, title, description, body, css, *, image=DEFAULT_SHARE, image_alt=None, kind='folio',
         schema=None, indexable=True):
    full_title = f'{title} | {BYLINE}'
    if BYLINE in title or (path.startswith('/music/') and 'A Rocket’s Intensity' in title):
        full_title = title
    if not schema and indexable:
        schema = {'@context':'https://schema.org','@type':'WebPage','url':ORIGIN+path,
                  'name':title,'description':description,'inLanguage':'en'}
    structured = f'<script type="application/ld+json">{markup(schema)}</script>' if schema else ''
    shared_sheet = '' if css.startswith('/assets/sketchbook.css') else '<link rel="stylesheet" href="/assets/sketchbook.css">'
    menu = ''.join(
        f'<a href="{url}"{" aria-current=page" if path == url else ""}>{escape(label)}</a>'
        for url, label in (('/', 'Cover'), *FOLIOS)
    )
    books_feed = (f'<link rel="alternate" type="application/rss+xml" title="3ichael 7ambert · Books" '
                  f'href="{ORIGIN}{BOOK_FEED}">') if path.startswith('/books/') else ''
    studio_css = versioned(output, 'studio.css')
    studio_js = versioned(output, 'studio.js')
    metadata = canonical_meta(full_title, description, path, image, image_alt)
    if not indexable:
        metadata = metadata.replace('content="max-image-preview:large"', 'content="noindex,follow"')
    document = f'''<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<title>{escape(full_title)}</title>{metadata}
<link rel="alternate" type="application/rss+xml" title="Michael Lambert · Studio Journal" href="{ORIGIN}{FEED}">{books_feed}
<link rel="icon" href="{PORTRAIT}"><link rel="stylesheet" href="/assets/site.css">
{shared_sheet}<link rel="stylesheet" href="{css}"><link rel="stylesheet" href="{studio_css}">
<script src="{versioned(output, 'theme-init.js')}"></script><script defer src="{studio_js}"></script>{structured}
</head><body class="{kind}-page">
<a class="skip-link" href="#main">Skip to content</a>
<header class="masthead"><a href="/" class="wordmark">3ichael <span>7ambert</span><small>THE LIVING SKETCHBOOK</small></a>{theme_control()}</header>
<nav class="section-nav" aria-label="Sketchbook chapters">{menu}</nav>
<main id="main"><article class="chapter">{body}</article></main>
<footer>{nav((('/', 'Back to the sketchbook'), (CONTACT, 'Contact')))}</footer></body></html>'''
    destination = output / path.strip('/') / 'index.html'
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(document, encoding='utf-8')


SOUNDCLOUD_PROFILE = 'https://soundcloud.com/odonisorphane'
ROCKETS_MUSIC_PATH = '/music/a-rockets-intensity/'
ROCKETS_EPK_PATH = '/music/a-rockets-intensity/epk/'
ROCKETS_PROFILES = (
    ('Apple Music', 'https://music.apple.com/us/artist/a-rockets-intensity/576515896'),
    ('Spotify', 'https://open.spotify.com/artist/0rWENRqbBZZK4RxUu8Q7CP'),
    ('SoundCloud', SOUNDCLOUD_PROFILE),
    ('YouTube', 'https://www.youtube.com/arocketsintensity'),
    ('Mondosonic artist profile', 'https://mondosonic.org/artiste/a-rocket-s-intensity'),
)
MONDOSONIC_INSTRUMENTAL = 'https://mondosonic.org/en/chaine/instrumental'
FRIHYLLA_FEATURE = 'https://frigitt.no/fellesskap/#frihylla'
FRIHYLLA_TRACK = SOUNDCLOUD_PROFILE + '/yin-and-yang-instrumental'
ROCKETS_SELECTED_RELEASES = (
    ('Ancestors (Act I)', 'https://music.apple.com/us/album/ancestors-act-i/1797899215'),
    ('Ancestors (Act II)', 'https://music.apple.com/us/album/ancestors-act-ii/1797655214'),
    ('Ancestors (Act III)', 'https://music.apple.com/us/album/ancestors-act-iii/1797604784'),
    ('Auxillary', 'https://music.apple.com/us/album/auxillary-single/1825590766'),
    ('To The Stars… (Demos, Odds and Ends)', 'https://music.apple.com/us/album/to-the-stars-demos-odds-and-ends/1796477589'),
    ('Spread Love Like Wildfire (PX) [Instrumental Version]',
     'https://music.apple.com/us/album/spread-love-like-wildfire-px-instrumental-version/1712652981'),
    ('An Orchestral Tribute to Blink 182 (Volume II)',
     'https://music.apple.com/us/album/an-orchestral-tribute-to-blink-182-volume-ii/1741582657'),
    ('The Paper Arcade', 'https://music.apple.com/us/album/the-paper-arcade/1687538521'),
)
ROCKETS_RELEASES = (
    ('Spread Love Like Wildfire DX', 'spread-love-like-wildfire-dx', 31, 2337129651),
    ('Spread Love Like Wildfire (Instrumental)', 'spread-love-like-wildfire', 27, 2337129741),
    ('Leviticus Longevity / Pagan Interlude', 'leviticus-longevity-pagan', 2, 2337128871),
    ('Spread Love Like Wildfire', 'a-rockets-intensity-spread', 19, 2370895),
)


def frihylla_feature():
    return (f'<p><a href="{FRIHYLLA_FEATURE}">Frigitt · Frihylla</a> (Norway) selected A Rocket’s Intensity '
            'for its independent music showcase, highlighting Michael Lambert’s instrumental, electronic and game soundtrack work. '
            f'Featured track: <a href="{FRIHYLLA_TRACK}">Yin &amp; Yang (Instrumental)</a>.</p>')


def publish_rockets_epk(output, css):
    title = 'A Rocket’s Intensity'
    bio = ('A Rocket’s Intensity is the solo recording project of Denver-based producer Michael Lambert, '
           'also known as 3ichael 7ambert. His catalog spans instrumental rock, electronic music, '
           'orchestral arrangements, and original game soundtracks.')
    artwork = '/assets/media/music-0-640.webp'
    contact = 'mailto:mlambertbusiness@gmail.com?subject=A%20Rocket%27s%20Intensity%20EPK'
    profiles = ' · '.join(f'<a href="{url}">{escape(name)}</a>' for name, url in ROCKETS_PROFILES)
    release_links = ''.join(
        f'<li><a href="{SOUNDCLOUD_PROFILE}/sets/{slug}">{escape(name)}</a></li>'
        for name, slug, _, _ in ROCKETS_RELEASES[:2]
    )
    track = SOUNDCLOUD_PROFILE + '/a-rockets-intensity-cityscape'
    facts = ('A ROCKET’S INTENSITY — MUSIC PRESS KIT\n\nARTIST BIO\n' + bio +
             '\n\nSELECTED LISTENING\nCityscape Catalysm: ' + track + '\n' +
             '\n'.join(name + ': ' + url for name, url in ROCKETS_SELECTED_RELEASES if 'Tribute' not in name) +
             '\n\nOFFICIAL PROFILES\n' + '\n'.join(name + ': ' + url for name, url in ROCKETS_PROFILES) +
             '\n\nRADIO\nMondosonic Instrumental featured Cityscape Catalysm: ' + MONDOSONIC_INSTRUMENTAL +
             '\n\nEDITORIAL COVERAGE\nFrigitt · Frihylla (Norway), independent music showcase: ' + FRIHYLLA_FEATURE +
             '\nFeatured track: Yin & Yang (Instrumental): ' + FRIHYLLA_TRACK +
             '\n\nCONTACT\nmlambertbusiness@gmail.com\nPress kit: https://3ichael7ambert.com' + ROCKETS_EPK_PATH +
             '\nSuggested credit: A Rocket’s Intensity / Michael Lambert. This kit is for the recording project, not the similarly named video game.')
    downloads = build_press_downloads(output, ROCKETS_EPK_PATH, 'a-rockets-intensity-press-kit', facts,
        [(artwork, 'a-rockets-intensity-artwork.webp', 'Official project artwork — A Rocket’s Intensity / Michael Lambert.'),
         ('/assets/media/identity-480.webp', 'michael-lambert-portrait.webp', 'Producer portrait — 3ichael 7ambert.')])
    player = escape('https://w.soundcloud.com/player/?' + urlencode({
        'url': track, 'auto_play': 'false', 'show_comments': 'false',
        'show_reposts': 'false', 'show_teaser': 'false',
    }), quote=True)
    page(
        output, ROCKETS_EPK_PATH, title + ' Electronic Press Kit',
        'Official A Rocket’s Intensity music press kit: Denver producer Michael Lambert’s bio, listening links, Frigitt Frihylla showcase, radio feature, credited editorial artwork and downloadable EPK.',
        '<p class="eyebrow">Electronic press kit · Denver, Colorado</p>'
        f'<h1>{title}</h1>'
        f'<div class="apparel-feature"><img src="{artwork}" alt="A Rocket’s Intensity artwork">'
        f'<div><h2>Artist bio</h2><p>{bio}</p>'
        '<p><em>Spread Love Like Wildfire</em> is available in both DX and instrumental editions. '
        'Lambert produced and published both editions. His soundtrack work includes '
        '<em>Hover Rancher</em>, and his collaborative releases include the three-act <em>Ancestors</em>.</p>'
        f'<p><a class="button" href="{contact}">Contact for press and radio</a></p></div></div>'
        + downloads + editorial_section('A Rocket’s Intensity / Michael Lambert.') +
        '<p>This EPK introduces the recording project. For the separate video game, visit <a href="https://www.drunkyetistudio.com/games/rockets-intensity/">the Drunk Yeti Studio game page</a>.</p>'
        '<section><h2>Featured music</h2><p>Start with the instrumental rock track “Cityscape Catalysm.”</p>'
        f'<iframe title="SoundCloud player for Cityscape Catalysm" src="{player}" width="100%" height="166" '
        'loading="lazy" style="display:block;border:0"></iframe>'
        f'<ul><li><a href="{track}">Cityscape Catalysm on SoundCloud</a></li>{release_links}'
        '<li><a href="https://www.youtube.com/watch?v=O8DT6mpUThA">Spread Love Like Wildfire [DX] Ultramix</a></li>'
        '<li><a href="https://store.steampowered.com/app/4079850/Hover_Rancher_Soundtrack/">Hover Rancher Soundtrack</a></li>'
        '</ul></section>'
        '<section><h2>Radio</h2><p>Mondosonic featured “Cityscape Catalysm” on its Instrumental channel. '
        f'<a href="{MONDOSONIC_INSTRUMENTAL}">Listen to Mondosonic Instrumental</a>.</p></section>'
        '<section><h2>Media and contact</h2>'
        + frihylla_feature() +
        '<p><a href="https://www.darkfaery-subculture.com/a-rockets-intensity-building-worlds-out-of-sound-an-interview-with-michael-lambert/">Darkfaery Subculture Magazine: Building Worlds Out of Sound</a> — an interview on A Rocket’s Intensity and game soundtracks.</p>'
        f'<p><a href="{artwork}" download="a-rockets-intensity-artwork.webp">Download artist artwork (WebP)</a> · <a href="/assets/media/identity-480.webp" download="michael-lambert-portrait.webp">Download producer portrait</a></p>'
        f'<p>For interviews, airplay, and media assets, email <a href="{contact}">mlambertbusiness@gmail.com</a>.</p>'
        f'<p>{profiles}</p><p><a href="{ROCKETS_MUSIC_PATH}">Explore the full listening room</a> · <a href="/press/">Michael Lambert artist press kit</a></p></section>',
        css, image=artwork, schema={
            '@context': 'https://schema.org', '@type': 'ProfilePage',
            'url': ORIGIN + ROCKETS_EPK_PATH,
            'mainEntity': {'@type': 'MusicGroup', 'name': title, 'description': bio,
                           'image': ORIGIN + artwork, 'sameAs': [url for _, url in ROCKETS_PROFILES]},
        },
    )
    return ROCKETS_EPK_PATH


def publish_rockets_music(output, css):
    cards = []
    albums = []
    for title, slug, count, playlist_id in ROCKETS_RELEASES:
        url = f'{SOUNDCLOUD_PROFILE}/sets/{slug}'
        query = urlencode({'url': f'https://api.soundcloud.com/playlists/{playlist_id}',
                           'auto_play': 'false', 'visual': 'false',
                           'show_teaser': 'false', 'show_artwork': 'true'})
        player = escape(f'https://w.soundcloud.com/player/?{query}', quote=True)
        label = escape(title, quote=True)
        cards.append(
            f'<section><h2>{label}</h2><p>{count} tracks · '
            f'<a href="{url}">Open {label} on SoundCloud</a></p>'
            f'<iframe title="SoundCloud player for {label}" src="{player}" '
            'width="100%" height="390" loading="lazy" allow="autoplay; encrypted-media" '
            'style="display:block;max-width:100%;border:0"></iframe></section>'
        )
        albums.append({'@type': 'MusicAlbum', 'name': title, 'numTracks': count, 'url': url})
    profiles = ' · '.join(f'<a href="{url}">{escape(name)}</a>' for name, url in ROCKETS_PROFILES)
    releases = ''.join(
        f'<li><a href="{url}">{escape(title)}</a></li>' for title, url in ROCKETS_SELECTED_RELEASES
    )
    page(
        output, ROCKETS_MUSIC_PATH, 'A Rocket’s Intensity music & discography',
        'Explore Michael Lambert’s A Rocket’s Intensity music project, Frigitt’s Frihylla showcase, Mondosonic radio profile, discography, and SoundCloud listening room.',
        '<p><a href="/music/">← Music &amp; visualizers</a></p>'
        '<h1>A Rocket’s Intensity</h1>'
        '<p class="page-intro">A Rocket’s Intensity is the Denver-based music project of Michael Lambert, '
        'also known as 3ichael 7ambert. The catalog moves between instrumental rock, electronic records, '
        'orchestral arrangements, and game soundtracks.</p>'
        f'<p>{profiles}</p>'
        f'<p><a class="button" href="{ROCKETS_EPK_PATH}">Electronic press kit</a></p>'
        '<p><a class="button" href="https://soundcloud.com/odonisorphane/yin-and-yang-instrumental">'
        'Listen to Yin &amp; Yang (Instrumental) on SoundCloud</a></p>'
        '<section><h2>On the radio</h2><p>Mondosonic picked up “Cityscape Catalysm” for its Instrumental channel. '
        f'<a href="{MONDOSONIC_INSTRUMENTAL}">Listen to Mondosonic Instrumental live</a> or '
        '<a href="https://soundcloud.com/odonisorphane/a-rockets-intensity-cityscape">play the track on SoundCloud</a>.</p></section>'
        '<section><h2>Featured in Frihylla</h2>' + frihylla_feature() + '</section>'
        '<p><a href="#releases">Browse all recordings</a></p>'
        '<section><h2>Selected releases</h2><p>Trace the project from the instrumental editions of '
        '<em>Spread Love Like Wildfire</em> through orchestral arrangements and the three-act '
        '<em>Ancestors</em> collaboration with DeadSexyMikey and 3ichael 7ambert.</p>'
        f'<ul>{releases}</ul><p><a href="/music/discography/">Explore more releases and recording credits</a></p></section>'
        + records('ari') + ''.join(cards),
        css, image='/assets/media/music-0-640.webp', image_alt='A Rocket’s Intensity',
        schema=listing_schema('ari', ORIGIN, {
            '@type':'MusicGroup', '@id':ORIGIN + ROCKETS_MUSIC_PATH + '#artist',
            'name':'A Rocket’s Intensity', 'url':ORIGIN+ROCKETS_MUSIC_PATH,
            'sameAs':[url for _, url in ROCKETS_PROFILES], 'album':albums,
        }),
    )
    return ROCKETS_MUSIC_PATH


def versioned(output, filename):
    return f'/assets/{filename}?v={sha256((output / "assets" / filename).read_bytes()).hexdigest()[:12]}'


def link_element(soup, address, label, css_class=None, page_turn=False):
    link = soup.new_tag('a', href=address)
    if css_class:
        link['class'] = css_class
    if page_turn:
        link['data-page-turn'] = ''
    link.string = label
    return link


def decorate_home(output, css, script):
    homepage = output / 'index.html'
    soup = BeautifulSoup(homepage.read_text(encoding='utf-8'), 'html.parser')
    title = 'Michael Lambert (3ichael 7ambert) | Art, Books, Music & Games'
    soup.title.string = title
    for name, value in seo_fields(title, HOME_DESCRIPTION, '/'):
        attribute = 'property' if name.startswith('og:') else 'name'
        tag = soup.head.find('meta', attrs={attribute: name})
        if tag is None:
            tag = soup.new_tag('meta', attrs={attribute: name})
            soup.head.append(tag)
        tag['content'] = value
    schema = soup.new_tag('script', type='application/ld+json')
    schema.string = markup({
        '@context': 'https://schema.org', '@type': 'ProfilePage', 'url': ORIGIN + '/',
        'name': title, 'description': HOME_DESCRIPTION,
        'isPartOf': {'@type': 'WebSite', '@id': ORIGIN + '/#website', 'url': ORIGIN + '/',
                     'name': BYLINE, 'alternateName': 'Michael Lambert', 'publisher': {'@id': PROFILE}},
        'mainEntity': {
            '@type': 'Person', '@id': PROFILE, 'name': AUTHOR, 'alternateName': ['Michael Lambert', BYLINE],
            'url': ORIGIN + '/', 'image': ORIGIN + PORTRAIT,
            'jobTitle': ['Multimedia artist', 'Author', 'Music producer', 'Software developer'],
            'sameAs': ['https://music.apple.com/us/artist/3ichael-7ambert/653323466', 'https://github.com/3ichael7ambert', 'https://www.behance.net/3ichael7ambert',
                       'https://www.youtube.com/arocketsintensity', 'https://www.amazon.com/author/3ichael7ambert',
                       'https://www.redbubble.com/people/OdonisOrphane/shop',
                       'https://www.fontspace.com/3ichael-7ambert', 'https://www.dafont.com/3ichael-7ambert.d5488',
                       'https://3ichael7ambert.itch.io/', 'https://3ichael7ambert.gumroad.com/'],
        },
    })
    soup.head.append(schema)
    soup.head.append(soup.new_tag('link', rel='stylesheet', href=css))
    soup.head.append(soup.new_tag('script', src=script, defer=True))
    soup.head.append(soup.new_tag('link', rel='stylesheet', href=versioned(output, 'studio.css')))
    soup.select_one('script[src="assets/theme-init.js"]')['src'] = versioned(output, 'theme-init.js')
    soup.body['class'] = [*soup.body.get('class', []), 'home-page']
    pick = BeautifulSoup(theme_control(), 'html.parser').select_one('select')
    del pick['data-studio-theme']
    pick['id'] = 'theme'
    soup.select_one('#theme').replace_with(pick)
    soup.select_one('.wordmark small').string = 'THE LIVING SKETCHBOOK'
    soup.select_one('#settings-toggle').string = 'Weather & effects'
    soup.select_one('#weather option[value="none"]').string = 'Clear'
    soup.select_one('.hero h1').string = 'A living sketchbook.'
    intro = soup.select_one('.hero .lead')
    intro.string = 'I’m Michael Lambert. This is where my drawings, photographs, music, books, and games come together.'
    extra_intro = intro.find_next_sibling('p')
    if extra_intro:
        extra_intro.decompose()
    cover_index = soup.new_tag('ul', attrs={'class': 'sketchbook-index', 'aria-label': 'Explore the sketchbook'})
    soup.head.append(soup.new_tag('link', attrs={
        'rel': 'alternate', 'type': 'application/rss+xml',
        'title': 'Michael Lambert · Studio Journal', 'href': ORIGIN + FEED,
    }))
    soup.head.append(soup.new_tag('link', attrs={
        'rel': 'alternate', 'type': 'application/rss+xml',
        'title': '3ichael 7ambert · Books', 'href': ORIGIN + BOOK_FEED,
    }))
    for url, label in FOLIOS:
        item = soup.new_tag('li')
        item.append(link_element(soup, url, label))
        cover_index.append(item)
    start = soup.new_tag('p', attrs={'class':'journey-start'})
    start.append(link_element(soup, '/explore/visual-journey/', 'Start the visual journey', 'button'))
    start.append(' ')
    start.append(link_element(soup, '/art/panoramas/', 'Explore 360° photography & VR art', 'text-link'))
    start.append(' ')
    start.append(link_element(soup, '#design', 'Browse the sketchbook', 'text-link', page_turn=True))
    hero_actions = soup.select_one('.hero-actions')
    featured_film = hero_actions.select_one('a[href*="QOuSoXL5ups"]')
    if featured_film:
        start.insert(0, ' ')
        start.insert(0, featured_film.extract())
    hero_actions.replace_with(start, cover_index)
    soup.select_one('.chapter-rule').decompose()
    soup.select_one('.section-nav a[href="#background"]')['href'] = '/about/'
    soup.select_one('.section-nav a[href="/about/"]').string = 'About'
    soup.select_one('.section-nav a[href="#design"]')['href'] = '/art/'
    soup.select_one('.section-nav a[href="#music"]').string = 'Music & visualizers'
    soup.select_one('.section-nav a[href="#clothing"]').insert_before(link_element(soup, TOOLS, 'Creative tools'))
    contact_link = soup.select_one('.section-nav a[href="#contact"]')
    contact_link['href'] = CONTACT
    contact_link.insert_before(link_element(soup, WORK, 'Services'))
    artist_links = soup.select_one('#arocketsintensity [aria-label="Artist profiles"]')
    artist_links.insert(0, link_element(soup, ROCKETS_MUSIC_PATH, 'Full artist page', 'text-link'))
    artist_links.insert(1, link_element(soup, ROCKETS_EPK_PATH, 'Electronic press kit', 'text-link'))
    artist_links.append(link_element(soup, ROCKETS_PROFILES[-1][1], ROCKETS_PROFILES[-1][0], 'text-link'))
    artist_links.append(link_element(soup, MONDOSONIC_INSTRUMENTAL, 'Mondosonic Instrumental live', 'text-link'))
    for index, (chapter_id, label) in enumerate(CHAPTERS):
        chapter = soup.find(id=chapter_id)
        chapter['class'] = [*chapter.get('class', []), 'sketchbook-page']
        turn = soup.new_tag('nav', attrs={'class': 'page-turn', 'aria-label': f'Page turns from {label}'})
        if index:
            old_id, old_label = CHAPTERS[index - 1]
            turn.append(link_element(soup, '#' + old_id, '← ' + old_label, page_turn=True))
        if index + 1 < len(CHAPTERS):
            next_id, next_label = CHAPTERS[index + 1]
            turn.append(link_element(soup, '#' + next_id, next_label + ' →', page_turn=True))
        if chapter_id == 'introduction':
            soup.select_one('.hero-copy').append(turn)
        else:
            chapter.append(turn)
    for chapter_id, url, label in (
        ('design', '/art/', 'Explore the art and photography collections →'),
        ('games', 'https://arcade.drunkyetistudio.com/', 'Play Drunk Yeti games in your browser ↗'),
        ('book', '/books/', 'Browse the full book catalog →'),
        ('music', '/music/', 'Listen to releases and watch visualizers →'),
        ('background', '/about/', 'Meet the artist →'),
    ):
        paragraph = soup.new_tag('p', attrs={'class': 'sketchbook-media-link'})
        paragraph.append(link_element(soup, url, label, 'button'))
        chapter = soup.find(id=chapter_id)
        (chapter.select_one('.section-heading') or chapter.find('h2')).insert_after(paragraph)
    tools_showcase = BeautifulSoup(
        '<section class="studio-band"><h3><a href="/creative-tools/">Creative tools</a></h3>'
        '<p>Try original typefaces, hear SoundFonts, see Photoshop brushes in use and test a chroma-key preview.</p>'
        '<div class="section-links"></div></section>', 'html.parser').section
    tool_links = tools_showcase.div
    for url, label in ((FONTS, 'Try the fonts'), (SOUNDFONTS, 'Hear the SoundFonts'),
                       (BRUSHES, 'See the brushes'), (GREEN_SCREEN, 'Try the green-screen preview')):
        tool_links.append(link_element(soup, url, label, 'text-link'))
    soup.select_one('#clothing .section-heading').insert_after(tools_showcase)
    services = BeautifulSoup(
        '<section class="studio-band"><h3><a href="/work/">Services &amp; management</a></h3>'
        '<p>Web design and SEO, logos and content, artist management and booking, editorial outreach, '
        'book publishing support, and illustrated portraits.</p></section>', 'html.parser').section
    soup.select_one('#background h2').insert_after(services)
    contact_chapter = soup.select_one('#contact')
    email = contact_chapter.select_one('.contact-link')
    email['href'] = f'mailto:{EMAIL}'
    email.string = EMAIL
    email.insert_before(link_element(soup, CONTACT, 'Send a project inquiry', 'button'))
    games = soup.select_one('#games .project-grid')
    if games:
        xero = next((card for card in games.find_all('article', recursive=False)
                     if card.find('h3') and card.h3.get_text(strip=True) == 'Xero'), None)
        if xero:
            games.insert(0, xero.extract())
    desk_tools = soup.select_one('#desk-tools')
    soup.select_one('script[src="assets/desk.js"]')['src'] = versioned(output, 'desk.js')
    desk_tools.select_one('[data-tool=clip]').string = 'Move'
    controls = BeautifulSoup("""
<div class="book-controls" hidden>
  <nav class="book-navigation" aria-label="Book controls">
    <button type="button" data-leaf-step="-1" aria-label="Previous page">‹</button>
    <label><span class="sr-only">Chapter</span><select id="book-chapter"></select></label>
    <button type="button" data-leaf-step="1" aria-label="Next page">›</button>
    <button type="button" id="book-layout" aria-pressed="false">Scroll view</button>
    <details class="book-help"><summary>Controls</summary>
      <p>Turn pages with the buttons, a swipe across the page margin, Left or Right, or your gamepad’s bumpers.</p>
      <p>Pencil draws on the page. With the desk focused, use arrow keys and hold Space to draw. Erase removes strokes. Move lets you drag the loose objects or nudge a focused object with the arrow keys. Escape returns to Browse.</p>
      <p>In Sketchbook Run, use the stick or D-pad to move and the bottom face button to jump. Press Start to play or pause.</p>
    </details>
  </nav>
</div>
""", 'html.parser').div
    controls.append(desk_tools.extract())
    soup.main.insert_before(controls)
    desk = soup.select_one('#drawing-desk')
    desk['aria-label'] = 'Sketchbook drawing surface'
    desk.append(BeautifulSoup("""
<button type="button" class="desk-object desk-star" aria-label="Move the loose star" data-object data-x=".73" data-y=".34">✦</button>
<button type="button" class="desk-object desk-ticket" aria-label="Move the Divinity ticket" data-object data-x=".61" data-y=".59">Divinity</button>
<span id="desk-key-point" hidden aria-hidden="true"></span>
""", 'html.parser'))
    desk.select_one('#paperclip').attrs.update({'data-object':'', 'data-x':'.80','data-y':'.24'})
    prompt = BeautifulSoup("""
<details class="book-pocket"><summary>Open the back pocket</summary>
  <p>Two earlier stops in the sketchbook.</p>
  <ul><li><a href="https://github.com/3ichael7ambert/bookoflife">The Book of Life archive</a></li>
      <li><a href="https://github.com/3ichael7ambert/divinity-js">Divinity archive</a></li></ul>
</details>
""", 'html.parser').details
    soup.select_one('#contact').append(prompt)
    homepage.write_text(str(soup), encoding='utf-8')


def video_cards(videos):
    return ''.join(
        f'''<article class="release-card">
<a href="{escape(video['address'], quote=True)}"><img src="{video['thumbnail']}" width="480" height="360" loading="lazy" alt="">
<h2>{escape(video['title'])}</h2></a><p>{escape(video['credit'])} · {escape(video['format'])}</p></article>'''
        for video in videos
    )


def publish_video(output, css, video, parent, parent_label):
    if not re.fullmatch(r'[A-Za-z0-9_-]{11}', video['id']):
        raise ValueError(f'Invalid video ID in {video["title"]}')
    video['thumbnail'] = f'https://i.ytimg.com/vi/{video["id"]}/hqdefault.jpg'
    video['embed'] = f'https://www.youtube-nocookie.com/embed/{video["id"]}'
    schema = None
    if video.get('published'):
        schema = {'@context': 'https://schema.org', '@type': 'VideoObject',
                  'name': video['title'], 'description': video['description'],
                  'thumbnailUrl': video['thumbnail'], 'uploadDate': video['published'], 'embedUrl': video['embed'],
                  'url': ORIGIN + video['address']}
        if video.get('duration'):
            schema['duration'] = video['duration']
    title = escape(video['title'], quote=True)
    release_date = (' · ' + video['published'][:10]) if video.get('published') else ''
    page(output, video['address'], video['title'], video['description'],
         f'<p><a href="{parent}">← {escape(parent_label)}</a></p><h1>{title}</h1>'
         f'<p>{escape(video["credit"])} · {escape(video["format"])}{release_date}</p>'
         f'<iframe class="watch-player" src="{video["embed"]}" title="{title}" '
         'width="1280" height="720" allow="encrypted-media; picture-in-picture; fullscreen" '
         'referrerpolicy="strict-origin-when-cross-origin" allowfullscreen></iframe>'
         f'<p class="page-intro">{escape(video["description"])}</p>'
         f'<a href="https://www.youtube.com/watch?v={video["id"]}">Watch on YouTube ↗</a>', css,
         image=video['thumbnail'], kind='watch', schema=schema)


def install_sketchbook(root, output):
    for filename in ('sketchbook.css', 'sketchbook.js', 'studio.css', 'studio.js', 'listening.js'):
        shutil.copy2(root / 'assets' / filename, output / 'assets' / filename)
    css = versioned(output, 'sketchbook.css')
    decorate_home(output, css, versioned(output, 'sketchbook.js'))
    routes = ['/']
    routes.extend(install_creative_tools(root, output, page, versioned, ORIGIN, PROFILE))
    routes.extend(install_books(root, output, page, css, ORIGIN, AUTHOR, PROFILE, BOOK_SUMMARIES))
    routes.append(install_reading_guide(output, css, page))

    videos = json.loads((root / 'data/music-videos.json').read_text(encoding='utf-8'))
    for video in videos:
        if not re.fullmatch(r'[a-z0-9-]+', video['slug']):
            raise ValueError(f'Invalid video slug in {video["title"]}')
        video['address'] = f'/music/watch/{video["slug"]}/'
        publish_video(output, css, video, '/music/', 'Music & visualizers')
        routes.append(video['address'])
    portfolio_routes, motion_archive = install_portfolio(
        root, output, page, versioned, video_cards, videos, publish_video
    )
    routes.extend(portfolio_routes)
    routes.extend(install_releases(output, page, css, ORIGIN))
    routes.append(install_discography(output, page, css))
    feature_music = json.loads((root / 'data/featured.json').read_text(encoding='utf-8'))['music']
    routes.append(publish_rockets_music(output, css))
    routes.append(publish_rockets_epk(output, css))
    page(output, '/music/', 'Music, soundtracks and visualizers',
         'Search 3ichael 7ambert songs and collaborations by artist, year or service. Listen to releases, game soundtracks and A Rocket’s Intensity visualizers.',
         '<h1>Music &amp; visualizers</h1><p class="page-intro">Electronic and orchestral work, independent bands, '
         'game soundtracks, and the videos I make to go with the music.</p>'
         f'<p><a class="button" href="{ROCKETS_MUSIC_PATH}">Listen to A Rocket’s Intensity</a> · <a href="{ROCKETS_EPK_PATH}">Music press kit</a></p>'
         '<p class="page-turn"><a href="/music/discography/">Explore the selected discography</a><a href="https://open.spotify.com/artist/0rWENRqbBZZK4RxUu8Q7CP">A Rocket’s Intensity on Spotify</a>'
         '<a href="https://music.apple.com/us/artist/3ichael-7ambert/653323466">3ichael 7ambert on Apple Music</a>'
         '<a href="https://www.drunkyetistudio.com/soundtracks/">Browse Drunk Yeti game soundtracks</a>'
         '<a href="https://drunkyeti.itch.io/ar3na-foosball-soundtrack">AR3NA Foosball soundtrack</a>'
         f'<a href="{SOUNDFONTS}">SoundFonts &amp; FL Studio instruments</a>'
         '<a href="/explore/sound-in-motion/">Explore music and moving images</a></p>'
         + records('ml') +
        '<h2>Releases and listening</h2><div class="release-grid studio-cards">'
         + featured_cards(output, 'music', feature_music) +
         f'</div><h2>Watch</h2><div class="release-grid">{video_cards(videos)}</div>', css,
         schema=listing_schema('ml',ORIGIN,{'@type':'Person','name':BYLINE,'@id':PROFILE,
               'sameAs':['https://music.apple.com/us/artist/3ichael-7ambert/653323466']}))
    routes.append('/music/')

    skills = [
        ('Software and web development', 'I build full-stack web apps and interactive interfaces with JavaScript, Python, SQL, HTML and CSS.',
         '/#background', 'See software and work history'),
        ('Game development', 'I design mechanics, levels, characters and game art, then bring them together in playable projects.',
         '/#games', 'Explore the playable worlds'),
        ('Art, photography and design', 'My work spans ink, graphite, painting, digital illustration, photography and apparel.',
         '/art/', 'Explore the visual portfolio'),
        ('Writing and independent publishing', 'I write and assemble poetry, memoir, illustrated stories and visual portfolios.',
         '/books/', 'Browse the bookshelf'),
        ('Music production and visualizers', 'I compose songs and game soundtracks and make videos and visualizers to accompany them.',
         '/music/', 'Explore the music archive'),
    ]
    cards = ''.join(f'<article class="release-card"><h2>{escape(title)}</h2><p>{escape(body)}</p>'
                    f'<a href="{url}">{escape(label)} →</a></article>' for title, body, url, label in skills)
    page(output, '/skills/', 'Skills and selected projects',
         'See Michael Lambert’s work in full-stack development, game design, photography, illustration, publishing and music production.',
         '<h1>Skills &amp; projects</h1><p class="page-intro">Design with a Technical Mind. My work moves between '
         'software, games, art, writing and music. Here’s where to see each of those skills in practice.</p>'
         f'<div class="release-grid">{cards}</div>', css)
    routes.append('/skills/')

    reader = output / 'reader/index.html'
    html = reader.read_text(encoding='utf-8').replace('<title>Reader</title>', '<title>Reader</title><meta name="robots" content="noindex,follow">')
    document = BeautifulSoup(html, 'html.parser')
    document.head.append(document.new_tag('script', src=versioned(output, 'theme-init.js')))
    document.head.append(document.new_tag('script', src=versioned(output, 'studio.js'), defer=True))
    document.select_one('header').append(BeautifulSoup(theme_control(), 'html.parser'))
    reader.write_text(str(document), encoding='utf-8')
    routes.extend(install_client_pages(root, output, page, versioned, ORIGIN, PROFILE))
    routes.extend(install_tours(output, css, page))
    routes.append(install_worlds(root, output, page, versioned))
    routes.extend(install_studio(root, output, page, css, versioned))
    routes.append(install_press(root, output, page, css))
    routes.extend(install_journal(root, output, page, css, ORIGIN, AUTHOR))
    routes.append(install_feeds(root, output, page, css, ORIGIN, videos, motion_archive))
    write_sitemaps(root, output, routes, [*videos, *motion_archive])


def write_sitemaps(root, output, routes, videos):
    ET.register_namespace('', SITEMAP_NS)
    ET.register_namespace('video', VIDEO_NS)
    sitemap = ET.Element(f'{{{SITEMAP_NS}}}urlset')
    if len(routes) != len(set(routes)):
        raise ValueError('Duplicate sitemap URL')
    images_ns = 'http://www.google.com/schemas/sitemap-image/1.1'
    ET.register_namespace('image', images_ns)
    for route in sorted(routes):
        if not (output / route.strip('/') / 'index.html').is_file():
            raise ValueError(f'Missing sitemap route {route}')
        entry = ET.SubElement(sitemap, f'{{{SITEMAP_NS}}}url')
        ET.SubElement(entry, f'{{{SITEMAP_NS}}}loc').text = ORIGIN + route
        if route.startswith('/books/') and route not in ('/books/', '/books/reading-guide/'):
            detail = BeautifulSoup((output / route.strip('/') / 'index.html').read_bytes(), 'html.parser')
            images = dict.fromkeys(tag['src'] for tag in detail.select('.book-spread img[src],.book-previews img[src]'))
            for src in images:
                if not src.startswith(('/assets/media/books/','/assets/media/edition-covers/','/reader/pages/')) or '/store-' in src:
                    continue
                if not (output / src.lstrip('/')).is_file():
                    raise ValueError(f'Missing book image {src}')
                image = ET.SubElement(entry, f'{{{images_ns}}}image')
                ET.SubElement(image, f'{{{images_ns}}}loc').text = ORIGIN + src
    ET.ElementTree(sitemap).write(output / 'sitemap.xml', encoding='utf-8', xml_declaration=True)
    video_sitemap = ET.Element(f'{{{SITEMAP_NS}}}urlset')
    for item in videos:
        entry = ET.SubElement(video_sitemap, f'{{{SITEMAP_NS}}}url')
        ET.SubElement(entry, f'{{{SITEMAP_NS}}}loc').text = ORIGIN + item['address']
        info = ET.SubElement(entry, f'{{{VIDEO_NS}}}video')
        for element, field in (('thumbnail_loc', 'thumbnail'), ('title', 'title'),
                               ('description', 'description'), ('player_loc', 'embed')):
            ET.SubElement(info, f'{{{VIDEO_NS}}}{element}').text = item[field]
        if item.get('published'):
            ET.SubElement(info, f'{{{VIDEO_NS}}}publication_date').text = item['published']
    ET.ElementTree(video_sitemap).write(output / 'video-sitemap.xml', encoding='utf-8', xml_declaration=True)
    (output / 'robots.txt').write_text(f'User-agent: *\nAllow: /\n\nSitemap: {ORIGIN}/sitemap.xml\nSitemap: {ORIGIN}/video-sitemap.xml\nSitemap: {ORIGIN}/image-sitemap.xml\n')
    key = (root / 'data/indexnow-key.txt').read_text().strip()
    if not re.fullmatch(r'[0-9a-f]{32}', key):
        raise ValueError('Unexpected IndexNow key format')
    (output / f'{key}.txt').write_text(key + '\n')
