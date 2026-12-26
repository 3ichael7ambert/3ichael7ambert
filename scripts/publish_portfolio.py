"""Publish the interactive About page and the public collections."""
from hashlib import sha256
from html import escape
from pathlib import Path
from urllib.parse import urlencode
import re
import json
import shutil

from bs4 import BeautifulSoup

from publish_public_archive import restore_public_archive
from publish_gallery_archive import gallery_image
from publish_panoramas import install_panoramas
from publish_exhibition import install_exhibition
from publish_depth import install_depth
from publish_art_archive import install_art_archive

AUTHOR = 'Michael Andrew Lambert Jr.'
MEDIA = '/assets/media/about-lenticular/'
MOTION_INTRO = (
    'Stop motion, animation, 360° environments, and music visualizers from my moving-image work.'
)


COLLECTIONS = (
    ('Photography', 'sunlight-480.webp', 'Photography', 'Botanical details, wildlife, and landscapes'),
    ('Ink & graphite', 'graphite-480.webp', 'Ink & graphite', 'Portraits, sketchbooks, and studies in line'),
    ('Illustration', 'micro-world-480.webp', 'Illustration', 'Characters, objects, and imagined places'),
    ('Digital art', 'neon-figure-480.webp', 'Digital & urban', 'Color, light, collage, and graphic experiments'),
    ('Little planets', 'little-world-480.webp', 'Little planets & panoramas', 'Photographs shaped into worlds'),
    ('3D & depth', 'depth/cherries-thumb.webp', '3D & depth', 'Photography and artwork with depth maps'),
    ('Alieno Apparel', 'cherry-shirt-480.webp', 'Apparel', 'Repeat patterns and wearable illustration'),
)


def artwork_card(work):
    title = escape(work['title'] or work['alt'], quote=True)
    return (
        f'<figure class="portfolio-work"><a href="{escape(work["large"], quote=True)}" aria-label="Open {title}">'
        f'<img src="{escape(work["thumb"], quote=True)}" alt="{escape(work["alt"], quote=True)}"'
        ' loading="lazy" decoding="async"></a>'
        f'<figcaption><span>{escape(work["title"])}</span><small>{escape(work["category"])}</small>'
        '</figcaption></figure>'
    )


def gallery_payload(root, output):
    homepage = BeautifulSoup((output / 'index.html').read_text(encoding='utf-8'), 'html.parser')
    works = json.loads(homepage.select_one('#gallery-data').string)
    archive = []
    for name in ('portfolio-collection', 'drive-art-gallery', 'book-gallery', 'new-work'):
        archive.extend(json.loads((root / f'data/{name}.json').read_text(encoding='utf-8')))
    runtime = output / 'assets' / 'media'
    for work in archive:
        # Shared links must keep using the IDs derived from the original URLs.
        work.setdefault('id', sha256(work['large'].encode()).hexdigest()[:20])
        for name in ('thumb', 'large'):
            work[name] = gallery_image(output, work[name], tile=name == 'thumb')
            path = Path(work[name].removeprefix('/assets/media/'))
            if not work[name].startswith(('/assets/media/portfolio/', '/assets/media/depth/')) or '..' in path.parts:
                raise ValueError(f'Invalid portfolio image address {work[name]}')
            if not (runtime / path).is_file():
                raise ValueError(f'Missing portfolio image {work[name]}')
    items = []
    for work in [*works, *archive, *restore_public_archive(root, output, works)]:
        item = {key: work[key] for key in ('title', 'alt', 'category', 'thumb', 'large')}
        for key in ('width', 'height', 'collection'):
            if key in work:
                item[key] = work[key]
        for key in ('thumb', 'large'):
            if not item[key].startswith(('https://', '/')):
                item[key] = '/' + item[key]
        item['id'] = work.get('id') or sha256(item['large'].encode()).hexdigest()[:20]
        items.append(item)
    return items


