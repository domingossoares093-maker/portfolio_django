"""
Painel admin portfolio (port husi admin/*.php).
Rota hotu presiza login (staff). Hapus/delete uza POST + CSRF (seguru liu GET iha PHP).
"""
import os
from datetime import datetime
from functools import wraps

from django.conf import settings
from django.contrib import messages
from django.contrib.auth import authenticate, login, logout, update_session_auth_hash
from django.http import Http404
from django.shortcuts import render, redirect, get_object_or_404
from django.utils import timezone
from django.views.decorators.http import require_POST

import base64
import binascii
import io

from django.core.files.base import ContentFile

from core.cv import build_cv_context, apply_overrides, valid_hex, PALETTES, clamp_font
from core.models import (Profile, Project, ProjectImage, ProjectFile, Skill, Education, Experience,
                         FamilyMember, GalleryItem, ContactMessage, Language, Certification, Reference,
                         CVSettings)

IMAGE_EXT = {'jpg', 'jpeg', 'png', 'gif', 'webp'}
DOC_EXT = {'pdf', 'doc', 'docx'}
PROJECT_FILE_EXT = {'zip', 'rar', '7z', 'tar', 'gz', 'pdf', 'doc', 'docx', 'ppt', 'pptx', 'xls', 'xlsx', 'csv',
                    'txt', 'md', 'sql', 'json', 'py', 'php', 'js', 'html', 'css', 'png', 'jpg', 'jpeg', 'webp',
                    'mp4', 'apk'}


# ------------------------------------------------------------------
# Ajuda
# ------------------------------------------------------------------
def staff_required(view):
    @wraps(view)
    def wrapper(request, *args, **kwargs):
        if not (request.user.is_authenticated and request.user.is_staff):
            from django.urls import reverse
            return redirect(f"{reverse('dashboard:login')}?next={request.path}")
        return view(request, *args, **kwargs)
    return wrapper


def s(request, key, default=''):
    """Hanesan sanitize() iha PHP: strip + hasai tag HTML."""
    from django.utils.html import strip_tags
    return strip_tags(request.POST.get(key, default) or '').strip()


def to_int(v, default=None):
    try:
        return int(str(v).strip())
    except (TypeError, ValueError):
        return default


def to_date(v):
    try:
        return datetime.strptime(str(v).strip(), '%Y-%m-%d').date() if v else None
    except ValueError:
        return None


def valid_upload(request, f, allowed, max_mb=None, label='Ficheiru'):
    """Verifika extensaun no tamañu. Fila True/False no hatama mensajen erru."""
    if not f:
        return False
    ext = os.path.splitext(f.name)[1].lower().lstrip('.')
    if ext not in allowed:
        messages.error(request, f"{label}: formatu .{ext or '?'} la permite. Uza: {', '.join(sorted(allowed))}.")
        return False
    limit = (max_mb or settings.MAX_UPLOAD_MB) * 1024 * 1024
    if f.size > limit:
        messages.error(request, f"{label} boot liu ({f.size // (1024 * 1024)} MB). Máximu {max_mb or settings.MAX_UPLOAD_MB} MB.")
        return False
    return True


def delete_file(fieldfile):
    try:
        if fieldfile and fieldfile.name and os.path.exists(fieldfile.path):
            os.remove(fieldfile.path)
    except Exception:
        pass


# ------------------------------------------------------------------
# LOGIN / LOGOUT
# ------------------------------------------------------------------
def login_view(request):
    if request.user.is_authenticated and request.user.is_staff:
        return redirect('dashboard:home')
    error = ''
    if request.method == 'POST':
        username = request.POST.get('username', '').strip()
        password = request.POST.get('password', '')
        user = authenticate(request, username=username, password=password)
        if user and user.is_staff:
            login(request, user)
            nxt = request.GET.get('next', '')
            return redirect(nxt if nxt.startswith('/admin/') else 'dashboard:home')
        error = 'Username ka password sala. Tenta fali.'
    return render(request, 'dashboard/login.html', {'error': error})


