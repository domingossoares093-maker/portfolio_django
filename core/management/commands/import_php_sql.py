"""
Importa dadus husi export MySQL (versaun PHP) ba database Django.

Uza:
    python manage.py import_php_sql portfolio_export.sql
    python manage.py import_php_sql portfolio_export.sql --replace     (hamoos dadus atuál uluk)

Ficheiru foto / CV: kopia pasta `uploads/` husi projetu PHP ba pasta `uploads/` iha projetu Django
(naran no pasta hanesan: profile/, projects/, gallery/, family/, education/, cv/).
"""
import re
from datetime import datetime

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils import timezone

from core import models as m

INSERT_RE = re.compile(r"INSERT INTO `?(\w+)`?\s*\(([^)]*)\)\s*VALUES\s*(.+?);\s*$", re.S | re.M)


def split_values(values_sql):
    """Fahe '(...),(...)' ba lista tuple ho valór Python (string/None/int)."""
    rows, row, cur, i, in_str, depth = [], [], '', 0, False, 0
    s = values_sql.strip()
    while i < len(s):
        ch = s[i]
        if in_str:
            if ch == '\\' and i + 1 < len(s):
                nxt = s[i + 1]
                cur += {'n': '\n', 'r': '\r', 't': '\t', '0': '\0'}.get(nxt, nxt)
                i += 2
                continue
            if ch == "'":
                if i + 1 < len(s) and s[i + 1] == "'":
                    cur += "'"
                    i += 2
                    continue
                in_str = False
                row.append(cur)
                cur = None
            else:
                cur += ch
        else:
            if ch == "'":
                in_str, cur = True, ''
            elif ch == '(':
                depth += 1
                row, cur = [], ''
            elif ch == ',' and depth == 1:
                if cur is not None:
                    row.append(_lit(cur))
                cur = ''
            elif ch == ')' and depth == 1:
                depth -= 1
                if cur is not None:
                    row.append(_lit(cur))
                rows.append(row)
                row, cur = [], ''
            elif depth == 1 and cur is not None:
                cur += ch
        i += 1
    return rows


def _lit(tok):
    t = (tok or '').strip()
    if t == '' or t.upper() == 'NULL':
        return None
    return t


def _dt(v):
    if not v:
        return None
    for fmt in ('%Y-%m-%d %H:%M:%S', '%Y-%m-%d'):
        try:
            d = datetime.strptime(v, fmt)
            return timezone.make_aware(d) if fmt.endswith('%S') else d.date()
        except ValueError:
            continue
    return None


def _int(v, default=None):
    try:
        return int(v)
    except (TypeError, ValueError):
        return default


