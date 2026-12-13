"""Publish the directory of original typefaces, brush packs, audio releases and production footage."""
from html import escape
import json
import shutil

from fontTools.ttLib import TTFont

TOOLS = '/creative-tools/'
BRUSHES = TOOLS + 'photoshop-brushes/'
SOUNDFONTS = TOOLS + 'soundfonts/'
FONTS = TOOLS + 'fonts/'
GREEN_SCREEN = TOOLS + 'green-screen/'
MEDIA = '/assets/media/creative-tools/'
SHARE_IMAGES = {
    TOOLS: ('creative-tools-share.jpg', 'Creative tools by 3ichael 7ambert, with brush and SoundFont artwork'),
    BRUSHES: ('photoshop-brushes-share.jpg', 'Photoshop brushes by 3ichael 7ambert, with example anatomy linework'),
    SOUNDFONTS: ('soundfonts-share.jpg', 'SoundFonts by 3ichael 7ambert, with the 599+ Soundfont Collection cover'),
    FONTS: ('fonts-share.jpg', 'Balloons, Hardstyle and Tryptic lettering by 3ichael 7ambert'),
    GREEN_SCREEN: ('green-screen-share.jpg', 'A budgerigar on blue and a musician on green from Michael Lambert’s chroma-key collections'),
}
SECTIONS = (
    (BRUSHES, 'Photoshop brushes', 'Anatomy linework and an expanded alien and outer-space brush pack for Photoshop and Procreate.'),
    (SOUNDFONTS, 'SoundFonts', 'Sample banks, beatbox and scat vocals, drum sets, DirectWave and FL Studio instrument collections.'),
    (FONTS, 'Fonts', 'Try your own text in nine original typefaces, including Balloons, Stick Figures and Hardstyle.'),
    (GREEN_SCREEN, 'Green-screen footage', 'Preview blue- and green-screen footage for compositing, including birds and instrumental performances.'),
)


def tool_nav(path):
    links = []
    for address, label, *_ in ((TOOLS, 'Creative tools'), *SECTIONS):
        current = ' aria-current="page"' if address == path else ''
        links.append(f'<a href="{address}"{current}>{label}</a>')
    return '<nav class="tools-nav" aria-label="Creative tools sections">' + ''.join(links) + '</nav>'


def format_links(links, subject=None):
    anchors = []
    for label, url in links.items():
        name = f' aria-label="{escape(f"{subject} on {label}", quote=True)}"' if subject else ''
        anchors.append(f'<a href="{escape(url, quote=True)}"{name}>{escape(label)} ↗</a>')
    return '<div class="tools-links">' + ''.join(anchors) + '</div>'


def release_cards(items):
    return '<div class="tools-grid">' + ''.join(
        f'<article class="release-card"><h3>{escape(item["name"])}</h3>'
        f'<p>{escape(item["description"])}</p>{format_links(item["links"], item["name"])}</article>'
        for item in items
    ) + '</div>'


def hero(title, intro, *, image=None, size=None, alt='', action=''):
    artwork = ''
    if image:
        width, height = size
        artwork = f'<img class="tools-art" src="{MEDIA}{image}" width="{width}" height="{height}" alt="{escape(alt, quote=True)}">'
    layout = ' tools-hero' if image else ''
    return (f'<div class="studio-band{layout}"><div><h1>{escape(title)}</h1>'
            f'<p class="page-intro">{escape(intro)}</p>{action}</div>{artwork}</div>')


def collection_schema(origin, profile, path, title, items):
    return {
        '@context': 'https://schema.org', '@type': 'CollectionPage', 'name': title, 'url': origin + path,
        'author': {'@id': profile}, 'isPartOf': {'@type': 'WebSite', 'url': origin + '/'},
        'mainEntity': {'@type': 'ItemList', 'itemListElement': [
            {'@type': 'ListItem', 'position': number, 'item': item}
            for number, item in enumerate(items, start=1)
        ]},
    }


def release_schema(item, profile):
    return {'@type': 'CreativeWork', 'name': item['name'], 'creator': {'@id': profile},
            'url': next(iter(item['links'].values())), 'sameAs': list(item['links'].values())}


