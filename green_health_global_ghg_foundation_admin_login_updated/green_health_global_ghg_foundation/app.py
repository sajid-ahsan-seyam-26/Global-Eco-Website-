import os
import sqlite3
from datetime import datetime
from functools import wraps
from pathlib import Path
from urllib.parse import urlparse

from flask import (
    Flask, abort, flash, g, redirect, render_template,
    request, session, url_for
)
from werkzeug.security import check_password_hash, generate_password_hash
from werkzeug.utils import secure_filename

BASE_DIR = Path(__file__).resolve().parent
INSTANCE_DIR = BASE_DIR / 'instance'
UPLOAD_DIR = BASE_DIR / 'static' / 'uploads'
INSTANCE_DIR.mkdir(exist_ok=True)
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)

app = Flask(__name__, instance_path=str(INSTANCE_DIR), instance_relative_config=True)
app.config.update(
    SECRET_KEY=os.environ.get('SECRET_KEY', 'change-this-secret-key-before-production'),
    DATABASE=str(INSTANCE_DIR / 'green_health_global.sqlite3'),
    MAX_CONTENT_LENGTH=6 * 1024 * 1024,
)

ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'webp', 'gif', 'svg'}


def get_db():
    if 'db' not in g:
        g.db = sqlite3.connect(app.config['DATABASE'])
        g.db.row_factory = sqlite3.Row
    return g.db


@app.teardown_appcontext
def close_db(error=None):
    db = g.pop('db', None)
    if db is not None:
        db.close()


def query(sql, args=(), one=False):
    cur = get_db().execute(sql, args)
    rows = cur.fetchall()
    cur.close()
    return (rows[0] if rows else None) if one else rows


def execute(sql, args=()):
    db = get_db()
    cur = db.execute(sql, args)
    db.commit()
    return cur.lastrowid


def slugify(value):
    value = (value or '').strip().lower()
    safe = []
    last_dash = False
    for ch in value:
        if ch.isalnum():
            safe.append(ch)
            last_dash = False
        elif not last_dash:
            safe.append('-')
            last_dash = True
    return ''.join(safe).strip('-') or 'item'


def login_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if not session.get('admin_id'):
            return redirect(url_for('admin_login', next=request.path))
        return view(*args, **kwargs)
    return wrapped


def safe_next_url(target):
    if not target:
        return url_for('admin_dashboard')
    ref = urlparse(request.host_url)
    test = urlparse(target)
    if test.scheme and test.netloc and test.netloc != ref.netloc:
        return url_for('admin_dashboard')
    return target


def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS


def save_upload(file_storage):
    if not file_storage or not file_storage.filename or not allowed_file(file_storage.filename):
        return None
    filename = secure_filename(file_storage.filename)
    timestamp = datetime.utcnow().strftime('%Y%m%d%H%M%S')
    final_name = f'{timestamp}-{filename}'
    file_storage.save(UPLOAD_DIR / final_name)
    return f'/static/uploads/{final_name}'