class Command(BaseCommand):
    help = "Importa dadus husi ficheiru export SQL (MySQL) husi versaun PHP portfolio."

    def add_arguments(self, parser):
        parser.add_argument('sql_file')
        parser.add_argument('--replace', action='store_true', help="Hamoos dadus atuál molok importa")

    def handle(self, sql_file, replace=False, **opts):
        try:
            sql = open(sql_file, encoding='utf-8', errors='replace').read()
        except OSError as e:
            raise CommandError(f"La konsege lee {sql_file}: {e}")

        tables = {}
        for mt in INSERT_RE.finditer(sql):
            table = mt.group(1)
            cols = [c.strip(' `') for c in mt.group(2).split(',')]
            for vals in split_values(mt.group(3)):
                tables.setdefault(table, []).append(dict(zip(cols, vals)))
        if not tables:
            raise CommandError("La hetan INSERT iha ficheiru ne'e.")

        with transaction.atomic():
            if replace:
                for model in (m.Profile, m.Project, m.Skill, m.Education, m.Experience,
                              m.FamilyMember, m.GalleryItem, m.ContactMessage):
                    model.objects.all().delete()
            counts = {}
            for r in tables.get('profile', []):
                p = m.Profile.objects.order_by('id').first() or m.Profile()
                p.name = r.get('name') or 'Portfolio'
                p.title = r.get('title') or ''
                p.bio = r.get('bio') or ''
                p.email = r.get('email') or ''
                p.phone = r.get('phone') or ''
                p.address = r.get('address') or ''
                p.linkedin = r.get('linkedin') or ''
                p.github = r.get('github') or ''
                if r.get('photo'):
                    p.photo.name = r['photo']
                if r.get('cv_file'):
                    p.cv_file.name = r['cv_file']
                p.save()
                counts['profile'] = counts.get('profile', 0) + 1
            for r in tables.get('projects', []):
                obj = m.Project(
                    title=r.get('title') or 'Projetu', description=r.get('description') or '',
                    technology=r.get('technology') or '', link=r.get('link') or '',
                    github_link=r.get('github_link') or '', status=r.get('status') or 'completed')
                if r.get('image'):
                    obj.image.name = r['image']
                obj.save()
                self._stamp(m.Project, obj.pk, r)
                counts['projects'] = counts.get('projects', 0) + 1
            for r in tables.get('skills', []):
                obj = m.Skill.objects.create(name=r.get('name') or '', category=r.get('category') or '',
                                             level=_int(r.get('level'), 50), icon=r.get('icon') or '')
                self._stamp(m.Skill, obj.pk, r)
                counts['skills'] = counts.get('skills', 0) + 1
            for r in tables.get('education', []):
                obj = m.Education(institution=r.get('institution') or '', degree=r.get('degree') or '',
                                  field=r.get('field') or '', start_year=_int(r.get('start_year')),
                                  end_year=_int(r.get('end_year')), description=r.get('description') or '')
                if r.get('image'):
                    obj.image.name = r['image']
                obj.save()
                self._stamp(m.Education, obj.pk, r)
                counts['education'] = counts.get('education', 0) + 1
            for r in tables.get('experience', []):
                obj = m.Experience.objects.create(
                    company=r.get('company') or '', position=r.get('position') or '',
                    start_date=_dt(r.get('start_date')), end_date=_dt(r.get('end_date')),
                    is_current=str(r.get('is_current')) == '1', description=r.get('description') or '')
                self._stamp(m.Experience, obj.pk, r)
                counts['experience'] = counts.get('experience', 0) + 1
            for r in tables.get('family', []):
                obj = m.FamilyMember(name=r.get('name') or '', relation=r.get('relation') or '',
                                     description=r.get('description') or '')
                if r.get('photo'):
                    obj.photo.name = r['photo']
                obj.save()
                self._stamp(m.FamilyMember, obj.pk, r)
                counts['family'] = counts.get('family', 0) + 1
            for r in tables.get('gallery', []):
                obj = m.GalleryItem(title=r.get('title') or '', category=r.get('category') or '',
                                    description=r.get('description') or '')
                obj.image.name = r.get('image') or ''
                obj.save()
                self._stamp(m.GalleryItem, obj.pk, r)
                counts['gallery'] = counts.get('gallery', 0) + 1
            for r in tables.get('contact_messages', []):
                obj = m.ContactMessage.objects.create(
                    sender_name=r.get('sender_name') or '', sender_email=r.get('sender_email') or '',
                    subject=r.get('subject') or '', message=r.get('message') or '',
                    is_read=str(r.get('is_read')) == '1')
                self._stamp(m.ContactMessage, obj.pk, r)
                counts['contact_messages'] = counts.get('contact_messages', 0) + 1
            # Admin: rai username, email no password hash PHP (bcrypt) — Django bele verifika ho pakote bcrypt
            User = get_user_model()
            for r in tables.get('admin_users', []):
                u, _ = User.objects.get_or_create(username=r.get('username') or 'admin')
                u.email = r.get('email') or ''
                u.is_staff = u.is_superuser = u.is_active = True
                h = r.get('password') or ''
                if h.startswith(('$2y$', '$2a$', '$2b$')):
                    u.password = 'bcrypt$' + '$2b$' + h[4:]
                u.save()
                counts['admin_users'] = counts.get('admin_users', 0) + 1

        for k, v in counts.items():
            self.stdout.write(self.style.SUCCESS(f"  {k}: {v}"))
        self.stdout.write(self.style.SUCCESS("Importa kompletu!"))

    @staticmethod
    def _stamp(model, pk, row):
        created = _dt(row.get('created_at'))
        if created and not isinstance(created, type(timezone.localdate())):
            model.objects.filter(pk=pk).update(created_at=created)
