"""
Kria CV PDF iha servidor ho Microsoft Edge / Google Chrome (headless).
Edge iha ona iha Windows 10/11 hotu, entaun la presiza instala buat ida.

Rezultadu: PDF A4 loloos (testu bele kopia), ho kór background, la iha
header/footer (data, URL) no la presiza hili opsaun iha janela imprime.

Se browser la iha, `render_cv_pdf` fila None no view sei uza janela imprime.
"""
import logging
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from django.conf import settings
from django.template.loader import render_to_string

log = logging.getLogger(__name__)


def _candidates():
    env = os.environ.get('PDF_BROWSER') or getattr(settings, 'PDF_BROWSER', '')
    if env:
        yield env
    if sys.platform.startswith('win'):
        roots = [os.environ.get(k) for k in ('PROGRAMFILES(X86)', 'PROGRAMFILES', 'LOCALAPPDATA')]
        rels = [r'Microsoft\Edge\Application\msedge.exe', r'Google\Chrome\Application\chrome.exe',
                r'BraveSoftware\Brave-Browser\Application\brave.exe', r'Chromium\Application\chrome.exe']
        for root in filter(None, roots):
            for rel in rels:
                yield os.path.join(root, rel)
    elif sys.platform == 'darwin':
        yield '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome'
        yield '/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge'
        yield '/Applications/Chromium.app/Contents/MacOS/Chromium'
    for name in ('google-chrome', 'google-chrome-stable', 'chromium', 'chromium-browser', 'microsoft-edge', 'msedge'):
        found = shutil.which(name)
        if found:
            yield found


def find_browser():
    for path in _candidates():
        if path and os.path.isfile(path):
            return path
    return None


IMG_EXT = {'.jpg', '.jpeg', '.png', '.webp', '.gif'}
MAX_PX = 440   # foto iha CV ~32mm: 440px = ~340 dpi, sei kanek. Hamenus PDF husi MB 6 ba KB ~300


def _local_media(html, tmp):
    """
    /uploads/... -> file:///... (browser headless lee direta husi disku).
    Imajen boot hamenus uluk iha folder temporáriu atu PDF la todan.
    """
    import re
    from PIL import Image
    media_root = Path(settings.MEDIA_ROOT).resolve()
    prefix = settings.MEDIA_URL if settings.MEDIA_URL.startswith('/') else '/' + settings.MEDIA_URL
    cache = {}

    def repl(m):
        q, rel = m.group(1), m.group(2)
        if rel in cache:
            return q + cache[rel]
        src = (media_root / rel).resolve()
        uri = src.as_uri()
        if media_root in src.parents and src.suffix.lower() in IMG_EXT and src.is_file():
            try:
                with Image.open(src) as im:
                    if max(im.size) > MAX_PX:
                        im.thumbnail((MAX_PX, MAX_PX))
                        alpha = im.mode in ('RGBA', 'LA', 'P')
                        dst = Path(tmp) / f'img{len(cache)}.{"png" if alpha else "jpg"}'
                        if alpha:
                            im.save(dst, 'PNG', optimize=True)
                        else:
                            im.convert('RGB').save(dst, 'JPEG', quality=88, optimize=True)
                        uri = dst.as_uri()
            except Exception:
                pass
        cache[rel] = uri
        return q + uri

    return re.sub(r'(["\'(])' + re.escape(prefix) + r'([^"\')?#]+)', repl, html)


def render_cv_pdf(context, timeout=60):
    """Fila bytes PDF, ka None se la konsege."""
    browser = find_browser()
    if not browser:
        log.warning('CV PDF: Edge/Chrome la hetan. Define PDF_BROWSER iha .env.')
        return None
    html = render_to_string('public/cv.html', {**context, 'pdf_mode': True})
    with tempfile.TemporaryDirectory(prefix='cvpdf_') as tmp:
        html = _local_media(html, tmp)
        src = Path(tmp) / 'cv.html'
        out = Path(tmp) / 'cv.pdf'
        src.write_text(html, encoding='utf-8')
        cmd = [
            browser, '--headless=new', '--disable-gpu', '--no-first-run', '--no-default-browser-check',
            '--disable-extensions', '--disable-sync', '--mute-audio', '--hide-scrollbars', '--window-size=1280,1800',
            f'--user-data-dir={Path(tmp) / "profile"}',      # la kona Edge/Chrome ne'ebé loke hela
            '--allow-file-access-from-files',
            '--no-pdf-header-footer', '--print-to-pdf-no-header',
            '--run-all-compositor-stages-before-draw', '--virtual-time-budget=6000',
            f'--print-to-pdf={out}', src.resolve().as_uri(),
        ]
        if hasattr(os, 'geteuid') and os.geteuid() == 0:
            cmd.insert(1, '--no-sandbox')
        kwargs = {}
        if sys.platform.startswith('win'):
            kwargs['creationflags'] = getattr(subprocess, 'CREATE_NO_WINDOW', 0)
        try:
            subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=timeout, check=False, **kwargs)
        except (OSError, subprocess.TimeoutExpired) as exc:
            log.warning('CV PDF: browser falla (%s)', exc)
            return None
        if out.exists() and out.stat().st_size > 1000:
            return out.read_bytes()
    log.warning('CV PDF: browser la kria PDF.')
    return None