SCHEMA = [
    '''CREATE TABLE IF NOT EXISTS admins (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT UNIQUE NOT NULL,
        password_hash TEXT NOT NULL,
        created_at TEXT NOT NULL
    )''',
    '''CREATE TABLE IF NOT EXISTS settings (
        key TEXT PRIMARY KEY,
        value TEXT NOT NULL
    )''',
    '''CREATE TABLE IF NOT EXISTS programs (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        title TEXT NOT NULL,
        slug TEXT UNIQUE NOT NULL,
        category TEXT NOT NULL,
        summary TEXT NOT NULL,
        body TEXT NOT NULL,
        image_url TEXT,
        goal TEXT,
        is_featured INTEGER DEFAULT 0,
        created_at TEXT NOT NULL
    )''',
    '''CREATE TABLE IF NOT EXISTS articles (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        title TEXT NOT NULL,
        slug TEXT UNIQUE NOT NULL,
        excerpt TEXT NOT NULL,
        body TEXT NOT NULL,
        image_url TEXT,
        published_at TEXT NOT NULL,
        is_published INTEGER DEFAULT 1
    )''',
    '''CREATE TABLE IF NOT EXISTS events (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        title TEXT NOT NULL,
        event_date TEXT NOT NULL,
        location TEXT NOT NULL,
        description TEXT NOT NULL,
        image_url TEXT
    )''',
    '''CREATE TABLE IF NOT EXISTS team_members (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        role TEXT NOT NULL,
        bio TEXT,
        image_url TEXT,
        sort_order INTEGER DEFAULT 0
    )''',
    '''CREATE TABLE IF NOT EXISTS partners (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        description TEXT,
        website TEXT,
        logo_url TEXT
    )''',
    '''CREATE TABLE IF NOT EXISTS contact_messages (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        email TEXT NOT NULL,
        phone TEXT,
        subject TEXT NOT NULL,
        message TEXT NOT NULL,
        created_at TEXT NOT NULL,
        is_read INTEGER DEFAULT 0
    )''',
    '''CREATE TABLE IF NOT EXISTS volunteers (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        email TEXT NOT NULL,
        phone TEXT,
        area TEXT NOT NULL,
        message TEXT,
        created_at TEXT NOT NULL
    )''',
    '''CREATE TABLE IF NOT EXISTS donations (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        email TEXT NOT NULL,
        phone TEXT,
        amount INTEGER NOT NULL,
        cause TEXT NOT NULL,
        message TEXT,
        created_at TEXT NOT NULL
    )''',
    '''CREATE TABLE IF NOT EXISTS newsletters (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        email TEXT UNIQUE NOT NULL,
        created_at TEXT NOT NULL
    )''',
]

SEED_SETTINGS = {
    'organization_name': 'Green Health Global',
    'tagline': 'GHG Foundation',
    'focus_line': 'Health & Climate Nexus',
    'phone_office': '+880 1601-842006',
    'phone_cell': '+880 1601-842006',
    'email_primary': 'greenhealthbd22@gmail.com',
    'email_director': 'greenhealthbd22@gmail.com',
    'website': 'www.greenhealthbd.org',
    'address': 'House #3, 2nd Floor, Road #35, Sector #7, Uttara, Dhaka-1230, Bangladesh',
    'director_name': 'Md. Arif Shaharia Akonda',
    'director_title': 'Executive Director & Founder',
    'facebook_url': 'https://www.facebook.com/greenhealthglobal/',
    'instagram_url': 'https://www.instagram.com/green.healthglobal/',
    'admin_notice': 'Default admin credentials are admin / GreenHealth@2026. Change them immediately before client handover.'
}

SEED_PROGRAMS = [
    ('Health & Well-being', 'Health & Climate Nexus', 'Free medical camps, health screenings and prevention-focused education for underserved communities.', 'Green Health Global promotes healthier communities through free medical camps, basic health screenings, maternal, child and reproductive health awareness, mental health awareness, nutrition support, vaccination guidance and climate-related health risk reduction. The work is designed to make practical health knowledge accessible to families, schools and community groups.', '/static/img/official/sherpur-medical-camp-01.jpeg', 'Improve community access to basic health awareness, screening and prevention services.', 1),
    ('Climate & Environment', 'Climate & Environment', 'Climate education, tree plantation, clean energy awareness and conservation initiatives.', 'This program builds public understanding of climate risks and practical environmental action. It includes climate education, awareness sessions, tree plantation, green initiatives, rooftop gardening, urban agriculture, renewable and clean energy promotion, and environmental conservation programs.', '/static/img/official/baust-youth-leadership-seminar-01.jpeg', 'Strengthen climate resilience through education, local action and green initiatives.', 1),
    ('Education & Youth Development', 'Education & Skills', 'Access to education, awareness programs, leadership training and youth volunteer engagement.', 'Green Health Global empowers young people through education support, skill development, leadership engagement and awareness programs. The organization believes youth-led change can turn knowledge into action and create sustainable impact for present and future generations.', '/static/img/official/trishal-school-health-program-01.jpeg', 'Empower youth with skills, confidence and responsible leadership opportunities.', 1),
    ('Food Security & Nutrition', 'Food Security', 'Nutrition-focused food initiatives, sustainable agriculture support and local food system awareness.', 'Food security is connected to health, climate and livelihood. This program supports community gardening, sustainable agriculture awareness, nutrition-focused food initiatives, farmer and local food system support, and practical messages that help communities build resilience.', '/static/img/official/awareness-posters-03.jpeg', 'Promote nutrition, sustainable food practices and climate-smart community resilience.', 0),
    ('Economic Empowerment', 'Economic Empowerment', 'Youth entrepreneurship, green job promotion and livelihood-oriented skill development.', 'This program connects sustainable development with dignified economic opportunity. It focuses on youth entrepreneurship support, green job promotion, livelihood and skill-based training, and community-based economic initiatives that protect both people and the planet.', '/static/img/official/reset-earth-magazine-01.jpeg', 'Support sustainable livelihood, green jobs and community-based economic initiatives.', 0),
    ('Policy, Research & Collaboration', 'Research & Collaboration', 'Evidence-based research, collaborative action and global partnerships for sustainable development.', 'Green Health Global encourages innovation, research, transparent communication and partnerships. This track supports evidence-based policy dialogue, research activities, publications, institutional collaboration and local-to-global knowledge sharing.', '/static/img/official/reset-earth-magazine-03.jpeg', 'Drive evidence-based action through research, collaboration and responsible partnerships.', 0),
    ('Disaster Response & Community Support', 'Community Support', 'Emergency relief, medical aid, rehabilitation support and community resilience-building.', 'This program supports communities during and after crisis situations through emergency relief, medical aid, rehabilitation support and resilience-building initiatives. It reflects the organization’s commitment to timely support and long-term community recovery.', '/static/img/official/community-iftar-support-01.jpeg', 'Provide timely support and strengthen long-term community resilience.', 0),
]