def logout_view(request):
    logout(request)
    return redirect('dashboard:login')


# ------------------------------------------------------------------
# DASHBOARD
# ------------------------------------------------------------------
@staff_required
def home(request):
    return render(request, 'dashboard/home.html', {
        'page_title': 'Dashboard', 'page_icon': 'grid',
        'total_projects': Project.objects.count(),
        'total_skills': Skill.objects.count(),
        'total_messages': ContactMessage.objects.count(),
        'unread_messages': ContactMessage.objects.filter(is_read=False).count(),
        'total_gallery': GalleryItem.objects.count(),
        'total_family': FamilyMember.objects.count(),
        'total_files': ProjectFile.objects.count(),
        'recent_messages': ContactMessage.objects.order_by('-created_at')[:5],
    })


# ------------------------------------------------------------------
# PERFIL
# ------------------------------------------------------------------
@staff_required
def profile_view(request):
    profile = Profile.get() or Profile(name='Domingos Madeira Soares')
    if request.method == 'POST':
        name = s(request, 'name')
        if not name:
            messages.error(request, 'Naran kompletu obrigatóriu.')
            return redirect('dashboard:profile')
        profile.name = name
        for f in ('title', 'bio', 'email', 'phone', 'address', 'linkedin', 'github', 'birth_place',
                  'nationality', 'gender', 'marital_status', 'website'):
            setattr(profile, f, s(request, f))
        profile.birth_date = to_date(request.POST.get('birth_date'))
        photo = request.FILES.get('photo')
        if photo and valid_upload(request, photo, IMAGE_EXT, 10, 'Foto'):
            profile.photo = photo
        cv = request.FILES.get('cv_file')
        if cv and valid_upload(request, cv, DOC_EXT, 20, 'CV'):
            profile.cv_file = cv
        if request.POST.get('remove_cv') == '1':
            delete_file(profile.cv_file)
            profile.cv_file = None
        profile.save()
        messages.success(request, 'Profil atualiza ho susesu!')
        return redirect('dashboard:profile')
    return render(request, 'dashboard/profile.html', {'page_title': 'Edita Profil', 'page_icon': 'person-fill',
                                                      'p': profile})


@staff_required
def password_view(request):
    if request.method == 'POST':
        cur = request.POST.get('current_password', '')
        new = request.POST.get('new_password', '')
        conf = request.POST.get('confirm_password', '')
        if not request.user.check_password(cur):
            messages.error(request, 'Password tuan la loos!')
        elif new != conf:
            messages.error(request, 'Password foun la hanesan ho konfirmasaun!')
        elif len(new) < 6:
            messages.error(request, 'Password foun tenke iha karakter 6 ka liu.')
        else:
            request.user.set_password(new)
            request.user.save()
            update_session_auth_hash(request, request.user)
            messages.success(request, 'Password troka ho susesu!')
        return redirect('dashboard:password')
    return render(request, 'dashboard/password.html', {'page_title': 'Troka Password', 'page_icon': 'key-fill'})


# ------------------------------------------------------------------
# PROJETU (+ rai screenshot no ficheiru)
# ------------------------------------------------------------------
@staff_required
def projects(request):
    q = request.GET.get('q', '').strip()
    qs = Project.objects.all().prefetch_related('files', 'images')
    if q:
        qs = qs.filter(title__icontains=q) | qs.filter(technology__icontains=q)
    return render(request, 'dashboard/projects.html', {
        'page_title': 'Jestão Projetu', 'page_icon': 'folder-fill', 'action': 'list',
        'projects': qs, 'q': q,
    })


