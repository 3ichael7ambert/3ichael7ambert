"""Publish services, contact details and the résumé."""
from html import escape
import json
import shutil

from bs4 import BeautifulSoup


WORK = '/work/'
CONTACT = '/contact/'
EMAIL = 'info@3ichael7ambert.com'
PHONE = '+17203837370'
PHONE_LABEL = '(720) 383-7370'
FORM_ACTION = 'https://shipmyform.com/f/frm_V9xgfJrbK9NBBYMSgSkt'
SERVICES = (
    ('Web design & development',
     'I design and build responsive portfolio sites, business websites, landing pages and interactive tools. I can also refresh an existing site, improve mobile usability and set up a publishing workflow you can maintain.',
     '/', 'Explore the portfolio'),
    ('Technical SEO & search indexing',
     'I audit crawl and indexing issues, improve page titles, descriptions and internal links, and review structured data, redirects, sitemaps and Search Console coverage. I can set up analytics and help you understand what people find in search.',
     CONTACT, 'Ask about SEO'),
    ('Logos, brand design & content management',
     'I design logos and supporting graphics, organize existing assets, and manage website updates, release pages, press kits, content calendars and publishing workflows.',
     '/press/', 'See my press kit'),
    ('Artist management & booking',
     'I help artists, DJs, musicians, performers, entertainers and businesses find and pursue opportunities. I can research venues and events, prepare booking pitches, coordinate availability and follow-ups, and keep track of inquiries and confirmations.',
     '/music/a-rockets-intensity/epk/', 'See an electronic press kit'),
    ('Editorial outreach & publicity',
     'I prepare pitches, bios and press materials for interviews, features, radio and editorial coverage. I can identify outlets suited to your work, handle submissions and follow up with editors or producers.',
     '/press/', 'See published coverage'),
    ('Book editing & publishing support',
     'I help authors revise and copyedit manuscripts, plan page layouts and covers, format print or ebook editions, prepare bookstore metadata and work through self-publishing submissions.',
     '/books/', 'Browse my books'),
    ('Illustrated portraits & custom artwork',
     'Commission a hand-drawn or digital portrait from your reference images. I also create character art, cover illustrations and artwork for personal projects, gifts or releases.',
     '/explore/visual-journey/portraiture/', 'View portrait work'),
    ('Game prototypes & interactive experiences',
     'I design mechanics, interfaces and game art and build browser-playable prototypes that let you playtest an idea.',
     '/play/', 'See playable projects'),
    ('Music & visualizers',
     'I compose music for games and other creative projects and make visualizers and moving artwork for releases.',
     '/music/', 'Explore music and visualizers'),
)