SEED_ARTICLES = [
    ('Reset Earth Magazine', 'A youth-led publication platform highlighting climate, health, environment and social awareness.', 'Reset Earth Magazine reflects Green Health Global’s commitment to public learning, youth voice and evidence-aware communication. It can be used to publish feature articles, field stories, research summaries, awareness content and community updates related to climate, health, environment and sustainable development.', '/static/img/official/reset-earth-magazine-05.jpeg'),
    ('Green Health Awareness Toolkit', 'A simple awareness toolkit for public health and environmental action.', 'The awareness toolkit turns practical messages into easy steps that communities can understand and apply. It supports campaigns on health, hygiene, climate awareness, clean surroundings, food responsibility and youth participation.', '/static/img/official/green-health-awareness-toolkit.jpeg'),
    ('Youth Leadership and Awareness Program', 'Campus and school-based sessions that encourage responsible youth-led action.', 'Green Health Global organizes awareness sessions and youth leadership programs to help students understand the connection between health, climate resilience, education, food systems and community responsibility.', '/static/img/official/baust-youth-leadership-seminar-04.jpeg'),
    ('Free Medical Camp and Health Screening', 'Community health support through field-based medical service and awareness.', 'Field activities such as medical camps and health screening sessions bring basic support closer to communities while also creating opportunities for health education, prevention guidance and public trust.', '/static/img/official/sherpur-medical-camp-02.jpeg'),
]

SEED_EVENTS = [
    ('Green Health Care: Free Medical Camp', '2026-11-04', 'Trishal, Mymensingh', 'Free medical camp, dental camp, blood grouping and public health awareness program focused on climate change and health issues.', '/static/img/official/green-health-care-camp-poster.jpeg'),
    ('Medical Camp in Sherpur', '2026-06-15', 'Sherpur, Bangladesh', 'Community medical support and health screening activity serving local people with field-level care.', '/static/img/official/sherpur-medical-camp-04.jpeg'),
    ('Youth Leadership and Awareness Program', '2026-06-15', 'BAUST Campus', 'Seminar and awareness program focused on youth leadership, health and environmental responsibility.', '/static/img/official/baust-youth-leadership-seminar-03.jpeg'),
    ('Trishal School Health Awareness Program', '2026-06-15', 'Trishal, Mymensingh', 'School-based awareness activity with students, volunteers and local partners.', '/static/img/official/trishal-school-health-program-03.jpeg'),
    ('Community Iftar Support Activity', '2026-06-15', 'Bangladesh', 'Community support and food-sharing initiative organized with local participants.', '/static/img/official/community-iftar-support-02.jpeg'),
    ('Education Support Activity', '2026-06-15', 'Bangladesh', 'Education support initiative for students and community members.', '/static/img/official/education-support-02.jpeg'),
]