@staff_required
def project_form(request, pk=None):
    project = get_object_or_404(Project, pk=pk) if pk else None
    if request.method == 'POST':
        title = s(request, 'title')
        if not title:
            messages.error(request, 'Títulu projetu obrigatóriu.')
            return redirect(request.path)
        p = project or Project()
        p.title = title
        for f in ('description', 'content', 'technology', 'link', 'github_link', 'video_link', 'role', 'client'):
            setattr(p, f, s(request, f))
        p.status = request.POST.get('status') if request.POST.get('status') in dict(Project.STATUS_CHOICES) else 'completed'
        p.category = request.POST.get('category') if request.POST.get('category') in dict(Project.CATEGORY_CHOICES) else 'Seluk'
        p.start_date = to_date(request.POST.get('start_date'))
        p.end_date = to_date(request.POST.get('end_date'))
        p.is_featured = request.POST.get('is_featured') == 'on'
        p.is_public = request.POST.get('is_public') == 'on'
        p.show_in_cv = request.POST.get('show_in_cv') == 'on'
        p.order = to_int(request.POST.get('order'), 0) or 0
        img = request.FILES.get('image')
        if img and valid_upload(request, img, IMAGE_EXT, 10, 'Foto'):
            p.image = img
        p.save()
        # Screenshot barak + ficheiru barak iha formuláriu
        added_img = added_file = 0
        for im in request.FILES.getlist('screens'):
            if valid_upload(request, im, IMAGE_EXT, 10, 'Screenshot'):
                ProjectImage.objects.create(project=p, image=im, order=p.images.count())
                added_img += 1
        for fl in request.FILES.getlist('files'):
            if valid_upload(request, fl, PROJECT_FILE_EXT, None, 'Ficheiru'):
                ProjectFile.objects.create(project=p, file=fl, title=os.path.splitext(fl.name)[0][:200],
                                           size=fl.size, is_public=request.POST.get('files_public') == 'on')
                added_file += 1
        extra = f" (+{added_img} screenshot, +{added_file} ficheiru)" if (added_img or added_file) else ''
        messages.success(request, ('Projetu atualiza ho susesu!' if project else 'Projetu hatama ho susesu!') + extra)
        if request.POST.get('stay') == '1':
            return redirect('dashboard:project_edit', pk=p.pk)
        return redirect('dashboard:projects')
    return render(request, 'dashboard/project_form.html', {
        'page_title': 'Jestão Projetu', 'page_icon': 'folder-fill', 'action': 'edit' if project else 'add',
        'project': project, 'status_choices': Project.STATUS_CHOICES, 'category_choices': Project.CATEGORY_CHOICES,
        'allowed_files': ', '.join(sorted(PROJECT_FILE_EXT)), 'max_mb': settings.MAX_UPLOAD_MB,
    })


@staff_required
@require_POST
def project_delete(request, pk):
    p = get_object_or_404(Project, pk=pk)
    for im in p.images.all():
        delete_file(im.image)
    for fl in p.files.all():
        delete_file(fl.file)
    p.delete()
    messages.success(request, 'Projetu hapus ona!')
    return redirect('dashboard:projects')


@staff_required
@require_POST
def project_image_delete(request, pk):
    im = get_object_or_404(ProjectImage, pk=pk)
    pid = im.project_id
    delete_file(im.image)
    im.delete()
    messages.success(request, 'Screenshot hapus ona!')
    return redirect('dashboard:project_edit', pk=pid)


@staff_required
@require_POST
def project_file_delete(request, pk):
    fl = get_object_or_404(ProjectFile, pk=pk)
    pid = fl.project_id
    delete_file(fl.file)
    fl.delete()
    messages.success(request, 'Ficheiru hapus ona!')
    return redirect('dashboard:project_edit', pk=pid)


@staff_required
@require_POST
def project_file_toggle(request, pk):
    fl = get_object_or_404(ProjectFile, pk=pk)
    fl.is_public = not fl.is_public
    fl.save(update_fields=['is_public'])
    messages.success(request, f"Ficheiru agora {'públiku' if fl.is_public else 'privadu'}.")
    return redirect('dashboard:project_edit', pk=fl.project_id)


