"""Build a static, searchable portfolio. No network access required."""
import json, re, shutil
from pathlib import Path
from html import escape as e
from bs4 import BeautifulSoup

ROOT=Path(__file__).resolve().parents[1]
def read(name):return json.loads((ROOT/'data'/f'{name}.json').read_text())
def link(url,label,cls='text-link'):
    if not url.startswith(('https://','mailto:','tel:','#','files/')):raise ValueError(f'Unsafe link: {url}')
    return f'<a class="{cls}" href="{e(url,quote=True)}">{e(label)} <span aria-hidden="true">↗</span></a>'
def main():
    media=read('media');gallery=read('gallery');featured=read('featured');books=read('books');career=read('career')
    def img(key,size,alt,cls='',lazy=True):
        m=media.get(key)
        if not m:return ''
        src=m.get(str(size)) or next(v for k,v in m.items() if k.isdigit())
        return f'<img src="{src}" alt="{e(alt,quote=True)}" width="{m["width"]}" height="{m["height"]}" class="{cls}" loading="{"lazy" if lazy else "eager"}" decoding="async">'
    def filters(items,scope):
        categories=['All']+list(dict.fromkeys(x['category'] for x in items))
        return '<div class="filters" role="group" aria-label="Filter '+scope+'">'+''.join(f'<button type="button" data-filter="{e(c)}" data-scope="{scope}" aria-pressed="{str(i==0).lower()}">{e(c)}</button>' for i,c in enumerate(categories))+'</div>'
    gallery_html=''
    for i,g in enumerate(gallery):
        m=media[g['id']]
        gallery_html+=f'''<figure class="art-card" data-category="{e(g['category'])}">
<a class="art-open" href="{m['1600']}" data-gallery="{i}" aria-label="Open {e(g['title'])} in full-screen gallery">{img(g['id'],480,g['alt'])}<span class="expand" aria-hidden="true">↗</span></a>
<figcaption><span>{e(g['title'])}</span><small>{e(g['category'])}</small></figcaption></figure>'''
    cards={}
    for group,items in featured.items():
        cards[group]=''
        for i,x in enumerate(items):
            picture=img(f'{group}-{i}',640,x['title'],'card-image')
            cards[group]+=f'<article class="project-card">{picture}<div class="card-copy"><span class="eyebrow">{e(x["category"])}</span><h3>{e(x["title"])}</h3><p>{e(x["description"])}</p>{link(x["url"],"Listen / explore" if group=="music" else "Visit shop" if group=="stores" else "View project")}</div></article>'
    book_html=''
    for b in books:
        picture=img(b['id'],480,'Cover of '+b['title'],'book-cover')
        if not picture:picture='<div class="book-titleplate" aria-hidden="true"><small>3ichael 7ambert</small><strong>'+e(b['title'])+'</strong></div>'
        book_links = ''.join(link(x['url'], x['label']) for x in b['links'])
        if b.get('film'):
            book_links += link(b['film'], 'Watch the animated storybook')
        book_html+=f'<article class="book-card" data-category="{e(b["category"])}">{picture}<div><span class="eyebrow">{e(b["category"])}</span><h3>{e(b["title"])}</h3><p>{e(b["description"])}</p><div class="book-links">{book_links}</div></div></article>'
    # Keep the extensive career sections, but make them native disclosures.
    career_html=''
    for ident,title in [('education','Education'),('resume','Resumes & experience'),('certificates','Certificates'),('software','Software projects')]:
        fragment=BeautifulSoup(career[ident],'html.parser')
        for h in fragment.select('h1'):h.name='h3'
        for h in fragment.select('h2'):h.name='h3'
        career_html+=f'<details class="career-detail" id="{ident}"><summary>{title}</summary><div class="career-body">{fragment}</div></details>'
    discovered=read('discovered') if (ROOT/'data/discovered.json').exists() else {'items':[]}
    catalog_html=''.join(f'<li data-category="{e(x["category"])}">{link(x["url"],x["title"])}<small>{e(x["category"])} · {"Drunk Yeti" if "drunkyeti" in x["source"] else "3ichael 7ambert"}</small></li>' for x in discovered['items'])
    payload=[{**x,'thumb':media[x['id']]['480'],'large':media[x['id']]['1600']} for x in gallery]
    html=f'''<!doctype html>
<html lang="en" data-theme="sketchbook">
<head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>3ichael 7ambert · Art, music & imagined worlds</title>
<meta name="description" content="The creative world of Michael Andrew Lambert Jr., also known as 3ichael 7ambert. Original art, photography, games, music, books, and Alieno Apparel.">
<meta name="theme-color" content="#f5f2e9"><link rel="canonical" href="https://3ichael7ambert.com/">
<meta property="og:title" content="3ichael 7ambert · Art, music & imagined worlds"><meta property="og:description" content="Original artwork, photographs, games, music and books by Michael Andrew Lambert Jr."><meta property="og:image" content="https://3ichael7ambert.com/assets/media/identity-480.webp"><meta property="og:type" content="website">
<link rel="icon" href="assets/media/identity-480.webp"><link rel="stylesheet" href="assets/site.css">
<script src="assets/theme-init.js"></script><script src="assets/site.js" defer></script><script src="assets/desk.js" defer></script>
</head><body>
<a class="skip-link" href="#main">Skip to content</a>
<div id="atmosphere" aria-hidden="true"></div><div id="drawing-desk"><svg id="desk-ink" aria-hidden="true"></svg><button id="paperclip" type="button" aria-label="Drag paper clip or move it with the arrow keys"><svg viewBox="0 0 48 48" aria-hidden="true"><path d="M29 9L12 27a9 9 0 0013 13L42 22a6 6 0 00-9-9L17 30a3 3 0 004 5l13-14" fill="none" stroke="currentColor" stroke-width="3" stroke-linecap="round"/></svg></button></div><img id="pencil-cursor" src="assets/media/pencil-480.webp" width="40" height="90" alt="" aria-hidden="true" hidden>
<header class="masthead"><a href="#introduction" class="wordmark">3ichael <span>7ambert</span><small>THE CREATIVE NOTEBOOK</small></a><div class="appearance"><label for="theme">Theme</label><select id="theme"><option value="sketchbook">Sketchbook</option><option value="light">Light</option><option value="dark">Dark</option><option value="music">Music</option><option value="art">Art grid</option></select><button id="settings-toggle" aria-expanded="false" aria-controls="effects-settings" type="button">Effects</button></div></header>
<div id="effects-settings" class="settings" hidden><label>Atmosphere <select id="weather"><option value="none">None</option><option value="rain">Rain</option><option value="snow">Snow</option></select></label><label><input type="checkbox" id="pencil-setting"> Follow the mouse with the pencil</label><label><input type="checkbox" id="motion-setting"> Animate background</label><p>Reduced-motion and data-saving preferences are respected.</p></div>
<nav class="section-nav" aria-label="Main navigation"><a href="#design">Art & photography</a><a href="#games">Games</a><a href="#music">Music</a><a href="#arocketsintensity">A Rocket’s Intensity</a><a href="#book">Books</a><a href="#press">Press</a><a href="#clothing">Store</a><a href="#background">About & work</a><a href="#contact">Contact</a></nav>
<main id="main">
<section id="introduction" class="hero">
<div class="hero-copy"><p class="eyebrow">Michael Andrew Lambert Jr. · Colorado</p><h1>A life made<br>of <em>many arts.</em></h1><p class="lead">I’m 3ichael 7ambert. I turn ideas into drawings, photographs, music, games, and stories.</p><p>From a pencil on paper to a world you can play in, this is a collection of the things I make—and the places my imagination takes me.</p><div id="desk-tools" role="group" aria-label="Drawing tools"><button type="button" data-tool="browse" aria-pressed="true">Browse</button><button type="button" data-tool="pencil" aria-pressed="false">Pencil</button><button type="button" data-tool="eraser" aria-pressed="false">Eraser</button><button type="button" data-tool="clip" aria-pressed="false">Paper clip</button></div><div class="hero-actions"><a class="button" href="https://www.youtube.com/watch?v=QOuSoXL5ups">Watch The Curly Caterpillar <span aria-hidden="true">↗</span></a><a class="text-link" href="#design">Open the sketchbook <span aria-hidden="true">↗</span></a><a class="text-link" href="#book">Browse the bookshelf →</a></div><div class="byline">{img('portrait',480,'Michael Andrew Lambert Jr.','avatar',False)}<span>Artist. Author. Developer.<br><small>Always making something.</small></span></div></div>
<div class="hero-art" aria-label="Selected artwork"><figure class="hero-main">{img('urban-colour',480,'Colorful original character illustration','',False)}<figcaption>color, character & a little curiosity</figcaption></figure><figure class="hero-photo">{img('pink-flower',480,'Pink flower macro photograph','',False)}<figcaption>a closer look</figcaption></figure><span class="handnote">There’s more than one<br>way to see a world. ↙</span></div>
</section>
<div class="chapter-rule"><span>DRAWN · CAPTURED · COMPOSED · CODED</span><span>SELECTED WORK / 01</span></div>
<section id="design" class="chapter"><div class="section-heading"><div><p class="eyebrow">01 / The visual notebook</p><h2>Look a little closer.</h2></div><p>Photography, drawn portraits, invented worlds, and experiments in color. Tap any image, then scroll through the full-screen collection.</p></div>
{filters(gallery,'art')}<p class="sr-only" id="art-status" aria-live="polite"></p><div id="art-grid" class="art-grid">{gallery_html}</div>
<div class="section-links">{link('https://www.behance.net/3ichael7ambert','More on Behance')}{link('https://www.deviantart.com/3ichael7ambert','DeviantArt')}{link('https://odonisorphane.artstation.com/','ArtStation')}</div></section>
<section id="games" class="chapter"><div class="section-heading"><div><p class="eyebrow">02 / Playable worlds</p><h2>From sketch to screen.</h2></div><p>Independent games from my original catalog and Drunk Yeti. Explore the worlds, meet the characters, and find something to play.</p></div><div class="project-grid">{cards['games']}</div><div class="section-links">{link('https://drunkyeti.itch.io/','Drunk Yeti catalog')}{link('https://3ichael7ambert.itch.io/','Original itch.io catalog')}{link('https://store.steampowered.com/publisher/3ichael7ambert','Steam publisher')}</div>
<details class="catalog-detail"><summary>Browse the full games & creative downloads catalog</summary><label for="catalog-search">Find a project</label><input id="catalog-search" type="search" placeholder="Search titles, tools, soundtracks…"><p id="catalog-status" class="small" aria-live="polite"></p><ul class="catalog-list">{catalog_html}</ul></details></section>
<section id="music" class="chapter"><div class="section-heading"><div><p class="eyebrow">03 / Sound & story</p><h2>A different kind of mark.</h2></div><p>Songs, instrumental worlds, game soundtracks, and conversations. Choose a record or artist and listen in your favorite place.</p></div><div class="project-grid music-grid">{cards['music']}</div><div class="section-links"><a class="text-link" href="#arocketsintensity">A Rocket’s Intensity listening room ↗</a>{link('https://open.spotify.com/artist/0rWENRqbBZZK4RxUu8Q7CP','A Rocket’s Intensity on Spotify')}{link('https://soundcloud.com/odonisorphane','SoundCloud')}{link('https://www.youtube.com/arocketsintensity','YouTube')}</div><details><summary>Music videos & earlier projects</summary><div class="video-row"><button class="video-load" data-video="dC13XaLhOBY" type="button">▶ Mike on de Mic · watch video</button>{link('https://3ichael7ambert.github.io/tail-myspace/','Think About It Later archive')}{link('https://3ichael7ambert.github.io/DeadSexyMikey-MySpace/','DeadSexyMikey archive')}</div><div id="video-player"></div></details></section>
<section class="chapter" id="arocketsintensity" aria-labelledby="ari-title">
<div class="section-heading"><div><p class="eyebrow">Music project · Denver, Colorado</p><h2 id="ari-title">A Rocket’s Intensity</h2></div><p>Michael Lambert’s solo music project spans instrumental rock, electronic albums, orchestral arrangements, and game soundtracks. Start with the tracks below or explore the releases.</p></div>
<div class="apparel-feature"><img src="assets/media/music-0-640.webp" alt="A Rocket’s Intensity artwork" width="900" height="473" loading="lazy" decoding="async"/><div><h3>Listen here</h3>
<div><h3>Cityscape Catalysm</h3><button class="button ari-player" type="button" data-player="https://w.soundcloud.com/player/?url=https%3A%2F%2Fsoundcloud.com%2Fodonisorphane%2Fa-rockets-intensity-cityscape&amp;auto_play=false&amp;show_comments=false&amp;show_reposts=false&amp;show_teaser=false" data-title="Cityscape Catalysm">Play on this page</button><a class="text-link" href="https://soundcloud.com/odonisorphane/a-rockets-intensity-cityscape">Open on SoundCloud ↗</a></div>
<div><h3>Treasure (These Moments) · demo with Vertical Takeoff</h3><button class="button ari-player" type="button" data-player="https://w.soundcloud.com/player/?url=https%3A%2F%2Fsoundcloud.com%2Fodonisorphane%2Ftreasure-these-moments-ft&amp;auto_play=false&amp;show_comments=false&amp;show_reposts=false&amp;show_teaser=false" data-title="Treasure (These Moments) · demo with Vertical Takeoff">Play on this page</button><a class="text-link" href="https://soundcloud.com/odonisorphane/treasure-these-moments-ft">Open on SoundCloud ↗</a></div>
</div></div>
add this to my 3ichael7ambert website <iframe width="560" height="315" src="https://www.youtube.com/embed/QOuSoXL5ups?si=yJZ9Geh06VlNeXy6" title="YouTube video player" frameborder="0" allow="accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture; web-share" referrerpolicy="strict-origin-when-cross-origin" allowfullscreen></iframe>
<div class="section-links" aria-label="Artist profiles"><a class="text-link" href="https://music.apple.com/us/artist/a-rockets-intensity/576515896">Apple Music ↗</a><a class="text-link" href="https://open.spotify.com/artist/0rWENRqbBZZK4RxUu8Q7CP">Spotify ↗</a><a class="text-link" href="https://soundcloud.com/odonisorphane">SoundCloud ↗</a><a class="text-link" href="https://www.youtube.com/arocketsintensity">YouTube ↗</a></div>
<script>
document.querySelectorAll('.ari-player').forEach(button => button.addEventListener('click', () => {{
  const player = document.createElement('iframe');
  player.title = 'SoundCloud player for ' + button.dataset.title;
  player.src = button.dataset.player.replace('auto_play=false', 'auto_play=true');
  player.allow = 'autoplay';
  player.style.cssText = 'display:block;width:100%;height:166px;border:0';
  button.replaceWith(player);
  player.focus();
}}));
</script>
<h3>Selected releases and projects</h3>
<div class="project-grid"><article class="project-card"><div class="card-copy"><span class="eyebrow">2016 · Electronic instrumentals</span><h3>Spread Love Like Wildfire (Instrumental) [DX]</h3><p>Twelve tracks, including “As the Rain,” “C is for Casey,” and “Forget Her.”</p><a class="text-link" href="https://music.apple.com/id/album/spread-love-like-wildfire-instrumental-dx/1134947749?l=id">Apple Music ↗</a></div></article>
<article class="project-card"><div class="card-copy"><span class="eyebrow">2016 · Soundtrack</span><h3>Xero II</h3><p>Includes “Pagan Interlude,” a short track that also appears on the Hover Rancher soundtrack.</p><a class="text-link" href="https://music.amazon.com/tracks/B01CE94V8Q">Amazon Music ↗</a></div></article>
<article class="project-card"><div class="card-copy"><span class="eyebrow">2017 · EP</span><h3>Interstellar [GP4]</h3><p>An EP from the Interstellar series, alongside the DX and Vox editions.</p><a class="text-link" href="https://music.apple.com/us/album/interstellar-gp4-ep/1228696404">Apple Music ↗</a></div></article>
<article class="project-card"><div class="card-copy"><span class="eyebrow">2025 · Collaboration</span><h3>Ancestors (Act I)</h3><p>The first act of the three-part Ancestors project, credited to DeadSexyMikey, A Rocket’s Intensity, and 3ichael 7ambert.</p><a class="text-link" href="https://music.apple.com/us/album/ancestors-act-i/1797899215">Apple Music ↗</a></div></article>
<article class="project-card"><div class="card-copy"><span class="eyebrow">Game soundtrack</span><h3>Hover Rancher Soundtrack</h3><p>A collection of music by A Rocket’s Intensity, including “Leviticus Longetivity” and “Pagan Interlude.”</p><a class="text-link" href="https://store.steampowered.com/app/4079850/Hover_Rancher_Soundtrack/">Steam ↗</a></div></article>
<article class="project-card"><div class="card-copy"><span class="eyebrow">Arcade game</span><h3>A Rocket’s Intensity</h3><p>The Drunk Yeti Studio arcade dogfighter shares the name. Its Steam page has a playable demo.</p><a class="text-link" href="https://store.steampowered.com/app/2376430/">Steam ↗</a></div></article></div>
<p><a class="text-link" href="https://www.youtube.com/watch?v=O8DT6mpUThA">Watch the Spread Love Like Wildfire [DX] Ultramix ↗</a></p>
</section>
<section id="book" class="chapter"><div class="section-heading"><div><p class="eyebrow">04 / The bookshelf</p><h2>Stories you can keep.</h2></div><p>Art collections, photography, poetry, memoir, and stories for younger readers. Browse by subject and choose an edition at the retailer.</p></div>{filters(books,'books')}<p class="sr-only" id="books-status" aria-live="polite"></p><div class="books-grid">{book_html}</div><div class="section-links">{link('https://www.hoopladigital.com/publisher/3ichael-7ambert/10216095048/titles','Explore library editions on Hoopla')}</div><p class="small">Formats, prices, and availability are listed by each retailer.</p></section>
<section id="press" class="chapter" aria-labelledby="press-heading">
<div class="section-heading"><div><h2 id="press-heading">Press &amp; interviews</h2></div><p>Two features in Krafty Page ChronicleS Magazine.</p></div>
<div class="project-grid">
<article><p class="eyebrow">Story Coordinates</p><h3>Portraitography: Drawn in Many Ways</h3><p>A book spotlight and six-question interview on what changes when I move from graphite to ink.</p><a class="text-link" href="https://magazine.kvinc.org/story-coordinates/portraitography-drawn-in-many-ways-michael-lambert/">Read the book feature and interview</a></article>
<article><p class="eyebrow">Men of the World — Beyond the Silence</p><h3>Beyond the Portrait</h3><p>A companion artist feature with four credited works and a look at the choices behind them.</p><a class="text-link" href="https://magazine.kvinc.org/men-of-the-world/michael-lambert-beyond-the-portrait/">Read the artist feature</a></article>
</div></section>
<section id="clothing" class="chapter"><div class="section-heading"><div><p class="eyebrow">05 / Take a little art with you</p><h2>Off the page.</h2></div><p>Artwork to wear, hang, collect, or create with. Find the right shop for what you’re looking for.</p></div><div class="apparel-feature">{img('cherry-shirt',480,'Cherry blossom print apparel by 3ichael 7ambert')}<div><span class="eyebrow">Alieno Apparel</span><h3>Art in everyday motion.</h3><p>My clothing design work brings illustration, abstract pattern, and all-over color to wearable forms.</p><a href="#design" class="text-link" data-apparel-filter>See the apparel work →</a></div></div><div class="project-grid">{cards['stores']}</div><details><summary>Other storefronts & original resources</summary><div class="section-links">{link('https://society6.com/3ichael7ambert/','Society6')}{link('https://www.ebay.com/usr/3ichael7ambert','eBay')}{link('https://www.redbubble.com/people/drunkyeti/shop','Drunk Yeti merchandise')}{link('https://3ichael7ambert.itch.io/','Original creative resources')}</div></details></section>
<section id="background" class="chapter"><div class="section-heading"><div><p class="eyebrow">06 / Behind the work</p><h2>Curiosity connects it all.</h2></div><p>I work across art, software, music, and storytelling. Explore my professional background, education, and projects below.</p></div>{career_html}</section>
<section id="contact" class="chapter contact"><p class="eyebrow">Let’s make something</p><h2>Have an idea in mind?</h2><p>For creative work, collaborations, and professional opportunities:</p>{link('mailto:mlambertbusiness@gmail.com','mlambertbusiness@gmail.com','contact-link')}<div class="section-links">{link('https://www.linkedin.com/in/3ichael7ambert','LinkedIn')}{link('https://github.com/3ichael7ambert','GitHub')}{link('https://www.instagram.com/deadsexymikey/','Instagram')}{link('https://www.facebook.com/3ichael7ambertOfficial','Facebook')}{link('files/vcard.vcf','Save my contact')}</div></section>
</main><footer><span>© 3ichael 7ambert · Michael Andrew Lambert Jr.</span><a href="#introduction">Back to the beginning ↑</a></footer>
<dialog id="lightbox" aria-labelledby="lightbox-title"><div class="lightbox-bar"><h2 id="lightbox-title">The visual notebook</h2><span id="lightbox-count" role="status"></span><button id="close-lightbox" type="button" aria-label="Close full-screen gallery">Close ×</button></div><div id="lightbox-scroll" tabindex="0" aria-label="Scroll through artworks"></div><div class="lightbox-controls"><button id="previous-art" aria-label="Previous artwork" type="button">↑ Previous</button><span>Scroll to explore</span><button id="next-art" aria-label="Next artwork" type="button">Next ↓</button></div></dialog>
<script type="application/json" id="gallery-data">{json.dumps(payload,ensure_ascii=False).replace('</','<\\/')}</script>
</body></html>'''
    html=html.replace('<select id="theme">','<select id="theme" aria-label="Theme">')
    report=ROOT/'docs/link-check.json'
    if report.exists():
        unavailable={x['url'] for x in json.loads(report.read_text())['results'] if x['status']==404}
        document=BeautifulSoup(html,'html.parser')
        for anchor in document.select('a[href]'):
            if anchor['href'] in unavailable:
                anchor.name='span';del anchor['href']
                anchor.string=anchor.get_text(' ',strip=True).replace('↗','').strip()+' (public link unavailable)'
        html=str(document)
    (ROOT/'index.html').write_text(html)
    print(f'Built {len(gallery)} artworks, {len(books)} books, {len(discovered["items"])} catalog links.')
if __name__=='__main__':main()