SEED_TEAM = [
    ('Md. Arif Shaharia Akonda', 'Executive Director & Founder', 'Founder and lead coordinator of Green Health Global, working to connect public health, climate resilience, education and youth-led community action.', '/static/img/official/ghg-logo.jpeg', 1),
    ('Green Health Global Team', 'Health, Climate & Community Development Unit', 'A youth-led coordination team supporting awareness programs, field activities, research, partnerships and community engagement.', '/static/img/official/trishal-school-health-program-02.jpeg', 2),
]

FOCUS_AREAS = [
    'Health & Well-being',
    'Climate & Environment',
    'Education & Skills Development',
    'Food Security & Nutrition',
    'Economic Empowerment',
    'Policy, Research & Collaboration',
    'Disaster Relief & Rehabilitation',
]

CORE_VALUES = [
    ('Empowerment', 'Youth-driven change that helps communities act with confidence.'),
    ('Collaboration', 'Partnerships for practical, measurable and inclusive impact.'),
    ('Integrity', 'Transparency, accountability and responsible communication.'),
    ('Sustainability', 'Protecting resources for present and future generations.'),
    ('Innovation', 'Creative solutions for complex health and climate challenges.'),
]

SDG_CARDS = [
    ('3', 'Good Health & Well-being'),
    ('7', 'Affordable & Clean Energy'),
    ('11', 'Sustainable Cities & Communities'),
    ('13', 'Climate Action'),
    ('15', 'Life on Land'),
    ('17', 'Partnerships for the Goals'),
]

GALLERY_GROUPS = [
    ('Medical Camp — Sherpur', [
        '/static/img/official/sherpur-medical-camp-01.jpeg','/static/img/official/sherpur-medical-camp-02.jpeg','/static/img/official/sherpur-medical-camp-03.jpeg','/static/img/official/sherpur-medical-camp-04.jpeg','/static/img/official/sherpur-medical-camp-05.jpeg','/static/img/official/sherpur-medical-camp-06.jpeg','/static/img/official/sherpur-medical-camp-07.jpeg','/static/img/official/sherpur-medical-camp-08.jpeg'
    ]),
    ('Trishal School Health Program', [
        '/static/img/official/trishal-school-health-program-01.jpeg','/static/img/official/trishal-school-health-program-02.jpeg','/static/img/official/trishal-school-health-program-03.jpeg','/static/img/official/trishal-school-health-program-04.jpeg','/static/img/official/trishal-school-health-program-05.jpeg','/static/img/official/trishal-school-health-program-06.jpeg','/static/img/official/trishal-school-health-program-07.jpeg','/static/img/official/trishal-school-health-program-08.jpeg','/static/img/official/trishal-school-health-program-09.jpeg','/static/img/official/trishal-school-health-program-10.jpeg','/static/img/official/trishal-school-health-program-11.jpeg'
    ]),
    ('BAUST Youth Leadership & Awareness Program', [
        '/static/img/official/baust-youth-leadership-seminar-01.jpeg','/static/img/official/baust-youth-leadership-seminar-02.jpeg','/static/img/official/baust-youth-leadership-seminar-03.jpeg','/static/img/official/baust-youth-leadership-seminar-04.jpeg','/static/img/official/baust-youth-leadership-seminar-05.jpeg','/static/img/official/baust-youth-leadership-seminar-06.jpeg','/static/img/official/baust-youth-leadership-seminar-07.jpeg'
    ]),
    ('Community Support & Education', [
        '/static/img/official/community-iftar-support-01.jpeg','/static/img/official/community-iftar-support-02.jpeg','/static/img/official/education-support-01.jpeg','/static/img/official/education-support-02.jpeg','/static/img/official/award-recognition-01.jpeg'
    ]),
    ('Brochure, Posters & Publications', [
        '/static/img/official/ghg-logo.jpeg','/static/img/official/ghg-brochure-front.jpeg','/static/img/official/ghg-brochure-inside.jpeg','/static/img/official/green-health-care-camp-poster.jpeg','/static/img/official/green-health-awareness-toolkit.jpeg','/static/img/official/awareness-posters-01.jpeg','/static/img/official/awareness-posters-02.jpeg','/static/img/official/awareness-posters-03.jpeg','/static/img/official/reset-earth-magazine-01.jpeg','/static/img/official/reset-earth-magazine-02.jpeg','/static/img/official/reset-earth-magazine-03.jpeg','/static/img/official/reset-earth-magazine-04.jpeg','/static/img/official/reset-earth-magazine-05.jpeg','/static/img/official/reset-earth-magazine-06.jpeg'
    ]),
]