def publish_font_specimens(root, output, fonts, versioned):
    font_folder = output / 'assets/creative-fonts'
    font_folder.mkdir()
    declarations = []
    cards = []
    items = []
    for index, font in enumerate(fonts, start=1):
        name = escape(font['name'])
        family = f'specimen-{index}'
        webfont = (font_folder / font['file']).with_suffix('.woff2')
        with TTFont(root / 'fonts' / font['file']) as face:
            face.flavor = 'woff2'
            face.save(webfont)
        source = versioned(output, 'creative-fonts/' + webfont.name)
        declarations.append(
            f'@font-face {{font-family:{family};src:url("{source}") format("woff2");font-display:swap}} '
            f'.{family} {{font-family:{family},Georgia,serif}}\n'
        )
        links = {'FontSpace': f'https://www.fontspace.com/{font["fontspace"]}'}
        if font.get('dafont'):
            links['DaFont'] = f'https://www.dafont.com/{font["dafont"]}.font'
        cards.append(f'<article class="release-card"><h2>{name}</h2>'
                     f'<p class="type-specimen {family}" data-type-specimen>{name} 37</p>'
                     f'<p>{escape(font["style"])}</p>{format_links(links, font["name"])}</article>')
        items.append({'name': font['name'], 'links': links})
    (output / 'assets/type-specimens.css').write_text(''.join(declarations), encoding='utf-8')
    shutil.copy2(root / 'assets/type-specimens.js', output / 'assets/type-specimens.js')
    return (
        f'<link rel="stylesheet" href="{versioned(output, "type-specimens.css")}">'
        f'<script defer src="{versioned(output, "type-specimens.js")}"></script>'
        '<section class="type-preview" data-type-preview hidden aria-label="Typeface preview controls">'
        '<div class="type-fields"><label>Try your own text'
        '<input type="text" data-type-text maxlength="80" placeholder="Enter a word or short line" autocomplete="off"></label>'
        '<label><span>Size <output for="type-size">48px</output></span>'
        '<input type="range" id="type-size" data-type-size min="24" max="72" value="48"></label></div>'
        '<div class="type-presets"><button type="button" data-sample="ABCDEFGHIJKLMNOPQRSTUVWXYZ">Uppercase</button>'
        '<button type="button" data-sample="abcdefghijklmnopqrstuvwxyz">Lowercase</button>'
        '<button type="button" data-sample="0123456789">Numbers</button>'
        '<button type="button" data-sample="">Reset</button></div></section>'
        '<div class="tools-grid">' + ''.join(cards) + '</div>', items
    )


def demo_preview(video, title, image, width, height):
    return (f'<section class="tools-media"><h2>{escape(title)}</h2>'
            f'<div class="demo-preview"><img src="{MEDIA}{image}" width="{width}" height="{height}" '
            f'alt="" loading="lazy"><button class="button" type="button" data-video-preview="{video}" '
            f'hidden>Play {escape(title)}</button></div>'
            f'<p><a href="https://www.youtube.com/watch?v={video}">Watch on YouTube</a></p></section>')


def chroma_preview():
    return (
        '<h2>Try the bird footage preview</h2>'
        '<figure class="chroma-demo" data-chroma-preview><div class="chroma-stage" data-background="sunset">'
        f'<img src="{MEDIA}bird-keyed.webp" width="900" height="498" alt="A budgerigar on a replacement background">'
        f'<img class="chroma-source" src="{MEDIA}bird-blue-screen.webp" width="900" height="498" alt="">'
        '</div><div class="chroma-controls" hidden><label>Blue-screen source versus composited still'
        '<input type="range" min="0" max="100" value="50"></label><label>Replacement background'
        '<select><option value="sunset">Sunset</option><option value="studio">Dark studio</option>'
        '<option value="paper">Sketchbook paper</option></select></label></div>'
        '<figcaption>Compare the original blue-screen bird still with the same still after chroma keying.</figcaption></figure>'
    )