# ------------------------------------------------------------------
# HABILIDADE
# ------------------------------------------------------------------
@staff_required
def skills(request, pk=None, action='list'):
    item = get_object_or_404(Skill, pk=pk) if pk else None
    if request.method == 'POST':
        name = s(request, 'name')
        if not name:
            messages.error(request, 'Naran habilidade obrigatóriu.')
            return redirect(request.path)
        obj = item or Skill()
        obj.name = name
        obj.category = s(request, 'category') or 'Outros'
        obj.level = min(max(to_int(request.POST.get('level'), 50), 1), 100)
        obj.save()
        messages.success(request, 'Habilidade atualiza ho susesu!' if item else 'Habilidade hatama ho susesu!')
        return redirect('dashboard:skills')
    return render(request, 'dashboard/skills.html', {
        'page_title': 'Jestão Habilidade', 'page_icon': 'star-fill',
        'action': action, 'skill': item, 'skills': Skill.objects.order_by('category', '-level'),
        'categories': [c for c, _ in Skill.CATEGORY_CHOICES],
    })


# ------------------------------------------------------------------
# EDUKASAUN
# ------------------------------------------------------------------
@staff_required
def education(request, pk=None, action='list'):
    item = get_object_or_404(Education, pk=pk) if pk else None
    if request.method == 'POST':
        inst = s(request, 'institution')
        if not inst:
            messages.error(request, 'Institusaun obrigatóriu.')
            return redirect(request.path)
        obj = item or Education()
        obj.institution = inst
        obj.degree = s(request, 'degree')
        obj.field = s(request, 'field')
        obj.start_year = to_int(request.POST.get('start_year'))
        obj.end_year = to_int(request.POST.get('end_year'))
        obj.description = s(request, 'description')
        img = request.FILES.get('image')
        if img and valid_upload(request, img, IMAGE_EXT, 10, 'Imajen'):
            obj.image = img
        obj.save()
        messages.success(request, 'Edukasaun atualiza!' if item else 'Edukasaun hatama!')
        return redirect('dashboard:education')
    return render(request, 'dashboard/education.html', {
        'page_title': 'Edukasaun', 'page_icon': 'mortarboard-fill', 'action': action, 'item': item,
        'records': Education.objects.order_by('-start_year'), 'this_year': timezone.localdate().year,
    })


# ------------------------------------------------------------------
# EXPERIÉNSIA
# ------------------------------------------------------------------
@staff_required
def experience(request, pk=None, action='list'):
    item = get_object_or_404(Experience, pk=pk) if pk else None
    if request.method == 'POST':
        company, pos = s(request, 'company'), s(request, 'position')
        if not company or not pos:
            messages.error(request, 'Kompañia no pozisaun obrigatóriu.')
            return redirect(request.path)
        obj = item or Experience()
        obj.company, obj.position = company, pos
        obj.start_date = to_date(request.POST.get('start_date'))
        obj.end_date = to_date(request.POST.get('end_date'))
        obj.is_current = 'is_current' in request.POST
        obj.description = s(request, 'description')
        obj.save()
        messages.success(request, 'Experiénsia atualiza!' if item else 'Experiénsia hatama!')
        return redirect('dashboard:experience')
    return render(request, 'dashboard/experience.html', {
        'page_title': 'Experiénsia', 'page_icon': 'briefcase-fill', 'action': action, 'item': item,
        'records': Experience.objects.order_by('-start_date'),
    })


# ------------------------------------------------------------------
# FAMILIA
# ------------------------------------------------------------------
@staff_required
def family(request, pk=None, action='list'):
    member = get_object_or_404(FamilyMember, pk=pk) if pk else None
    if request.method == 'POST':
        name = s(request, 'name')
        if not name:
            messages.error(request, 'Naran obrigatóriu.')
            return redirect(request.path)
        obj = member or FamilyMember()
        obj.name = name
        obj.relation = s(request, 'relation')
        obj.description = s(request, 'description')
        photo = request.FILES.get('photo')
        if photo and valid_upload(request, photo, IMAGE_EXT, 10, 'Foto'):
            obj.photo = photo
        obj.save()
        messages.success(request, 'Familia atualiza ho susesu!' if member else 'Familia hatama ho susesu!')
        return redirect('dashboard:family')
    return render(request, 'dashboard/family.html', {
        'page_title': 'Jestão Familia', 'page_icon': 'people-fill', 'action': action, 'member': member,
        'members': FamilyMember.objects.order_by('id'), 'relations': FamilyMember.RELATIONS,
    })