FLAGSHIP_PROJECT = {
    'name': 'Urban Green Power Bangladesh (UGPB)',
    'subtitle': 'Integrated Solar-Agrivoltaic & Digital Health Hubs',
    'description': 'UGPB is an innovative initiative designed to integrate renewable energy, climate-smart agriculture and digital healthcare into community-based development hubs across Bangladesh.',
    'image': '/static/img/official/awareness-posters-03.jpeg'
}


def init_db():
    db = get_db()
    for statement in SCHEMA:
        db.execute(statement)
    db.commit()
    if not query('SELECT id FROM admins LIMIT 1', one=True):
        execute('INSERT INTO admins (username, password_hash, created_at) VALUES (?, ?, ?)', (
            'admin', generate_password_hash('GreenHealth@2026'), datetime.utcnow().isoformat(timespec='seconds')
        ))
    for key, value in SEED_SETTINGS.items():
        execute('INSERT OR IGNORE INTO settings (key, value) VALUES (?, ?)', (key, value))
    if not query('SELECT id FROM programs LIMIT 1', one=True):
        for title, category, summary, body, image_url, goal, featured in SEED_PROGRAMS:
            execute('''INSERT INTO programs (title, slug, category, summary, body, image_url, goal, is_featured, created_at)
                       VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)''', (
                title, slugify(title), category, summary, body, image_url, goal, featured, datetime.utcnow().isoformat(timespec='seconds')
            ))
    if not query('SELECT id FROM articles LIMIT 1', one=True):
        for title, excerpt, body, image_url in SEED_ARTICLES:
            execute('''INSERT INTO articles (title, slug, excerpt, body, image_url, published_at, is_published)
                       VALUES (?, ?, ?, ?, ?, ?, 1)''', (
                title, slugify(title), excerpt, body, image_url, datetime.utcnow().strftime('%Y-%m-%d')
            ))
    if not query('SELECT id FROM events LIMIT 1', one=True):
        for title, event_date, location, description, image_url in SEED_EVENTS:
            execute('INSERT INTO events (title, event_date, location, description, image_url) VALUES (?, ?, ?, ?, ?)', (title, event_date, location, description, image_url))
    if not query('SELECT id FROM team_members LIMIT 1', one=True):
        for name, role, bio, image_url, sort_order in SEED_TEAM:
            execute('INSERT INTO team_members (name, role, bio, image_url, sort_order) VALUES (?, ?, ?, ?, ?)', (name, role, bio, image_url, sort_order))


@app.before_request
def before_request():
    init_db()
    settings_rows = query('SELECT key, value FROM settings')
    g.site = {row['key']: row['value'] for row in settings_rows}


@app.context_processor
def inject_globals():
    return {'site': getattr(g, 'site', {}), 'current_year': datetime.utcnow().year, 'focus_areas': FOCUS_AREAS, 'core_values': CORE_VALUES, 'sdg_cards': SDG_CARDS, 'flagship_project': FLAGSHIP_PROJECT}


@app.route('/')
def index():
    programs = query('SELECT * FROM programs ORDER BY is_featured DESC, id ASC LIMIT 6')
    articles = query('SELECT * FROM articles WHERE is_published=1 ORDER BY published_at DESC LIMIT 3')
    events = query('SELECT * FROM events ORDER BY event_date ASC LIMIT 2')
    return render_template('index.html', programs=programs, articles=articles, events=events)