def install_portfolio(root, output, page, versioned, video_cards, videos, publish_video):
    for filename in ('portfolio.css', 'portfolio.js', 'lenticular.js'):
        shutil.copy2(root / 'assets' / filename, output / 'assets' / filename)
    art_css = versioned(output, 'portfolio.css')
    about_js = versioned(output, 'lenticular.js')
    gallery_js = versioned(output, 'portfolio.js')

    frame_paths = [f'{MEDIA}frame-{view}.webp' for view in range(1, 5)]
    frames = []
    for path in frame_paths:
        if not (output / path.lstrip('/')).is_file():
            raise ValueError(f'Missing About portrait frame {path}')
        frames.append(f'<img src="{path}" width="480" height="600" alt="" decoding="async">')
    portrait = (
        '<figure class="lenticular" data-lenticular><div class="lenticular-stage">'
        f'<div class="lenticular-face" role="img" aria-label="Lenticular portrait of {AUTHOR}">'
        + ''.join(frames) +
        '</div></div><figcaption>Move your pointer or swipe across the portrait.</figcaption>'
        '<div class="lenticular-controls" hidden><label>Portrait angle'
        '<input type="range" min="0" max="100" value="34"></label>'
        '<button type="button" data-tilt aria-pressed="false" hidden>Enable tilt</button></div>'
        '<p role="status" aria-live="polite" data-motion-status></p></figure>'
    )
    description = 'Meet 3ichael 7ambert and explore an interactive lenticular portrait of the Colorado artist and developer.'
    image = frame_paths[1]
    portrait_script = f'<script defer src="{about_js}"></script>'
    page(output, '/about/', 'About Michael Lambert',
         description,
         f'<div class="about-layout">{portrait}<div class="about-copy"><div class="about-title"><p class="eyebrow">About the artist</p>'
         '<h1>Michael Lambert</h1><p class="page-intro">I’m Michael Andrew Lambert Jr., a Colorado artist and '
         'developer working as 3ichael 7ambert.</p></div><div class="about-details">'
         '<p>I draw in ink and graphite, photograph the world at its smallest and widest, and build characters '
         'that find their way into books, games, and animation. I also make music and design all-over prints '
         'for Alieno Apparel.</p><p>Design with a Technical Mind.</p>'
         '<p>In <a href="/books/artist-statement/">my artist statement</a>, I trace how those interests overlap across nearly two decades of work. Explore the <a href="/music/discography/">discography</a> or browse my <a href="https://3ichael7ambert.itch.io/">interactive archive on itch.io</a>.</p>'
         '<div class="portfolio-links"><a class="button" href="/art/">Explore my work</a>'
         '<a href="/work/">Services &amp; management</a><a href="/contact/">Contact</a><a href="/press/">Press kit</a><a href="/resume/">Résumé</a><a href="https://www.amazon.com/author/3ichael7ambert">Amazon author page</a></div></div></div></div>'
         + portrait_script, art_css, image=image, kind='about',
         schema={'@context': 'https://schema.org', '@type': 'ProfilePage', 'mainEntity': {
             '@type': 'Person', '@id': 'https://3ichael7ambert.com/#michael-lambert', 'name': AUTHOR,
             'alternateName': ['3ichael 7ambert', 'Odonis Orphane'],
             'sameAs': ['https://www.amazon.com/author/3ichael7ambert',
                        'https://www.redbubble.com/people/OdonisOrphane/shop',
                        'https://www.behance.net/3ichael7ambert', 'https://3ichael7ambert.itch.io/',
                        'https://music.apple.com/us/artist/3ichael-7ambert/653323466'],
             'image': 'https://3ichael7ambert.com' + image,
         }})

    works = gallery_payload(root, output)
    archive = output / 'assets' / 'portfolio-collection.json'
    archive.write_text(json.dumps(works, ensure_ascii=False, separators=(',', ':')), encoding='utf-8')
    categories = sorted({work['category'] for work in works}, key=str.casefold)
    options = ''.join(f'<option>{escape(category)}</option>' for category in categories)
    grid = ''.join(artwork_card(work) for work in works[:36])
    book_works = json.loads((root / 'data/book-gallery.json').read_text(encoding='utf-8'))
    book_route = '/art/from-the-book/'
    book_hero = book_works[1]['large']
    book_grid = ''.join(
        f'<article>{artwork_card(work)}<a href="/reader/?book=book-11&amp;page={work["page"]}">'
        f'See page {work["page"]} in the book →</a></article>'
        for work in book_works
    )
    page(output, book_route, 'From The Artwork of 3ichael 7ambert',
         'Selected drawings, illustrations and photographs from the pages of The Artwork of 3ichael 7ambert.',
         '<p><a href="/art/">← Art &amp; photography</a></p>'
         '<h1>From The Artwork of 3ichael 7ambert</h1>'
         '<p class="page-intro">Drawings, illustrations, and photographs from the illustrated anthology, with a link back to each page.</p>'
         '<div class="portfolio-links"><a class="button" href="/reader/?book=book-11">Open the illustrated anthology</a>'
         '<a href="/books/artist-statement/">Read about the Artist Statement</a></div>'
         f'<div class="portfolio-grid book-exhibition">{book_grid}</div>', art_css, image=book_hero)
    shelves = ''.join(
        f'<a class="portfolio-shelf" href="/art/?{urlencode({"medium": medium})}#archive">'
        f'<img src="/assets/media/{image}" alt="" loading="lazy" decoding="async">'
        f'<span><strong>{escape(label)}</strong><small>{escape(summary)}</small></span></a>'
        for label, image, medium, summary in COLLECTIONS
    )
    page(output, '/art/', 'Art and photography portfolio',
         'Explore the artwork, photographs, graphic design, panoramas and moving-image work of 3ichael 7ambert.',
         '<div class="portfolio-hero"><img src="/assets/media/water-world-1600.webp" '
         'alt="Illustration of an imagined aquatic world in blue and green" decoding="async">'
         '<div class="portfolio-hero-copy"><h1>Art &amp; photography</h1>'
         '<p>Drawings, photography, and worlds you can look around inside.</p>'
         '<div class="portfolio-links"><a class="button" href="/art/panoramas/">Explore 360° photography &amp; VR art</a>'
         '<a href="#archive">Browse all works ↓</a></div></div></div>'
         '<section class="portfolio-exhibits" aria-label="Featured collections">'
         '<a href="/art/panoramas/?view=vr-denver-underwater-city-2"><img src="/assets/media/spheres/vr-denver-underwater-city-2-thumb.webp" alt="" loading="lazy">'
         '<div><h2>Inside the image</h2><p>360° photographs, drawn cityscapes, and game environments.</p></div></a>'
         f'<a href="{book_route}"><img src="{book_hero}" alt="" loading="lazy">'
         '<div><h2>From the anthology</h2><p>Selected works from the pages of The Artwork of 3ichael 7ambert.</p></div></a>'
         '<a href="/explore/visual-journey/"><img src="/assets/media/graphite-480.webp" alt="" loading="lazy">'
         '<div><h2>Visual journey</h2><p>Six stops through drawing, photography, motion, and design.</p></div></a></section>'
         '<nav class="portfolio-links portfolio-landmarks" aria-label="Explore the portfolio">'
         '<a href="/art/motion/">Cinematography &amp; motion</a><a href="/art/panoramas/">360° photography &amp; VR art</a><a href="/art/depth/">3D &amp; depth</a>'
         '<a href="/worlds/">Characters &amp; worlds</a><a href="/books/">Art and photography books</a>'
         '<a href="/journal/working-close-in-plastic-photography/">Working close in Plastic Photography</a>'
         '<a href="/about/">About the artist</a></nav>'
         '<section aria-labelledby="collection-heading"><h2 id="collection-heading">Browse by medium</h2>'
         f'<div class="portfolio-shelves">{shelves}</div></section>'
         f'<section id="archive" aria-labelledby="archive-heading" data-portfolio="{versioned(output, archive.name)}">'
         '<h2 id="archive-heading">The full archive</h2><p><a href="/art/archive/">Browse the archive by page →</a></p>'
         '<form class="portfolio-tools" role="search" hidden><label>Search the portfolio'
         '<input type="search" placeholder="Title, subject, or collection"></label>'
         f'<label>Medium<select><option value="">All media</option>{options}</select></label>'
         '<button type="reset">Clear filters</button><button type="button" data-surprise>Surprise me</button></form>'
         f'<p role="status" aria-live="polite">{len(works):,} works</p>'
         f'<div class="portfolio-grid" tabindex="-1">{grid}</div>'
         '<nav class="portfolio-pages" aria-label="Gallery pages" hidden>'
         '<button type="button" data-prev-page>← Previous page</button>'
         '<button type="button" data-next-page>Next page →</button></nav>'
         '<template><figure class="portfolio-work"><a><img alt="" loading="lazy" decoding="async"></a>'
         '<figcaption><span></span><small></small></figcaption></figure></template></section>'
         '<dialog class="portfolio-viewer" aria-labelledby="portfolio-viewer-title"><header>'
         '<h2 id="portfolio-viewer-title"></h2><button type="button" data-close-work>Close ×</button></header>'
         '<img alt=""><nav aria-label="View artwork"><button type="button" data-prev-work>← Previous</button>'
         '<small data-viewer-count></small><a data-work-link href="#archive">Link to artwork</a>'
         '<button type="button" data-next-work>Next →</button></nav></dialog>'
         f'<script defer src="{gallery_js}"></script>', art_css,
         image='/assets/media/water-world-1600.webp', image_alt='An imagined aquatic world in blue and green')
    motion = [video for video in videos if video['format'] != 'Podcast video']
    motion_archive = json.loads((root / 'data/motion-portfolio.json').read_text(encoding='utf-8'))
    if len({video['id'] for video in [*videos, *motion_archive]}) != len(videos) + len(motion_archive):
        raise ValueError('Duplicate video ID in the portfolio')
    for video in motion_archive:
        slug = re.sub(r'[^a-z0-9]+', '-', video['title'].lower()).strip('-')[:75].rstrip('-')
        video['address'] = f'/art/motion/watch/{slug}-{video["id"]}/'
        video['title'] = video.get('display_title', video['title'])
        video.setdefault('description', f'{video["title"]}, from the {video["format"].lower()} portfolio of {video["credit"]}.')
        publish_video(output, art_css, video, '/art/motion/', 'Cinematography & motion')
    motion.extend(motion_archive)
    collections = (
        ('Cinematography, animation & stop motion', {'Art film', 'Cinematography', 'Animation', 'Stop motion'}),
        ('360° & VR', {'360° animation', '360° visualizer'}),
        ('Music videos & visualizers', {video['format'] for video in motion} -
         {'Art film', 'Cinematography', 'Animation', 'Stop motion', '360° animation', '360° visualizer'}),
    )
    motion_html = ''.join(
        f'<section class="motion-collection" id="{section}"><h2>{escape(label)}</h2><div class="release-grid">'
        f'{video_cards([video for video in motion if video["format"] in types])}</div></section>'
        for section, (label, types) in zip(('animation', 'vr', 'visualizers'), collections, strict=True)
    )
    page(output, '/art/motion/', 'Cinematography & motion', MOTION_INTRO,
         '<p><a href="/art/">← Artwork and photography</a></p><h1>Cinematography &amp; motion</h1>'
         f'<p class="page-intro">{MOTION_INTRO}</p>'
         '<p><a href="/art/panoramas/">Explore the 360° photographs</a></p>'
         + motion_html, art_css)
    panoramas = install_panoramas(root, output, page, art_css, versioned)
    depth = install_depth(root, output, page, art_css, versioned)
    routes = ['/about/', '/art/', book_route, '/art/motion/', panoramas, depth, *install_exhibition(output, page, art_css)]
    routes.extend(video['address'] for video in motion_archive)
    routes.extend(install_art_archive(output, page, art_css, works, artwork_card))
    return routes, motion_archive