# ------------------------------------------------------------------
# GALERIA
# ------------------------------------------------------------------
@staff_required
def gallery(request, pk=None, action='list'):
    item = get_object_or_404(GalleryItem, pk=pk) if pk else None
    if request.method == 'POST':
        img = request.FILES.get('image')
        if not item and not img:
            messages.error(request, 'Hili foto ida.')
            return redirect(request.path)
        if img and not valid_upload(request, img, IMAGE_EXT, 15, 'Foto'):
            return redirect(request.path)
        obj = item or GalleryItem()
        obj.title = s(request, 'title')
        obj.category = s(request, 'category')
        obj.description = s(request, 'description')
        if img:
            obj.image = img
        obj.save()
        messages.success(request, 'Foto atualiza ho susesu!' if item else 'Foto hatama ho susesu!')
        return redirect('dashboard:gallery')
    return render(request, 'dashboard/gallery.html', {
        'page_title': 'Jestão Galeria', 'page_icon': 'images', 'action': action, 'item': item,
        'items': GalleryItem.objects.order_by('-created_at'), 'categories': GalleryItem.CATEGORIES,
    })


# ------------------------------------------------------------------
# HAPUS JENÉRIKU (skill / edukasaun / experiénsia / familia / galeria / mensajen)
# ------------------------------------------------------------------
DELETABLE = {
    'skill': (Skill, 'dashboard:skills', 'Habilidade hapus ona!', None),
    'education': (Education, 'dashboard:education', 'Hapus ona!', 'image'),
    'experience': (Experience, 'dashboard:experience', 'Hapus ona!', None),
    'family': (FamilyMember, 'dashboard:family', 'Familia hapus ona!', 'photo'),
    'gallery': (GalleryItem, 'dashboard:gallery', 'Foto hapus ona!', 'image'),
    'message': (ContactMessage, 'dashboard:messages', 'Mensajen hapus ona!', None),
    'language': (Language, 'dashboard:cv', 'Lian hapus ona!', None),
    'certification': (Certification, 'dashboard:cv', 'Sertifikadu hapus ona!', 'file'),
    'reference': (Reference, 'dashboard:cv', 'Referénsia hapus ona!', None),
}


@staff_required
@require_POST
def delete_item(request, kind, pk):
    if kind not in DELETABLE:
        raise Http404
    model, back, msg, file_field = DELETABLE[kind]
    obj = get_object_or_404(model, pk=pk)
    if file_field:
        delete_file(getattr(obj, file_field))
    obj.delete()
    messages.success(request, msg)
    return redirect(back)


# ------------------------------------------------------------------
# MENSAJEN
# ------------------------------------------------------------------
@staff_required
def messages_view(request, pk=None):
    message = None
    if pk:
        message = get_object_or_404(ContactMessage, pk=pk)
        if not message.is_read:
            message.is_read = True
            message.save(update_fields=['is_read'])
    return render(request, 'dashboard/messages.html', {
        'page_title': 'Mensajen', 'page_icon': 'envelope-fill', 'message': message,
        'msgs': ContactMessage.objects.order_by('-created_at'),
    })


