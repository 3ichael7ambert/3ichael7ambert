"""Standalone play and shop pages, with shared home navigation."""
from html import escape
import json
import os
from urllib.parse import urlsplit
from urllib.request import Request, urlopen

from bs4 import BeautifulSoup
from publish_creative_tools import TOOLS


def theme_control():
    choices = [('sketchbook', 'Sketchbook'), ('light', 'Daylight'), ('dark', 'Midnight'),
               ('music', 'Soundtrack'), ('art', 'Graph paper'), ('system', 'System')]
    options = ''.join(f'<option value="{key}">{title}</option>' for key, title in choices)
    return f'<label class="studio-theme" hidden><span>Theme</span><select data-studio-theme aria-label="Theme">{options}</select></label>'


def featured_cards(root, group, items, *, start=0):
    cards = []
    for number, item in enumerate(items, start):
        asset = f'/assets/media/{group}-{number}-640.webp' if group != 'stores' else f'/assets/media/stores-{number}-480.webp'
        image = f'<img src="{asset}" alt="" width="640" height="480" loading="lazy" decoding="async">' if (root / asset.lstrip('/')).is_file() else ''
        cards.append(
            f'<article class="release-card studio-card">{image}<div>'
            f'<p class="studio-category">{escape(item["category"])}</p>'
            f'<h2>{escape(item["title"])}</h2><p>{escape(item["description"])}</p>'
            f'<a href="{escape(item["url"], quote=True)}">{"Visit storefront" if group == "stores" else "View project"} ↗</a>'
            '</div></article>'
        )
    return ''.join(cards)


def printful_catalog():
    """Render the approved Printful products during the private Pages build."""
    token = os.environ.get("PRINTFUL_CATALOG_TOKEN")
    if not token:
        return ""

    cards = []
    for product_id in (290313582, 134684769):
        request = Request(
            f"https://api.printful.com/store/products/{product_id}",
            headers={"Authorization": f"Bearer {token}", "Accept": "application/json"},
        )
        try:
            with urlopen(request, timeout=10) as response:
                product = json.load(response)["result"]["sync_product"]
            name = escape(product["name"])
            thumbnail = product.get("thumbnail_url") or ""
        except (OSError, ValueError, KeyError, TypeError):
            raise SystemExit(f"Could not read Printful product {product_id}. Check catalog access.") from None

        image = ""
        if urlsplit(thumbnail).scheme == "https":
            image = f'<img src="{escape(thumbnail, quote=True)}" alt="" loading="lazy" decoding="async">'
        cards.append(f'<article class="release-card studio-card">{image}<div><h3>{name}</h3></div></article>')

    return (
        '<section class="studio-band" aria-labelledby="printful-heading">'
        '<h2 id="printful-heading">Apparel made to order</h2>'
        '<div class="release-grid studio-cards">' + ''.join(cards) + '</div>'
        '<p><a href="mailto:info@3ichael7ambert.com?subject=Apparel%20inquiry">Ask about ordering ↗</a></p>'
        '</section>'
    )