@app.route('/about')
def about():
    team = query('SELECT * FROM team_members ORDER BY sort_order, id')
    return render_template('about.html', team=team)


@app.route('/programs')
def programs():
    category = request.args.get('category', '').strip()
    if category:
        rows = query('SELECT * FROM programs WHERE category=? ORDER BY id', (category,))
    else:
        rows = query('SELECT * FROM programs ORDER BY category, id')
    categories = query('SELECT DISTINCT category FROM programs ORDER BY category')
    return render_template('programs.html', programs=rows, categories=categories, selected_category=category)


@app.route('/programs/<slug>')
def program_detail(slug):
    program = query('SELECT * FROM programs WHERE slug=?', (slug,), one=True)
    if not program:
        abort(404)
    related = query('SELECT * FROM programs WHERE slug != ? ORDER BY RANDOM() LIMIT 3', (slug,))
    return render_template('program_detail.html', program=program, related=related)


@app.route('/impact')
def impact():
    programs_count = query('SELECT COUNT(*) AS c FROM programs', one=True)['c']
    articles_count = query('SELECT COUNT(*) AS c FROM articles', one=True)['c']
    volunteers_count = query('SELECT COUNT(*) AS c FROM volunteers', one=True)['c']
    return render_template('impact.html', programs_count=programs_count, articles_count=articles_count, volunteers_count=volunteers_count)


@app.route('/news')
@app.route('/magazine')
def news():
    articles = query('SELECT * FROM articles WHERE is_published=1 ORDER BY published_at DESC')
    return render_template('news.html', articles=articles)


@app.route('/news/<slug>')
def article_detail(slug):
    article = query('SELECT * FROM articles WHERE slug=? AND is_published=1', (slug,), one=True)
    if not article:
        abort(404)
    return render_template('article_detail.html', article=article)


@app.route('/events')
@app.route('/activities')
def events():
    rows = query('SELECT * FROM events ORDER BY event_date ASC')
    return render_template('events.html', events=rows)


@app.route('/flagship')
def flagship():
    return render_template('flagship.html')


@app.route('/gallery')
def gallery():
    return render_template('gallery.html', groups=GALLERY_GROUPS)


@app.route('/volunteer', methods=['GET', 'POST'])
def volunteer():
    if request.method == 'POST':
        execute('''INSERT INTO volunteers (name, email, phone, area, message, created_at)
                   VALUES (?, ?, ?, ?, ?, ?)''', (
            request.form['name'].strip(), request.form['email'].strip(), request.form.get('phone', '').strip(),
            request.form['area'].strip(), request.form.get('message', '').strip(), datetime.utcnow().isoformat(timespec='seconds')
        ))
        flash('Thank you for applying. Our team will contact you soon.', 'success')
        return redirect(url_for('volunteer'))
    return render_template('volunteer.html')


@app.route('/donate', methods=['GET', 'POST'])
def donate():
    programs = query('SELECT title FROM programs ORDER BY title')
    if request.method == 'POST':
        amount = int(request.form.get('amount') or 0)
        if amount <= 0:
            flash('Please enter a valid amount.', 'error')
            return redirect(url_for('donate'))
        execute('''INSERT INTO donations (name, email, phone, amount, cause, message, created_at)
                   VALUES (?, ?, ?, ?, ?, ?, ?)''', (
            request.form['name'].strip(), request.form['email'].strip(), request.form.get('phone', '').strip(),
            amount, request.form['cause'].strip(), request.form.get('message', '').strip(), datetime.utcnow().isoformat(timespec='seconds')
        ))
        flash('Donation pledge submitted. Please contact the office for payment confirmation.', 'success')
        return redirect(url_for('donate'))
    return render_template('donate.html', programs=programs)


@app.route('/contact', methods=['GET', 'POST'])
def contact():
    if request.method == 'POST':
        execute('''INSERT INTO contact_messages (name, email, phone, subject, message, created_at)
                   VALUES (?, ?, ?, ?, ?, ?)''', (
            request.form['name'].strip(), request.form['email'].strip(), request.form.get('phone', '').strip(),
            request.form['subject'].strip(), request.form['message'].strip(), datetime.utcnow().isoformat(timespec='seconds')
        ))
        flash('Your message has been received. We will respond as soon as possible.', 'success')
        return redirect(url_for('contact'))
    return render_template('contact.html')


