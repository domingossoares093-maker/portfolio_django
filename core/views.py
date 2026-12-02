"""Pájina públiku portfolio (hanesan index.php) + detallu projetu + CV públiku."""
from itertools import groupby

from django.contrib import messages
from django.http import Http404
from django.shortcuts import render, redirect, get_object_or_404
from django.urls import reverse

from .models import (Profile, Project, Skill, Education, Experience, FamilyMember, GalleryItem,
                     ContactMessage, CVSettings)
from .cv import build_cv_context, apply_overrides
from .pdf import render_cv_pdf
from django.http import HttpResponse
from django.utils.text import slugify


def index(request):
    if request.method == 'POST' and 'send_message' in request.POST:
        name = request.POST.get('name', '').strip()[:100]
        email = request.POST.get('email', '').strip()[:100]
        subject = request.POST.get('subject', '').strip()[:200]
        message = request.POST.get('message', '').strip()
        # Anti-spam (kampu subar)
        if request.POST.get('website'):
            return redirect(reverse('core:index') + '#contact')
        if name and email and '@' in email and message:
            ContactMessage.objects.create(sender_name=name, sender_email=email, subject=subject, message=message)
            return redirect(reverse('core:index') + '?sent=1#contact')
        return redirect(reverse('core:index') + '?sent=0#contact')

    skills = list(Skill.objects.order_by('category', '-level'))
    skills_by_category = [(cat, list(items)) for cat, items in groupby(skills, key=lambda s: s.category)]
    projects = Project.objects.filter(is_public=True, is_featured=True).order_by('order', '-created_at')[:6]
    return render(request, 'public/index.html', {
        'projects': projects,
        'projects_total': Project.objects.filter(is_public=True).count(),
        'skills_by_category': skills_by_category,
        'education': Education.objects.order_by('-start_year'),
        'experience': Experience.objects.order_by('-start_date'),
        'family': FamilyMember.objects.order_by('id'),
        'gallery': GalleryItem.objects.order_by('-created_at')[:12],
        'sent': request.GET.get('sent'),
    })


def project_list(request):
    cat = request.GET.get('category', '')
    projects = Project.objects.filter(is_public=True)
    if cat:
        projects = projects.filter(category=cat)
    used = Project.objects.filter(is_public=True).values_list('category', flat=True).distinct()
    cats = [(k, v) for k, v in Project.CATEGORY_CHOICES if k in set(used)]
    return render(request, 'public/projects.html', {'projects': projects, 'categories': cats, 'sel_cat': cat})


def project_detail(request, slug):
    project = get_object_or_404(Project, slug=slug)
    if not project.is_public and not request.user.is_staff:
        raise Http404
    others = Project.objects.filter(is_public=True).exclude(pk=project.pk)[:3]
    files = project.files.all() if request.user.is_staff else project.files.filter(is_public=True)
    return render(request, 'public/project_detail.html', {
        'project': project, 'others': others, 'files': files, 'images': project.images.all(),
    })


def cv_public(request):
    cfg = CVSettings.get()
    if not cfg.public_cv and not request.user.is_staff:
        raise Http404
    return render(request, 'public/cv.html', build_cv_context(cfg, public=True))


def cv_pdf_response(request, cfg, public, fallback_url):
    """Haruka PDF (download). Se Edge/Chrome la iha, loke janela imprime nu'udar alternativa."""
    ctx = build_cv_context(cfg, public=public)
    pdf = render_cv_pdf(ctx)
    if pdf is None:
        return redirect(f"{fallback_url}?print=1")
    name = slugify(ctx['p'].name if ctx['p'] else 'portfolio') or 'portfolio'
    resp = HttpResponse(pdf, content_type='application/pdf')
    disp = 'inline' if request.GET.get('view') == '1' else 'attachment'
    resp['Content-Disposition'] = f'{disp}; filename="CV_{name}.pdf"'
    return resp


def cv_public_pdf(request):
    cfg = CVSettings.get()
    if not cfg.public_cv and not request.user.is_staff:
        raise Http404
    return cv_pdf_response(request, cfg, True, reverse('core:cv'))