def install_studio(root, output, page, css, versioned):
    featured = json.loads((root / 'data/featured.json').read_text(encoding='utf-8'))
    homepage = output / 'index.html'
    html = BeautifulSoup(homepage.read_text(encoding='utf-8'), 'html.parser')
    game = html.select_one('#sketch-run')
    if not game:
        raise ValueError('Missing Sketchbook Run')
    game_page = BeautifulSoup(str(game), 'html.parser').section
    del game_page['class']
    game_page.h2.decompose()
    game_page['aria-labelledby'] = 'play-title'
    page(output, '/play/', 'Play and explore',
         'Play Sketchbook Run and discover independent games and interactive worlds by 3ichael 7ambert.',
         '<div class="studio-band"><h1 id="play-title">Play &amp; explore</h1><p class="page-intro">'
         'Run across a sketchbook page, then explore games made from the same mix of drawing and code.</p>'
         '<a href="/worlds/">Meet the characters →</a></div>'
         '<h2>Sketchbook Run</h2>' + str(game_page) +
         '<section class="studio-band game-studio" aria-labelledby="game-studio-title">'
         '<img src="/assets/media/drunk-yeti-logo.webp" alt="Drunk Yeti logo" width="120" height="102" loading="lazy" decoding="async">'
         '<div><h2 id="game-studio-title">Drunk Yeti Studio</h2>'
         '<p>Drunk Yeti is my independent game studio. I build games that bring illustration, music, and code together, '
         'from the character-switching puzzles of <cite>Moly, Bart &amp; Skid</cite> to the arcade sports action of '
         '<cite>AR3NA: Foosball Circuit</cite>.</p>'
         '<nav class="page-turn" aria-label="Drunk Yeti Studio">'
         '<a class="button" href="https://arcade.drunkyetistudio.com/">Play in the arcade ↗</a>'
         '<a href="https://www.drunkyetistudio.com/">Visit Drunk Yeti Studio ↗</a>'
         '<a href="https://developers.drunkyetistudio.com/">Developer portal ↗</a></nav></div></section>'
         '<h2>Independent games</h2><div class="release-grid studio-cards">' +
         featured_cards(output, 'games', featured['games']) +
         '</div><p><a href="/#games">Browse the complete games and tools catalog →</a></p>'
         f'<script defer src="{versioned(output, "sketch-run.js")}"></script>', css)
    page(output, '/store/', 'Prints, apparel and digital work',
         'Find art prints, wearables, games, Photoshop brushes, SoundFonts, fonts, green-screen footage and books from 3ichael 7ambert.',
         '<div class="studio-band"><h1>Shop the work</h1><p class="page-intro">Find the drawings, photographs, '
         'and patterns as prints, apparel, illustrated books, and digital releases.</p>'
         '<div class="page-turn"><a href="/art/?medium=Apparel#archive">See Alieno Apparel designs →</a>'
         f'<a href="{TOOLS}">Browse brushes, SoundFonts, fonts and green-screen footage</a></div></div>'
         + printful_catalog() +
         '<section class="studio-band" aria-labelledby="redbubble-heading">'
         '<h2 id="redbubble-heading">Odonis Orphane on Redbubble</h2>'
         '<p>Shop my original designs on prints, clothing, stickers, and accessories. '
         'Explore <cite>Cherry Bush</cite>, <cite>Colorado Graffiti</cite>, and my abstract spray-paint and guitar designs.</p>'
         '<a class="button" href="https://www.redbubble.com/people/OdonisOrphane/shop">Shop my Redbubble designs ↗</a>'
         '<ul><li><a href="https://www.redbubble.com/i/poster/Cherry-Bush-Hand-Drawn-by-OdonisOrphane/114062755/flk2">'
         'Cherry Bush Hand Drawn poster</a></li>'
         '<li><a href="https://www.redbubble.com/i/sticker/Cherry-Bush-Hand-Drawn-by-OdonisOrphane/114062755/7sgk">'
         'Cherry Bush Hand Drawn sticker</a></li></ul></section>'
         '<div class="release-grid studio-cards">' + featured_cards(output, 'stores', featured['stores'][1:], start=1) +
         '</div><section class="studio-band" aria-labelledby="etsy-heading">'
         '<h2 id="etsy-heading">A Rocket’s Intensity on Etsy</h2>'
         '<p>Shop apparel, patterns, drawing brushes, and soundfonts from my Etsy storefront.</p>'
         '<a class="button" href="https://www.etsy.com/shop/ARocketsIntensity">Shop on Etsy ↗</a></section>'
         '<section class="studio-band" aria-labelledby="ebay-heading">'
         '<h2 id="ebay-heading">3ichael 7ambert on eBay</h2>'
         '<p>Find apparel designs such as the Cherry Blossom T-shirt.</p>'
         '<a class="button" href="https://www.ebay.com/usr/3ichael7ambert">Browse my eBay listings ↗</a></section>'
         '<p><a href="/books/">Explore the books</a> · <a href="/#clothing">More storefronts</a> · <a href="https://www.amazon.com/author/3ichael7ambert">Amazon author page</a></p>', css)

    destinations = (
        ('/art/', 'Art & photography', 'urban-colour-480.webp'),
        ('/art/depth/', '3D images', '/assets/media/depth/cherries-thumb.webp'),
        ('/art/panoramas/', '360° worlds', '/assets/media/panoramas/3-thumb.webp'),
        ('/art/motion/', 'Films & animation', 'micro-world-480.webp'),
        ('/play/', 'Play & games', 'games-0-640.webp'),
        ('/books/', 'Books & reading', 'book-11-480.webp'),
        ('/music/', 'Music', 'music-0-640.webp'),
        ('/store/', 'Shop', 'cherry-shirt-480.webp'),
    )
    cards = []
    for address, label, asset in destinations:
        src = asset if asset.startswith('/') else f'/assets/media/{asset}'
        if not (output / src.lstrip('/')).is_file():
            raise ValueError(f'Missing cover image {src}')
        cards.append(f'<a href="{address}"><img src="{src}" alt="" width="320" height="180" loading="lazy" decoding="async"><span>{escape(label)}</span></a>')
    rail = BeautifulSoup('<nav class="studio-cover" aria-label="Explore the portfolio">' +
                         ''.join(cards) + '</nav>', 'html.parser').nav
    index = html.select_one('.sketchbook-index')
    index.insert_before(rail)
    primary = {address for address, _, _ in destinations}
    for link in index.select('a[href]'):
        if link['href'] in primary:
            link.parent.decompose()
    games = html.select_one('.section-nav a[href="#games"]')
    games['href'] = '/play/'
    games.string = 'Play'
    depth = html.new_tag('a', href='/art/depth/')
    depth.string = '3D & depth'
    html.select_one('.section-nav a[href="/art/"]').insert_after(depth)
    homepage.write_text(str(html), encoding='utf-8')
    return ['/play/', '/store/']