def install_client_pages(root, output, page, versioned, origin, profile):
    shutil.copy2(root / 'assets/client-pages.css', output / 'assets/client-pages.css')
    css = versioned(output, 'client-pages.css')
    cards = ''.join(
        f'<article class="release-card"><h2>{escape(title)}</h2><p>{escape(text)}</p>'
        f'<a href="{url}">{escape(label)}</a></article>'
        for title, text, url, label in SERVICES
    )
    service_schema = {
        '@context': 'https://schema.org', '@type': 'CollectionPage', 'url': origin + WORK,
        'name': 'Creative services and management', 'about': {'@id': profile},
        'mainEntity': {'@type': 'ItemList', 'itemListElement': [
            {'@type': 'ListItem', 'position': index, 'item': {
                '@type': 'Service', 'name': title, 'description': text, 'provider': {'@id': profile},
            }} for index, (title, text, _, _) in enumerate(SERVICES, 1)
        ]},
    }
    page(output, WORK, 'Creative services, SEO, artist management and booking',
         'Work with Denver-based Michael Lambert on website design, technical SEO, branding, content management, artist booking, publicity, book editing and commissioned portraits.',
         '<div class="studio-band client-hero"><div><h1>Services &amp; management</h1>'
         '<p class="page-intro">I work with artists, authors, DJs, performers and businesses on the creative and technical work behind a release, a website or a growing brand.</p>'
         f'<div class="client-actions"><a class="button" href="{CONTACT}">Tell me about your project</a>'
         '<a href="/resume/">View my résumé</a></div></div>'
         '<img src="/assets/media/identity-480.webp" alt="Michael Lambert" width="477" height="480"></div>'
         f'<div class="release-grid client-services">{cards}</div>', css, schema=service_schema)
    topics = ''.join(f'<option>{escape(title)}</option>' for title, *_ in SERVICES)
    contact_schema = {
        '@context': 'https://schema.org', '@type': 'ContactPage', 'url': origin + CONTACT,
        'name': 'Contact Michael Lambert', 'mainEntity': {'@id': profile},
        'about': {'@id': profile, '@type': 'Person', 'name': 'Michael Andrew Lambert Jr.',
                  'contactPoint': {'@type': 'ContactPoint', 'contactType': 'Project and booking inquiries',
                                   'email': EMAIL, 'telephone': PHONE}},
    }
    page(output, CONTACT, 'Contact Michael Lambert for projects and bookings',
         'Email, call or send Michael Lambert a project inquiry about websites, SEO, bookings, press, book publishing and illustrated portrait commissions.',
         '<h1>Contact Michael Lambert</h1><p class="page-intro">Get in touch about a project, booking, '
         'press inquiry or collaboration.</p><div class="contact-layout">'
         '<div class="studio-band contact-details"><h2>Email or call</h2>'
         f'<p><a href="mailto:{EMAIL}">{EMAIL}</a><br><a href="tel:{PHONE}">{PHONE_LABEL}</a></p>'
         f'<p>Based in Denver, Colorado.<br><a href="{WORK}">Browse services</a></p></div>'
         f'<form class="studio-band contact-form" action="{FORM_ACTION}" method="post">'
         '<h2>Send an inquiry</h2><div class="contact-fields">'
         '<label>Your name<input name="name" autocomplete="name" maxlength="120" required></label>'
         '<label>Your email<input type="email" name="email" autocomplete="email" maxlength="254" required></label>'
         '</div><label>What can I help with?<select name="topic" required>'
         f'<option value="">Choose a topic</option>{topics}<option>Something else</option></select></label>'
         '<label>Your message<textarea name="message" rows="7" minlength="10" maxlength="4000" '
         'placeholder="Tell me what you need and share any relevant links or deadlines." required></textarea></label>'
         '<input type="text" name="_gotcha" tabindex="-1" autocomplete="off" hidden>'
         '<input type="hidden" name="_subject" value="New inquiry from 3ichael7ambert.com">'
         f'<input type="hidden" name="_redirect" value="{origin}{CONTACT}thanks/">'
         '<button class="button" type="submit">Send inquiry</button>'
         '<p class="contact-note">ShipMyForm processes your inquiry so I can reply to the email address you enter.</p></form></div>',
         css, schema=contact_schema)
    page(output, CONTACT + 'thanks/', 'Inquiry submitted', 'Contact form confirmation.',
         '<h1>Thanks for reaching out</h1><p class="page-intro">I’ll use the email you provided to reply.</p>'
         f'<a href="{WORK}">Browse services</a>', css, indexable=False)

    career = json.loads((root / 'data/career.json').read_text(encoding='utf-8'))
    academic = BeautifulSoup(career['education'], 'html.parser')
    rows = []
    for heading in academic.find_all('h3'):
        school = heading.find_next_sibling('p')
        if not school:
            continue
        degree = ' '.join(heading.stripped_strings).replace('Govenors', 'Governors')
        institution = ' '.join(school.stripped_strings).replace('Govenors', 'Governors')
        if degree.startswith('Master of Arts Organizational Leadership'):
            institution += ' · 2025'
        rows.append(f'<li><strong>{escape(degree)}</strong><br>{escape(institution)}</li>')
    if not rows:
        raise ValueError('Missing academic record for the public résumé')
    page(output, '/resume/', 'Michael Lambert résumé and education',
         'Read Michael Andrew Lambert Jr.’s résumé, including academic credentials, certifications, software projects and creative work.',
         '<h1>Michael Lambert</h1><p class="page-intro">Software developer and multidisciplinary artist based in Denver, Colorado.</p>'
         f'<p><a class="button" href="{CONTACT}">Contact me about a role or project</a></p>'
         '<h2>Selected work</h2><p>Explore <a href="/skills/">skills and projects</a>, '
         '<a href="/#games">playable games</a>, and <a href="/art/">art and photography</a>.</p>'
         f'<h2>Education</h2><ul class="release-list">{"".join(rows)}</ul>'
         '<h2>Certifications and experience</h2><p>See the <a href="/#background">full experience, certificates, and résumé links</a> in the portfolio.</p>', css)
    return [WORK, CONTACT, '/resume/']