@app.route('/newsletter', methods=['POST'])
def newsletter():
    email = request.form.get('email', '').strip().lower()
    if email:
        try:
            execute('INSERT INTO newsletters (email, created_at) VALUES (?, ?)', (email, datetime.utcnow().isoformat(timespec='seconds')))
            flash('You are subscribed to Green Health Global updates.', 'success')
        except sqlite3.IntegrityError:
            flash('This email is already subscribed.', 'info')
    return redirect(request.referrer or url_for('index'))


@app.route('/admin/login', methods=['GET', 'POST'])
def admin_login():
    if request.method == 'POST':
        username = request.form['username'].strip()
        password = request.form['password']
        admin = query('SELECT * FROM admins WHERE username=?', (username,), one=True)
        if admin and check_password_hash(admin['password_hash'], password):
            session.clear()
            session['admin_id'] = admin['id']
            session['admin_username'] = admin['username']
            flash('Welcome back.', 'success')
            return redirect(safe_next_url(request.args.get('next')))
        flash('Invalid username or password.', 'error')
    return render_template('admin/login.html')


@app.route('/admin/logout')
def admin_logout():
    session.clear()
    flash('You have been logged out.', 'info')
    return redirect(url_for('admin_login'))


@app.route('/admin')
@login_required
def admin_dashboard():
    counts = {
        'messages': query('SELECT COUNT(*) AS c FROM contact_messages', one=True)['c'],
        'volunteers': query('SELECT COUNT(*) AS c FROM volunteers', one=True)['c'],
        'donations': query('SELECT COUNT(*) AS c FROM donations', one=True)['c'],
        'programs': query('SELECT COUNT(*) AS c FROM programs', one=True)['c'],
        'articles': query('SELECT COUNT(*) AS c FROM articles', one=True)['c'],
        'newsletter': query('SELECT COUNT(*) AS c FROM newsletters', one=True)['c'],
    }
    messages = query('SELECT * FROM contact_messages ORDER BY id DESC LIMIT 5')
    volunteers = query('SELECT * FROM volunteers ORDER BY id DESC LIMIT 5')
    return render_template('admin/dashboard.html', counts=counts, messages=messages, volunteers=volunteers)


@app.route('/admin/messages')
@login_required
def admin_messages():
    rows = query('SELECT * FROM contact_messages ORDER BY id DESC')
    return render_template('admin/submissions.html', title='Contact Messages', rows=rows, kind='messages')


@app.route('/admin/volunteers')
@login_required
def admin_volunteers():
    rows = query('SELECT * FROM volunteers ORDER BY id DESC')
    return render_template('admin/submissions.html', title='Volunteer Applications', rows=rows, kind='volunteers')


@app.route('/admin/donations')
@login_required
def admin_donations():
    rows = query('SELECT * FROM donations ORDER BY id DESC')
    return render_template('admin/submissions.html', title='Donation Pledges', rows=rows, kind='donations')


@app.route('/admin/programs', methods=['GET', 'POST'])
@login_required
def admin_programs():
    if request.method == 'POST':
        title = request.form['title'].strip()
        image_url = save_upload(request.files.get('image_file')) or request.form.get('image_url', '').strip()
        execute('''INSERT INTO programs (title, slug, category, summary, body, image_url, goal, is_featured, created_at)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)''', (
            title, slugify(title), request.form['category'].strip(), request.form['summary'].strip(), request.form['body'].strip(),
            image_url, request.form.get('goal', '').strip(), 1 if request.form.get('is_featured') else 0,
            datetime.utcnow().isoformat(timespec='seconds')
        ))
        flash('Program added.', 'success')
        return redirect(url_for('admin_programs'))
    rows = query('SELECT * FROM programs ORDER BY id DESC')
    return render_template('admin/programs.html', programs=rows, editing=None)