# ------------------------------------------------------------------
# KRIA CV
# ------------------------------------------------------------------
@staff_required
def cv_builder(request):
    cfg = CVSettings.get()
    if request.method == 'POST':
        action = request.POST.get('action')
        if action == 'settings':
            cfg.summary = s(request, 'summary')
            for f in ('show_photo', 'show_projects', 'show_skills', 'show_languages',
                      'show_certifications', 'show_references', 'public_cv', 'use_generated_cv'):
                setattr(cfg, f, request.POST.get(f) == 'on')
            cfg.max_projects = min(max(to_int(request.POST.get('max_projects'), 4), 0), 20)
            cfg.save()
            messages.success(request, 'Konfigurasaun CV rai ona!')
        elif action == 'add_language':
            name = s(request, 'name')
            if name:
                level = request.POST.get('level') if request.POST.get('level') in dict(Language.LEVELS) else 'Fluente'
                Language.objects.create(name=name, level=level, order=Language.objects.count())
                messages.success(request, f'Lian "{name}" hatama!')
        elif action == 'add_certification':
            name = s(request, 'name')
            if name:
                c = Certification(name=name, issuer=s(request, 'issuer'), year=to_int(request.POST.get('year')))
                f = request.FILES.get('file')
                if f and valid_upload(request, f, DOC_EXT | IMAGE_EXT, 15, 'Sertifikadu'):
                    c.file = f
                c.save()
                messages.success(request, f'Sertifikadu "{name}" hatama!')
        elif action == 'add_reference':
            name = s(request, 'name')
            if name:
                Reference.objects.create(name=name, position=s(request, 'position'),
                                         organization=s(request, 'organization'),
                                         phone=s(request, 'phone'), email=s(request, 'email'))
                messages.success(request, f'Referénsia "{name}" hatama!')
        return redirect(f"{request.path}#{request.POST.get('anchor', '')}")

    profile = Profile.get()
    checks = [
        ('Naran no títulu', bool(profile and profile.name and profile.title), 'dashboard:profile'),
        ('Foto perfil', bool(profile and profile.photo), 'dashboard:profile'),
        ('Kontaktu (email / telefone)', bool(profile and (profile.email or profile.phone)), 'dashboard:profile'),
        ('Rezumu profisionál', bool(cfg.summary or (profile and profile.bio)), None),
        ('Experiénsia servisu', Experience.objects.exists(), 'dashboard:experience'),
        ('Edukasaun', Education.objects.exists(), 'dashboard:education'),
        ('Habilidade', Skill.objects.exists(), 'dashboard:skills'),
        ('Projetu (marka "Hatama iha CV")', Project.objects.filter(show_in_cv=True).exists(), 'dashboard:projects'),
        ('Lian', Language.objects.exists(), None),
        ('Identidade pesoál', bool(profile and (profile.birth_date or profile.father_name or profile.religion)), 'dashboard:cv_identity'),
        ('Asinatura', bool(cfg.signature), 'dashboard:cv_signature'),
    ]
    done = sum(1 for c in checks if c[1])
    return render(request, 'dashboard/cv_builder.html', {
        'page_title': 'Kria CV', 'page_icon': 'file-earmark-person-fill', 'cfg': cfg,
        'templates': CVSettings.TEMPLATES, 'languages': Language.objects.all(), 'level_choices': Language.LEVELS,
        'certifications': Certification.objects.all(), 'references': Reference.objects.all(),
        'checks': checks, 'progress': round(done / len(checks) * 100),
        'template_label': dict(CVSettings.TEMPLATES).get(cfg.template, cfg.template),
    })


@staff_required
def cv_preview(request):
    # Pré-vizualiza template / kór seluk la ho rai (ex: ?template=modern&bg=%23fff)
    cfg = apply_overrides(CVSettings.get(), request.GET)
    ctx = build_cv_context(cfg, public=False)
    return render(request, 'public/cv.html', ctx)


@staff_required
def cv_pdf(request):
    from core.views import cv_pdf_response
    from django.urls import reverse
    cfg = apply_overrides(CVSettings.get(), request.GET)
    return cv_pdf_response(request, cfg, False, reverse('dashboard:cv_preview'))


# ------------------------------------------------------------------
# MATADALAN (guia)
# ------------------------------------------------------------------
@staff_required
def guide(request):
    return render(request, 'dashboard/guide.html', {'page_title': 'Matadalan', 'page_icon': 'book-half',
                                                    'max_mb': settings.MAX_UPLOAD_MB})


