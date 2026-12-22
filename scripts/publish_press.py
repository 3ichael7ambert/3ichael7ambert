"""Publish the press release archive and links checked against the original article."""
from html import escape
import json
from urllib.parse import urlsplit
from press_downloads import build_press_downloads, editorial_section


def install_press(root, output, page, css):
    route = '/press/'
    copies = json.loads((root / 'data/press-copies.json').read_text(encoding='utf-8'))
    links = []
    for copy in copies:
        url = copy['url']
        address = urlsplit(url)
        if address.scheme not in ('http', 'https') or not address.hostname or address.username:
            raise ValueError(f'Invalid publication URL: {url}')
        links.append(
            f'<li><a href="{escape(url, quote=True)}">{escape(copy["name"])}</a>'
            f'<br><small>{escape(address.hostname)}</small></li>'
        )

    selected = [["Graphite portrait study","Graphite","graphite","The tonal transitions and shaded eyes show how I build likeness with a limited value range."],["Inktober · toad study","Ink","drawing-toad","Dense marks describe the toad’s texture while keeping the silhouette readable."],["An imagined ecosystem","Illustration","micro-world","Rounded forms and botanical details build a coherent imagined habitat."],["Electric color","Digital illustration","urban-colour","Pink, green and blue establish a clear silhouette and a strong hierarchy of color."],["Small details","Macro photography","wing-study","The close framing reveals the fine structure of the insect’s wings."],["Petal study","Close-up photography","rose","Overlapping petals and subtle shifts in tone make the flower read as a study in form."]]
    bio = ('Michael Andrew Lambert Jr., known as 3ichael 7ambert, is a Colorado artist, photographer, author, musician and independent game developer. His work spans drawing, digital illustration, 360° photography, books, music and games. At Drunk Yeti Studio he brings visual storytelling and interactive design together.')
    images = [('/assets/media/identity-480.webp', 'michael-lambert-portrait.webp', 'Artist portrait — 3ichael 7ambert.')] + [
        (f'/assets/media/{slug}-1600.webp', f'{slug}.webp', f'{title} ({medium}) — 3ichael 7ambert.')
        for title, medium, slug, note in selected
    ]
    facts = ('MICHAEL LAMBERT / 3ICHAEL 7AMBERT — PRESS KIT\n\nBIO\n' + bio +
             '\n\nOFFICIAL LINKS\nPortfolio: https://3ichael7ambert.com/\nVisual art: https://3ichael7ambert.com/art/\nBooks: https://3ichael7ambert.com/books/\nMusic: https://3ichael7ambert.com/music/\nDrunk Yeti Studio: https://www.drunkyetistudio.com/\nMusic press kit: https://3ichael7ambert.com/music/a-rockets-intensity/epk/\n'
             'Media contact: info@3ichael7ambert.com\nSelected coverage: https://3ichael7ambert.com/press/\nSuggested credit: 3ichael 7ambert (Michael Lambert).')
    downloads = build_press_downloads(output, route, 'michael-lambert-press-kit', facts, images)
    portfolio = ''.join(
        f'<li><img src="/assets/media/{slug}-480.webp" alt="{escape(title, quote=True)}" width="480" loading="lazy"><strong>{escape(title)}</strong> · {escape(medium)}'
        f'<p>{escape(note)} Credit: 3ichael 7ambert.</p>'
        f'<a href="/assets/media/{slug}-1600.webp" download="{slug}.webp">Download press image</a></li>'
        for title, medium, slug, note in selected
    )
    release = ('Celebrating Creativity: 3ichael 7ambert Explores the Simplicities '
               'and Complexities of Art in Various Forms')
    page(output, route, 'Michael Lambert / 3ichael 7ambert press kit and editorial archive',
         'Michael Lambert (3ichael 7ambert) official press kit: bio, portrait, editorial artwork downloads, interviews, media contact and editorial permissions.',
         '<p class="eyebrow">Official artist press kit · Colorado</p><h1>Michael Lambert / 3ichael 7ambert</h1>'
         '<div class="apparel-feature"><img src="/assets/media/identity-480.webp" alt="Michael Andrew Lambert Jr." width="480">'
         f'<div><h2>Artist bio</h2><p class="page-intro">{escape(bio)}</p>'
         '<p>Visual art and photography · Independent games · Books and music</p></div></div>'
         + downloads + editorial_section('3ichael 7ambert (Michael Lambert).') +
         '<section><h2>Explore the work</h2><div class="release-grid">'
         '<article class="release-card"><h3>Visual art and photography</h3><p>Graphite, ink, illustration and original photography.</p><a href="/art/">View visual portfolio →</a></article>'
         '<article class="release-card"><h3>Books and imagined worlds</h3><p>Photography collections and illustrated stories.</p><a href="/books/">Browse the bookshelf →</a></article>'
         '<article class="release-card"><h3>Independent games</h3><p>Playable worlds and studio projects.</p><a href="https://www.drunkyetistudio.com/press/">Drunk Yeti Studio press and media →</a></article>'
         '<article class="release-card"><h3>A Rocket’s Intensity</h3><p>The recording project has its own music EPK and listening links.</p><a href="/music/a-rockets-intensity/epk/">Open music press kit →</a></article>'
         '</div></section>'
         '<p class="page-turn"><a href="/assets/media/identity-480.webp" download>Download artist portrait</a>'
         '<a href="/about/">Artist bio</a><a href="/art/">Visual portfolio</a>'
         '<a href="/work/">Media and project inquiries</a></p>'
         '<h2>Selected artwork for press</h2>'
         '<p>For interviews, additional editorial materials or other licensing inquiries, email '
         '<a href="mailto:info@3ichael7ambert.com">info@3ichael7ambert.com</a>. '
         '<a href="https://www.instagram.com/deadsexymikey/">Instagram · @deadsexymikey</a></p>'
         f'<ul class="release-list">{portfolio}</ul>'
         '<h2>Magazine features</h2>'
         '<article class="release-card"><p>VoyageDenver · Portraits Series · Interview · <time datetime="2026-12-16">December 16, 2026</time></p>'
         '<h3><a href="https://voyagedenver.com/interview/check-out-michael-lamberts-story">Check Out Michael Lambert’s Story</a></h3>'
         '<p>VoyageDenver profiles Michael Lambert, a Colorado multidisciplinary artist and independent creator, in its Portraits Series.</p></article>'
         '<article class="release-card"><p>Men of the World — Beyond the Silence · Personal essay · '
         '<time datetime="2026-12-13">December 13, 2026</time></p>'
         '<h3><a href="https://magazine.kvinc.org/men-of-the-world/michael-lambert-what-fits-on-a-resume/">What Fits on a Résumé</a></h3>'
         '<p>Michael Lambert reflects on working in Bristol Bay, driving a truck across the country, and making photographs and games. The essay asks what a résumé leaves out about the person behind the work.</p></article>'
         '<article class="release-card"><p>Good Hours · Interview · <time datetime="2026-12-10">December 10, 2026</time></p>'
         '<h3><a href="https://goodhoursmag.com/michael-lambert-art-of-noticing/">What We Walk Past: A Conversation With Photographer Michael Lambert</a></h3>'
         '<p>3ichael 7ambert discusses photographing familiar places in Colorado, pairing wide views with close details, and sequencing botanical photographs in <em>A Season in Small Forms</em>.</p></article>'
         '<article class="release-card"><p>Darkfaery Subculture Magazine · Interview</p>'
         '<h3><a href="https://www.darkfaery-subculture.com/a-rockets-intensity-building-worlds-out-of-sound-an-interview-with-michael-lambert/">A Rocket’s Intensity: Building Worlds Out of Sound</a></h3>'
         '<p>3ichael 7ambert discusses A Rocket’s Intensity, instrumental records, and scoring games at Drunk Yeti Studio.</p></article>'
         '<article class="release-card"><p>The KronicleS Collective · Interview</p>'
         '<h3><a href="https://tkc.kvinc.org/from-portraitography-to-playable-worlds-drunk-yeti-studio/">From Portraitography to Playable Worlds: The Creative Vision Behind Drunk Yeti Studio</a></h3>'
         '<p>Wanda talks with 3ichael 7ambert about how drawing, photography and hands-on design inform the games he builds at Drunk Yeti Studio.</p></article>'
         '<article class="release-card"><p>Krafty Page ChronicleS Magazine · Story Coordinates</p>'
         '<h3><a href="https://magazine.kvinc.org/story-coordinates/portraitography-drawn-in-many-ways-michael-lambert/">Portraitography: Drawn in Many Ways</a></h3>'
         '<p>A book spotlight with four artworks and an interview about moving from graphite to ink.</p></article>'
         '<article class="release-card"><p>Krafty Page ChronicleS Magazine · Men of the World — Beyond the Silence</p>'
         '<h3><a href="https://magazine.kvinc.org/men-of-the-world/michael-lambert-beyond-the-portrait/">Beyond the Portrait</a></h3>'
         '<p>A companion artist feature with four credited works.</p></article>'
         '<article class="release-card"><p>ArtCabbage · Visual</p>'
         '<h3><a href="https://artcabbage.com/visual/michael-lambert-finds-paths-in-colour/">Michael Lambert Finds Paths in Colour</a></h3>'
         '<p>A feature on colour across Michael Lambert’s close-up photography and illustration.</p></article>'
         '<h2>Artist profiles</h2>'
         '<article class="release-card"><p>SCI Spark</p>'
         '<h3><a href="https://www.scisparkllc.com/artists/michael-lambert">Michael Lambert at SCI Spark</a></h3>'
         '<p>Artist biography, statement, and selected artwork credited to 3ichael 7ambert.</p></article>'
         '<h2>Press release archive</h2>'
         '<article class="release-card"><p>MarketersMEDIA · <time datetime="2022-11-16">November 16, 2022</time></p>'
         f'<h3>{escape(release)}</h3><p>The release introduced the 3ichael 7ambert artist name '
         'and described a practice that crosses visual art and other creative media.</p>'
         f'<details><summary>View all {len(links)} verified republications</summary>'
         '<p>These links lead to syndicated copies of the same announcement.</p>'
         f'<ul class="release-list">{"".join(links)}</ul></details></article>', css,
         image='/assets/media/identity-480.webp', image_alt='Michael Lambert artist portrait',
         schema={'@context': 'https://schema.org', '@type': 'ProfilePage', 'url': 'https://3ichael7ambert.com/press/',
                 'mainEntity': {'@type': 'Person', '@id': 'https://3ichael7ambert.com/#michael-lambert',
                                'name': 'Michael Andrew Lambert Jr.', 'alternateName': '3ichael 7ambert',
                                'description': bio, 'url': 'https://3ichael7ambert.com/',
                                'image': 'https://3ichael7ambert.com/assets/media/identity-480.webp'}})
    return route