@app.route('/admin/programs/<int:item_id>/edit', methods=['GET', 'POST'])
@login_required
def admin_program_edit(item_id):
    item = query('SELECT * FROM programs WHERE id=?', (item_id,), one=True)
    if not item:
        abort(404)
    if request.method == 'POST':
        title = request.form['title'].strip()
        image_url = save_upload(request.files.get('image_file')) or request.form.get('image_url', '').strip() or item['image_url']
        execute('''UPDATE programs SET title=?, slug=?, category=?, summary=?, body=?, image_url=?, goal=?, is_featured=? WHERE id=?''', (
            title, slugify(title), request.form['category'].strip(), request.form['summary'].strip(), request.form['body'].strip(),
            image_url, request.form.get('goal', '').strip(), 1 if request.form.get('is_featured') else 0, item_id
        ))
        flash('Program updated.', 'success')
        return redirect(url_for('admin_programs'))
    rows = query('SELECT * FROM programs ORDER BY id DESC')
    return render_template('admin/programs.html', programs=rows, editing=item)


@app.route('/admin/programs/<int:item_id>/delete', methods=['POST'])
@login_required
def admin_program_delete(item_id):
    execute('DELETE FROM programs WHERE id=?', (item_id,))
    flash('Program deleted.', 'info')
    return redirect(url_for('admin_programs'))


@app.route('/admin/articles', methods=['GET', 'POST'])
@login_required
def admin_articles():
    if request.method == 'POST':
        title = request.form['title'].strip()
        image_url = save_upload(request.files.get('image_file')) or request.form.get('image_url', '').strip()
        execute('''INSERT INTO articles (title, slug, excerpt, body, image_url, published_at, is_published)
                   VALUES (?, ?, ?, ?, ?, ?, ?)''', (
            title, slugify(title), request.form['excerpt'].strip(), request.form['body'].strip(), image_url,
            request.form.get('published_at') or datetime.utcnow().strftime('%Y-%m-%d'), 1 if request.form.get('is_published') else 0
        ))
        flash('Article added.', 'success')
        return redirect(url_for('admin_articles'))
    rows = query('SELECT * FROM articles ORDER BY id DESC')
    return render_template('admin/articles.html', articles=rows, editing=None)


@app.route('/admin/articles/<int:item_id>/edit', methods=['GET', 'POST'])
@login_required
def admin_article_edit(item_id):
    item = query('SELECT * FROM articles WHERE id=?', (item_id,), one=True)
    if not item:
        abort(404)
    if request.method == 'POST':
        title = request.form['title'].strip()
        image_url = save_upload(request.files.get('image_file')) or request.form.get('image_url', '').strip() or item['image_url']
        execute('''UPDATE articles SET title=?, slug=?, excerpt=?, body=?, image_url=?, published_at=?, is_published=? WHERE id=?''', (
            title, slugify(title), request.form['excerpt'].strip(), request.form['body'].strip(), image_url,
            request.form.get('published_at') or item['published_at'], 1 if request.form.get('is_published') else 0, item_id
        ))
        flash('Article updated.', 'success')
        return redirect(url_for('admin_articles'))
    rows = query('SELECT * FROM articles ORDER BY id DESC')
    return render_template('admin/articles.html', articles=rows, editing=item)


@app.route('/admin/articles/<int:item_id>/delete', methods=['POST'])
@login_required
def admin_article_delete(item_id):
    execute('DELETE FROM articles WHERE id=?', (item_id,))
    flash('Article deleted.', 'info')
    return redirect(url_for('admin_articles'))


@app.route('/admin/settings', methods=['GET', 'POST'])
@login_required
def admin_settings():
    if request.method == 'POST':
        for key in SEED_SETTINGS.keys():
            if key in request.form:
                execute('INSERT OR REPLACE INTO settings (key, value) VALUES (?, ?)', (key, request.form[key].strip()))
        flash('Settings saved.', 'success')
        return redirect(url_for('admin_settings'))
    rows = query('SELECT key, value FROM settings ORDER BY key')
    settings = {row['key']: row['value'] for row in rows}
    return render_template('admin/settings.html', settings=settings)


@app.errorhandler(404)
def not_found(error):
    return render_template('404.html'), 404


if __name__ == '__main__':
    app.run(debug=True)