# ------------------------------------------------------------------
# CV: IDENTIDADE PESOÁL
# ------------------------------------------------------------------
IDENTITY_TEXT_FIELDS = ('birth_place', 'nationality', 'gender', 'marital_status', 'religion', 'father_name',
                        'mother_name', 'id_number', 'electoral_number', 'passport_number', 'driving_license',
                        'blood_type', 'height', 'weight', 'municipality', 'admin_post', 'suco', 'aldeia', 'hobbies')


@staff_required
def cv_identity(request):
    profile = Profile.get()
    if not profile:
        messages.error(request, 'Prienche uluk Perfil (naran) molok hatama identidade.')
        return redirect('dashboard:profile')
    cfg = CVSettings.get()
    if request.method == 'POST':
        for f in IDENTITY_TEXT_FIELDS:
            setattr(profile, f, s(request, f)[:Profile._meta.get_field(f).max_length])
        profile.birth_date = to_date(request.POST.get('birth_date'))
        profile.save()
        valid = dict(Profile.IDENTITY_FIELDS)
        cfg.identity_fields = ','.join(k for k in request.POST.getlist('show') if k in valid)
        cfg.show_personal = request.POST.get('show_personal') == 'on'
        cfg.save()
        messages.success(request, 'Identidade pesoál rai ona!')
        return redirect('dashboard:cv_identity')
    return render(request, 'dashboard/cv_identity.html', {
        'page_title': 'Identidade Pesoál', 'page_icon': 'person-vcard-fill', 'p': profile, 'cfg': cfg,
        'fields': Profile.IDENTITY_FIELDS, 'shown': cfg.identity_keys, 'sensitive': Profile.SENSITIVE_FIELDS,
        'genders': ['Mane', 'Feto'], 'marital': ['Klosan', 'Kaben ona', 'Divorsiadu/a', 'Faluk'],
        'religions': ['Katóliku', 'Protestante', 'Islam', 'Hindu', 'Budista', 'Seluk'],
        'blood_types': ['A+', 'A-', 'B+', 'B-', 'AB+', 'AB-', 'O+', 'O-'],
        'municipalities': ['Aileu', 'Ainaro', 'Atauro', 'Baucau', 'Bobonaro', 'Covalima', 'Díli', 'Ermera', 'Lautém',
                           'Liquiçá', 'Manatuto', 'Manufahi', 'Oé-Cusse Ambeno', 'Viqueque'],
    })


# ------------------------------------------------------------------
# CV: TEMPLATE (10)
# ------------------------------------------------------------------
@staff_required
def cv_templates(request):
    cfg = CVSettings.get()
    if request.method == 'POST':
        tpl = request.POST.get('template')
        if tpl in dict(CVSettings.TEMPLATES):
            cfg.template = tpl
            cfg.save()
            messages.success(request, f'Template "{dict(CVSettings.TEMPLATES)[tpl]}" hili ona!')
        return redirect('dashboard:cv_templates')
    items = [(k, label, CVSettings.TEMPLATE_INFO.get(k, '')) for k, label in CVSettings.TEMPLATES]
    return render(request, 'dashboard/cv_templates.html', {
        'page_title': 'Template CV', 'page_icon': 'grid-3x3-gap-fill', 'cfg': cfg, 'items': items})


# ------------------------------------------------------------------
# CV: KÓR
# ------------------------------------------------------------------
@staff_required
def cv_colors(request):
    cfg = CVSettings.get()
    d = CVSettings.DEFAULT_COLORS
    if request.method == 'POST':
        if request.POST.get('reset') == '1':
            for f, v in d.items():
                setattr(cfg, f, v)
            messages.success(request, 'Kór fila ba default.')
        else:
            for f in d:
                setattr(cfg, f, valid_hex(request.POST.get(f, ''), getattr(cfg, f)))
            messages.success(request, 'Kór CV rai ona!')
        cfg.save()
        return redirect('dashboard:cv_colors')
    return render(request, 'dashboard/cv_colors.html', {
        'page_title': 'Kór CV', 'page_icon': 'palette-fill', 'cfg': cfg, 'palettes': PALETTES,
        'templates': CVSettings.TEMPLATES})


