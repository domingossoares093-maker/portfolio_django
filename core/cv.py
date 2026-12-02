"""Kompila dadus ba CV husi Perfil, Edukasaun, Experiénsia, Habilidade, Projetu, Lian, Sertifikadu, Referénsia."""
import re
from itertools import groupby

from django.utils import timezone

from .models import (Profile, Project, Skill, Education, Experience, Language, Certification,
                     Reference, CVSettings)

HEX_RE = re.compile(r'^#[0-9a-fA-F]{6}$')

# Layout baze ba kada template: sidebar | header | single
LAYOUTS = {
    'classic': 'sidebar', 'executive': 'sidebar', 'creative': 'sidebar',
    'modern': 'header', 'professional': 'header', 'timeline': 'header',
    'simple': 'single', 'elegant': 'single', 'minimal': 'single', 'compact': 'single',
}

# Paleta kór pronta (naran, prinsipál, aksentu, background, letra)
PALETTES = [
    ('Azúl Mean (default)', '#1a3a5c', '#c8a84b', '#ffffff', '#22303f'),
    ('Oseanu', '#0f4c75', '#3fc1c9', '#ffffff', '#1b262c'),
    ('Floresta', '#1e4d2b', '#8fbc5a', '#fbfdf8', '#1f2a1f'),
    ('Bordô', '#6d1a36', '#d4a373', '#fffaf6', '#2b1a1f'),
    ('Karvaun', '#2b2d42', '#ef233c', '#ffffff', '#2b2d42'),
    ('Roxu', '#4a2c6f', '#e0a96d', '#fdfbff', '#2a2135'),
    ('Teal', '#035e5f', '#f4a259', '#ffffff', '#1d2b2b'),
    ('Kafé', '#5c3d2e', '#c8a165', '#fbf6ef', '#3a2a22'),
    ('Papél Tuan', '#3d405b', '#e07a5f', '#f4f1de', '#2f3047'),
    ('Rosa', '#8e3b5a', '#f2a7bb', '#fff7f9', '#3b2430'),
    ('Kinzentu', '#374151', '#10b981', '#f9fafb', '#111827'),
    ('Kalan (dark)', '#0f172a', '#38bdf8', '#1e293b', '#e2e8f0'),
]


def valid_hex(value, default):
    return value if value and HEX_RE.match(value) else default


def _luminance(hex_color):
    h = hex_color.lstrip('#')
    def lin(c):
        c = int(h[c:c + 2], 16) / 255
        return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4
    return 0.2126 * lin(0) + 0.7152 * lin(2) + 0.0722 * lin(4)


def contrast(a, b):
    try:
        la, lb = sorted((_luminance(a), _luminance(b)), reverse=True)
        return (la + 0.05) / (lb + 0.05)
    except (ValueError, TypeError):
        return 21


def on_color(hex_color):
    """Kór letra ne'ebé hatudu klaru iha leten kór ida (mutin ka metan)."""
    return '#111827' if contrast(hex_color, '#111827') > contrast(hex_color, '#ffffff') else '#ffffff'


def apply_overrides(cfg, params):
    """Pré-vizualiza la ho rai (template / kór husi ?query)."""
    tpl = params.get('template')
    if tpl in dict(CVSettings.TEMPLATES):
        cfg.template = tpl
    for key, field in (('primary', 'primary_color'), ('accent', 'accent_color'),
                       ('bg', 'bg_color'), ('text', 'text_color')):
        val = params.get(key)
        if val:
            setattr(cfg, field, valid_hex(val, getattr(cfg, field)))
    fs = params.get('font_size')
    if fs:
        try:
            cfg.font_size = clamp_font(float(fs))
        except ValueError:
            pass
    if params.get('spacing') in dict(CVSettings.SPACING):
        cfg.spacing = params['spacing']
    if params.get('fit') in dict(CVSettings.FIT_MODES):
        cfg.fit_mode = params['fit']
    return cfg


def clamp_font(v):
    return round(min(max(v, CVSettings.FONT_MIN), CVSettings.FONT_MAX) * 4) / 4   # pasu 0.25pt


SPACING_FACTOR = {'compact': (0.65, 1.36), 'normal': (1.0, 1.5), 'relaxed': (1.3, 1.65)}   # (espasu, line-height)


def build_identity(cfg, profile):
    if not profile or not cfg.show_personal:
        return []
    labels = dict(Profile.IDENTITY_FIELDS)
    out = []
    for key in cfg.identity_keys:
        if key in labels:
            val = profile.identity_value(key)
            if val:
                out.append((labels[key].split(' (')[0], val))
    return out


def build_cv_context(cfg=None, public=False):
    cfg = cfg or CVSettings.get()
    profile = Profile.get()
    skills = list(Skill.objects.order_by('category', '-level'))
    d = CVSettings.DEFAULT_COLORS
    colors = {
        'primary': valid_hex(cfg.primary_color, d['primary_color']),
        'accent': valid_hex(cfg.accent_color, d['accent_color']),
        'bg': valid_hex(cfg.bg_color, d['bg_color']),
        'text': valid_hex(cfg.text_color, d['text_color']),
    }
    colors['on_primary'] = on_color(colors['primary'])
    # Títulu: uza kór prinsipál, maibé se la klaru iha background, uza aksentu / letra
    colors['heading'] = colors['primary']
    for cand in (colors['primary'], colors['accent'], colors['text']):
        if contrast(cand, colors['bg']) >= 3:
            colors['heading'] = cand
            break
    colors['on_accent'] = on_color(colors['accent'])
    colors['bg_dark'] = on_color(colors['bg']) == '#ffffff'
    sp, lh = SPACING_FACTOR.get(cfg.spacing, SPACING_FACTOR['normal'])
    typo = {  # string ho '.' (la depende ba lokalizasaun pt/tet ne'ebé uza ',')
        'scale': f"{clamp_font(cfg.font_size or CVSettings.FONT_DEFAULT) / 10.5:.4f}",
        'spacing': f"{sp:.3f}", 'line_height': f"{lh:.3f}",
        'fit_mode': cfg.fit_mode if cfg.fit_mode in dict(CVSettings.FIT_MODES) else 'auto',
        'font_size': clamp_font(cfg.font_size or CVSettings.FONT_DEFAULT),
    }
    return {
        'cfg': cfg,
        'typo': typo,
        'p': profile,
        'tpl': cfg.template if cfg.template in LAYOUTS else 'classic',
        'layout': LAYOUTS.get(cfg.template, 'sidebar'),
        'colors': colors,
        'summary': (cfg.summary or (profile.bio if profile else '')),
        'identity': build_identity(cfg, profile),
        'sign_date': cfg.signature_date or timezone.localdate(),
        'education': Education.objects.order_by('-start_year'),
        'experience': Experience.objects.order_by('-is_current', '-start_date'),
        'skills_by_category': [(c, list(i)) for c, i in groupby(skills, key=lambda s: s.category)],
        'projects': Project.objects.filter(show_in_cv=True).order_by('order', '-created_at')[:cfg.max_projects],
        'languages': Language.objects.all(),
        'certifications': Certification.objects.all(),
        'references': Reference.objects.all(),
        'public': public,
    }