def install_creative_tools(root, output, page, versioned, origin, profile):
    data = json.loads((root / 'data/creative-tools.json').read_text(encoding='utf-8'))
    shutil.copy2(root / 'assets/creative-tools.css', output / 'assets/creative-tools.css')
    css = versioned(output, 'creative-tools.css')
    shutil.copy2(root / 'assets/creative-previews.js', output / 'assets/creative-previews.js')
    preview = f'<script defer src="{versioned(output, "creative-previews.js")}"></script>'

    def publish(path, title, description, body, items):
        image, image_alt = SHARE_IMAGES[path]
        page(output, path, title, description, tool_nav(path) + body, css,
             image=MEDIA + image, image_alt=image_alt, schema=collection_schema(origin, profile, path, title, items))

    overview = ''.join(
        f'<article class="release-card"><img src="{MEDIA}{SHARE_IMAGES[url][0]}" width="1200" height="630" '
        f'alt="" decoding="async"><div><h2><a href="{url}">{label}</a></h2><p>{summary}</p></div></article>'
        for url, label, summary in SECTIONS
    )
    publish(TOOLS, 'Creative tools, fonts, SoundFonts, brushes and green-screen footage',
            'Try nine fonts and browse SoundFonts, Photoshop and Procreate brush packs, and green-screen footage by Michael Lambert (3ichael 7ambert).',
            hero('Creative tools', 'I’m Michael Lambert, and I publish these tools as 3ichael 7ambert. Try my typefaces, hear my SoundFonts, see my brushes in use, and preview footage for compositing.')
            + f'<div class="tools-grid tools-gallery">{overview}</div>',
            [{'@type': 'CollectionPage', 'name': label, 'url': origin + url} for url, label, _ in SECTIONS])

    publish(BRUSHES, 'Anatomy brushes for Photoshop and Procreate',
            'Explore two brush packs by 3ichael 7ambert for Photoshop and Procreate, covering anatomy linework, bones, muscles, aliens and outer space.',
            hero('Photoshop & Procreate brushes', 'Brush packs for figure studies, character sketching, and sci-fi illustration.',
                 image='anatomy.webp', size=(760, 760), alt='Anatomy brush examples showing skulls, hands, limbs and muscle linework')
            + demo_preview('jPNbEJfc1vI', 'Anatomy Brushes demo', 'photoshop-brushes-share.jpg', 1200, 630) + preview
            + '<h2>Brush packs</h2>' + release_cards(data['brushes'])
            + '<h2>Using the brushes</h2><p>Check the files listed by your storefront. For an .abr file, import it from the Brushes panel in Photoshop or from the Brush Library in Procreate.</p>',
            [release_schema(item, profile) for item in data['brushes']])

    archive = ''.join(
        f'<li><a href="https://3ichael7ambert.gumroad.com/l/{sku}">{escape(name)} ↗</a></li>'
        for name, sku in data['sound_archive']
    )
    publish(SOUNDFONTS, 'SoundFont downloads and FL Studio instruments',
            'Explore the 599+ Soundfont Collection, SF2 vocal and drum banks, DirectWave instruments, and custom FL Studio Mobile instruments by 3ichael 7ambert.',
            hero('SoundFonts & FL Studio instruments', 'Browse my sample banks for beatbox, jazz scat, vocals, drums and effects. Choose the pack that matches your sampler or music software.',
                 image='soundfont-collection.webp', size=(720, 404), alt='599+ Soundfont Collection cover showing a MIDI piano roll and Michael Lambert')
            + demo_preview('gbIzOVOh-hM', 'SoundFont listening demo', 'soundfonts-share.jpg', 1200, 630) + preview
            + '<h2>Collections and instruments</h2>' + release_cards(data['sound_collections'])
            + '<h2>Individual SF2 banks</h2>' + release_cards(data['sound_sets'])
            + '<h2>Sample-based archive</h2><p>These listings reference samples from games, shows, software or recordings. '
              'Check the underlying sample rights before any public or commercial release.</p>'
            + f'<ul class="release-list">{archive}</ul>'
            + '<h2>Choosing a format</h2><p>Use an SF2-compatible player for .sf2 banks. Pick the DirectWave archive if you use DirectWave. '
              'For FL Studio Mobile, see the dedicated instrument bundle and its current compatibility details on Gumroad.</p>',
            [release_schema(item, profile) for item in (*data['sound_collections'], *data['sound_sets'])])

    specimens, items = publish_font_specimens(root, output, data['fonts'], versioned)
    publish(FONTS, 'Original font downloads and live type specimens',
            'Preview nine typefaces by 3ichael 7ambert, including Balloons, Hardstyle, Stick Figures and Tryptic. Find downloads and licensing on FontSpace and DaFont.',
            hero('Original fonts', 'Nine display, handwriting and illustrated typefaces I released as 3ichael 7ambert. Try a title or short line and compare the letterforms.')
            + specimens
            + '<h2>Downloads and licensing</h2><p>FontSpace marks these fonts free for personal use. DaFont lists five as donationware. '
              'For commercial use, check the individual listing and <a href="/contact/">contact me about licensing</a>.</p>'
            + format_links({'FontSpace designer profile': 'https://www.fontspace.com/3ichael-7ambert',
                            'DaFont designer profile': 'https://www.dafont.com/3ichael-7ambert.d5488'}),
            [release_schema(item, profile) for item in items])
    birds, instruments = data['green_screen']
    publish(GREEN_SCREEN, 'Green-screen and blue-screen footage for video compositing',
            'Preview chroma-key footage by 3ichael 7ambert. Try a blue-screen bird still and browse green-screen guitar and bass footage.',
            hero('Green-screen footage', 'Birds and instrumental performances filmed against solid-color backdrops for video editing and compositing.')
            + chroma_preview() + preview
            + '<h2>Footage collections</h2><div class="tools-grid">'
            + f'<article class="release-card"><h3>{escape(birds["name"])}</h3><p>{escape(birds["description"])}</p>'
              f'{format_links(birds["links"], birds["name"])}</article>'
            + f'<article class="release-card"><h3>{escape(instruments["name"])}</h3>'
              f'<img src="{MEDIA}instrumental-green-screen.webp" width="630" height="597" '
              'alt="A musician playing bass against a bright green background" loading="lazy">'
              f'<p>{escape(instruments["description"])}</p>{format_links(instruments["links"], instruments["name"])}</article></div>',
            [release_schema(item, profile) for item in data['green_screen']])
    return list(SHARE_IMAGES)
