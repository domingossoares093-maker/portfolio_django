from django.conf import settings


def portfolio(request):
    """Dadus komun ba template hotu: perfil no total mensajen seidauk lee (painel)."""
    from core.models import Profile, ContactMessage, CVSettings
    ctx = {'site_name': getattr(settings, 'SITE_NAME', 'Portfolio')}
    try:
        ctx['profile'] = Profile.get()
        if request.path.startswith('/admin/') and request.user.is_authenticated:
            ctx['unread_count'] = ContactMessage.objects.filter(is_read=False).count()
        ctx['cv_settings'] = CVSettings.objects.order_by('id').first()
    except Exception:
        # Database seidauk migra
        pass
    return ctx