# ------------------------------------------------------------------
# CV: ASINATURA
# ------------------------------------------------------------------
MAX_SIGNATURE_BYTES = 2 * 1024 * 1024


def _decode_signature(data_url):
    """Simu 'data:image/png;base64,...' husi canvas -> ContentFile PNG (valida ho Pillow)."""
    from PIL import Image
    if not data_url or not data_url.startswith('data:image/png;base64,'):
        return None
    try:
        raw = base64.b64decode(data_url.split(',', 1)[1], validate=True)
    except (binascii.Error, ValueError):
        return None
    if len(raw) > MAX_SIGNATURE_BYTES:
        return None
    try:
        img = Image.open(io.BytesIO(raw))
        img.verify()
        img = Image.open(io.BytesIO(raw)).convert('RGBA')
    except Exception:
        return None
    if img.width > 1600 or img.height > 800:
        img.thumbnail((1600, 800))
    out = io.BytesIO()
    img.save(out, 'PNG', optimize=True)
    return ContentFile(out.getvalue(), name='signature.png')


@staff_required
def cv_signature(request):
    cfg = CVSettings.get()
    if request.method == 'POST':
        action = request.POST.get('action')
        if action == 'save_signature':
            f = _decode_signature(request.POST.get('signature_data', ''))
            if f is None:
                messages.error(request, 'Asinatura la válidu. Hakerek / hili asinatura uluk.')
            else:
                delete_file(cfg.signature)
                cfg.signature.save('signature.png', f, save=False)
                cfg.show_signature = True
                cfg.save()
                messages.success(request, 'Asinatura rai ona!')
        elif action == 'delete_signature':
            delete_file(cfg.signature)
            cfg.signature = None
            cfg.save()
            messages.success(request, 'Asinatura hamoos ona.')
        elif action == 'settings':
            cfg.show_signature = request.POST.get('show_signature') == 'on'
            cfg.show_declaration = request.POST.get('show_declaration') == 'on'
            cfg.signature_place = s(request, 'signature_place')[:80]
            cfg.signature_date = to_date(request.POST.get('signature_date'))
            cfg.declaration = s(request, 'declaration')
            cfg.save()
            messages.success(request, 'Konfigurasaun asinatura rai ona!')
        return redirect('dashboard:cv_signature')
    return render(request, 'dashboard/cv_signature.html', {
        'page_title': 'Asinatura', 'page_icon': 'pen-fill', 'cfg': cfg, 'profile': Profile.get(),
        'default_declaration': CVSettings.DEFAULT_DECLARATION})


# ------------------------------------------------------------------
# CV: LETRA & PÁJINA
# ------------------------------------------------------------------
@staff_required
def cv_typography(request):
    cfg = CVSettings.get()
    if request.method == 'POST':
        if request.POST.get('reset') == '1':
            cfg.font_size, cfg.spacing, cfg.fit_mode = CVSettings.FONT_DEFAULT, 'normal', 'auto'
            messages.success(request, 'Letra no pájina fila ba default.')
        else:
            try:
                cfg.font_size = clamp_font(float(request.POST.get('font_size', cfg.font_size)))
            except (TypeError, ValueError):
                pass
            if request.POST.get('spacing') in dict(CVSettings.SPACING):
                cfg.spacing = request.POST['spacing']
            if request.POST.get('fit_mode') in dict(CVSettings.FIT_MODES):
                cfg.fit_mode = request.POST['fit_mode']
            messages.success(request, 'Medida letra no pájina rai ona!')
        cfg.save()
        return redirect('dashboard:cv_typography')
    return render(request, 'dashboard/cv_typography.html', {
        'page_title': 'Letra & Pájina', 'page_icon': 'fonts', 'cfg': cfg,
        'font_size': clamp_font(cfg.font_size), 'templates': CVSettings.TEMPLATES,
        'spacings': CVSettings.SPACING,
        'fit_modes': [(k, *label.split(' — ', 1)) for k, label in CVSettings.FIT_MODES],
        'fmin': CVSettings.FONT_MIN, 'fmax': CVSettings.FONT_MAX,
    })
