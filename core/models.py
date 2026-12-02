"""
Modelu dadus Portfolio. Tabela hanesan iha versaun PHP/MySQL:
profile, projects, skills, education, experience, family, gallery, contact_messages
+ foun: ProjectImage, ProjectFile (rai projetu), Language, Certification, Reference, CVSettings (kria CV).
"""
import os
import time
import uuid

from django.db import models
from django.utils.deconstruct import deconstructible
from django.utils.text import slugify


@deconstructible
class UniqueUploadTo:
    """Naran ficheiru hanesan PHP: <uniqid>_<time>.<ext> iha pasta `folder/`."""

    def __init__(self, folder):
        self.folder = folder

    def __call__(self, instance, filename):
        ext = os.path.splitext(filename)[1].lower() or ''
        return f"{self.folder}/{uuid.uuid4().hex[:13]}_{int(time.time())}{ext}"

    def __eq__(self, other):
        return isinstance(other, UniqueUploadTo) and other.folder == self.folder


_unique_name = UniqueUploadTo


upload_profile = _unique_name('profile')
upload_cv = _unique_name('cv')
upload_projects = _unique_name('projects')
upload_project_images = _unique_name('projects/screens')
upload_project_files = _unique_name('projects/files')
upload_education = _unique_name('education')
upload_family = _unique_name('family')
upload_gallery = _unique_name('gallery')
upload_certificates = _unique_name('certificates')
upload_signature = _unique_name('signature')


class TimeStamped(models.Model):
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        abstract = True


# ------------------------------------------------------------------
# PERFIL
# ------------------------------------------------------------------
class Profile(TimeStamped):
    name = models.CharField("Naran kompletu", max_length=100)
    title = models.CharField("Títulu / pozisaun", max_length=150, blank=True, default="")
    bio = models.TextField("Biografia", blank=True, default="")
    cv_file = models.FileField("Ficheiru CV", upload_to=upload_cv, blank=True, null=True)
    email = models.EmailField(max_length=100, blank=True, default="")
    phone = models.CharField(max_length=50, blank=True, default="")
    address = models.TextField(blank=True, default="")
    photo = models.ImageField(upload_to=upload_profile, blank=True, null=True)
    linkedin = models.URLField(max_length=255, blank=True, default="")
    github = models.URLField(max_length=255, blank=True, default="")
    # Dadus pesoál ba CV
    birth_date = models.DateField("Data moris", null=True, blank=True)
    birth_place = models.CharField("Fatin moris", max_length=120, blank=True, default="")
    nationality = models.CharField("Nasionalidade", max_length=80, blank=True, default="Timor-Leste")
    gender = models.CharField("Seksu", max_length=20, blank=True, default="")
    marital_status = models.CharField("Estadu sivíl", max_length=40, blank=True, default="")
    website = models.URLField(max_length=255, blank=True, default="")
    # Identidade pesoál (CV)
    father_name = models.CharField("Naran aman", max_length=120, blank=True, default="")
    mother_name = models.CharField("Naran inan", max_length=120, blank=True, default="")
    religion = models.CharField("Relijiaun", max_length=60, blank=True, default="")
    id_number = models.CharField("Nº Bilhete Identidade (BI)", max_length=60, blank=True, default="")
    electoral_number = models.CharField("Nº Kartaun Eleitorál", max_length=60, blank=True, default="")
    passport_number = models.CharField("Nº Pasaporte", max_length=60, blank=True, default="")
    driving_license = models.CharField("Karta kondusaun", max_length=60, blank=True, default="")
    blood_type = models.CharField("Tipu raan", max_length=5, blank=True, default="")
    height = models.CharField("Altura", max_length=20, blank=True, default="")
    weight = models.CharField("Todan", max_length=20, blank=True, default="")
    municipality = models.CharField("Munisípiu", max_length=80, blank=True, default="")
    admin_post = models.CharField("Postu Administrativu", max_length=80, blank=True, default="")
    suco = models.CharField("Suku", max_length=80, blank=True, default="")
    aldeia = models.CharField("Aldeia", max_length=80, blank=True, default="")
    hobbies = models.CharField("Hobi / Interese", max_length=255, blank=True, default="")
    updated_at = models.DateTimeField(auto_now=True)

    # (xave, label) — xave sira ne'ebé bele hili atu hatudu iha CV
    IDENTITY_FIELDS = (
        ('birth', 'Data no fatin moris'),
        ('gender', 'Seksu'),
        ('nationality', 'Nasionalidade'),
        ('marital_status', 'Estadu sivíl'),
        ('religion', 'Relijiaun'),
        ('father_name', 'Naran aman'),
        ('mother_name', 'Naran inan'),
        ('origin', 'Orijen (Aldeia / Suku / Postu / Munisípiu)'),
        ('id_number', 'Nº Bilhete Identidade'),
        ('electoral_number', 'Nº Kartaun Eleitorál'),
        ('passport_number', 'Nº Pasaporte'),
        ('driving_license', 'Karta kondusaun'),
        ('blood_type', 'Tipu raan'),
        ('height', 'Altura'),
        ('weight', 'Todan'),
        ('hobbies', 'Hobi / Interese'),
    )
    SENSITIVE_FIELDS = ('id_number', 'electoral_number', 'passport_number', 'driving_license')

    def identity_value(self, key):
        if key == 'birth':
            if not self.birth_date and not self.birth_place:
                return ''
            d = self.birth_date.strftime('%d/%m/%Y') if self.birth_date else ''
            return ', '.join(x for x in (self.birth_place, d) if x)
        if key == 'origin':
            return ', '.join(x for x in (self.aldeia, self.suco, self.admin_post, self.municipality) if x)
        return getattr(self, key, '') or ''

    class Meta:
        db_table = 'profile'
        verbose_name = "Perfil"
        verbose_name_plural = "Perfil"

    def __str__(self):
        return self.name

    @classmethod
    def get(cls):
        return cls.objects.order_by('id').first()


# ------------------------------------------------------------------
# PROJETU (+ rai screenshot no ficheiru projetu)
# ------------------------------------------------------------------
class Project(TimeStamped):
    STATUS_CHOICES = (
        ('completed', 'Kompletu'),
        ('ongoing', 'Sei halao'),
        ('planned', 'Planeadu'),
    )
    CATEGORY_CHOICES = (
        ('Web', 'Aplikasaun Web'),
        ('Mobile', 'Aplikasaun Mobile'),
        ('Desktop', 'Aplikasaun Desktop'),
        ('Database', 'Database / Dadus'),
        ('Network', 'Rede / Infraestrutura'),
        ('Design', 'Design / UI'),
        ('Akademiku', 'Projetu Akadémiku / Monografia'),
        ('Seluk', 'Seluk'),
    )

    title = models.CharField("Títulu", max_length=200)
    slug = models.SlugField(max_length=220, unique=True, blank=True)
    description = models.TextField("Deskrisaun badak", blank=True, default="")
    content = models.TextField("Deskrisaun kompletu / dokumentasaun", blank=True, default="",
                               help_text="Objetivu, funsionalidade, oinsa instala, lisaun aprende...")
    technology = models.CharField("Teknolojia", max_length=255, blank=True, default="")
    image = models.ImageField("Foto kapa", upload_to=upload_projects, blank=True, null=True)
    link = models.URLField("Link demo", max_length=255, blank=True, default="")
    github_link = models.URLField("Link GitHub", max_length=255, blank=True, default="")
    video_link = models.URLField("Link vídeo (YouTube)", max_length=255, blank=True, default="")
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='completed')
    category = models.CharField("Kategoria", max_length=30, choices=CATEGORY_CHOICES, default='Web')
    role = models.CharField("Ha'u-nia papél", max_length=150, blank=True, default="")
    client = models.CharField("Kliente / Institusaun", max_length=150, blank=True, default="")
    start_date = models.DateField("Data hahú", null=True, blank=True)
    end_date = models.DateField("Data remata", null=True, blank=True)
    is_featured = models.BooleanField("Destaka iha pájina prinsipál", default=True)
    is_public = models.BooleanField("Hatudu ba públiku", default=True,
                                    help_text="Se la marka, projetu rai de'it iha painel (privadu).")
    show_in_cv = models.BooleanField("Hatama iha CV", default=True)
    order = models.PositiveIntegerField("Orden", default=0)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'projects'
        ordering = ['order', '-created_at']
        verbose_name = "Projetu"
        verbose_name_plural = "Projetu Sira"

    def __str__(self):
        return self.title

    def save(self, *args, **kwargs):
        if not self.slug:
            base = slugify(self.title)[:200] or 'projetu'
            slug, n = base, 2
            while Project.objects.filter(slug=slug).exclude(pk=self.pk).exists():
                slug = f"{base}-{n}"
                n += 1
            self.slug = slug
        super().save(*args, **kwargs)

    @property
    def tech_list(self):
        return [t.strip() for t in (self.technology or '').split(',') if t.strip()]


class ProjectImage(TimeStamped):
    project = models.ForeignKey(Project, on_delete=models.CASCADE, related_name='images')
    image = models.ImageField(upload_to=upload_project_images)
    caption = models.CharField("Deskrisaun", max_length=200, blank=True, default="")
    order = models.PositiveIntegerField(default=0)

    class Meta:
        db_table = 'project_images'
        ordering = ['order', 'id']


class ProjectFile(TimeStamped):
    project = models.ForeignKey(Project, on_delete=models.CASCADE, related_name='files')
    title = models.CharField("Naran ficheiru", max_length=200, blank=True, default="")
    file = models.FileField(upload_to=upload_project_files)
    size = models.PositiveBigIntegerField(default=0)
    is_public = models.BooleanField("Públiku bele download", default=False)

    class Meta:
        db_table = 'project_files'
        ordering = ['-created_at']

    @property
    def extension(self):
        return os.path.splitext(self.file.name)[1].lower().lstrip('.')

    @property
    def icon(self):
        e = self.extension
        return {
            'pdf': 'file-earmark-pdf-fill', 'doc': 'file-earmark-word-fill', 'docx': 'file-earmark-word-fill',
            'ppt': 'file-earmark-slides-fill', 'pptx': 'file-earmark-slides-fill', 'xls': 'file-earmark-excel-fill',
            'xlsx': 'file-earmark-excel-fill', 'zip': 'file-earmark-zip-fill', 'rar': 'file-earmark-zip-fill',
            '7z': 'file-earmark-zip-fill', 'sql': 'database-fill', 'png': 'file-earmark-image-fill',
            'jpg': 'file-earmark-image-fill', 'jpeg': 'file-earmark-image-fill', 'mp4': 'file-earmark-play-fill',
        }.get(e, 'file-earmark-code-fill')

    @property
    def size_label(self):
        s = float(self.size or 0)
        for unit in ('B', 'KB', 'MB', 'GB'):
            if s < 1024 or unit == 'GB':
                return f"{s:.0f} {unit}" if unit == 'B' else f"{s:.1f} {unit}"
            s /= 1024


# ------------------------------------------------------------------
# HABILIDADE, EDUKASAUN, EXPERIÉNSIA, FAMILIA, GALERIA, MENSAJEN
# ------------------------------------------------------------------
class Skill(TimeStamped):
    CATEGORY_CHOICES = [(c, c) for c in ('Backend', 'Frontend', 'Database', 'Design', 'Outros')]
    name = models.CharField(max_length=100)
    category = models.CharField(max_length=100, blank=True, default="Backend")
    level = models.PositiveSmallIntegerField(default=50, help_text="Persentajen 0-100")
    icon = models.CharField(max_length=100, blank=True, default="")

    class Meta:
        db_table = 'skills'
        ordering = ['category', '-level']

    def __str__(self):
        return self.name


class Education(TimeStamped):
    institution = models.CharField(max_length=200)
    degree = models.CharField(max_length=200, blank=True, default="")
    field = models.CharField(max_length=200, blank=True, default="")
    start_year = models.PositiveSmallIntegerField(null=True, blank=True)
    end_year = models.PositiveSmallIntegerField(null=True, blank=True)
    image = models.ImageField(upload_to=upload_education, blank=True, null=True)
    description = models.TextField(blank=True, default="")

    class Meta:
        db_table = 'education'
        ordering = ['-start_year']

    def __str__(self):
        return self.institution


class Experience(TimeStamped):
    company = models.CharField(max_length=200)
    position = models.CharField(max_length=200, blank=True, default="")
    start_date = models.DateField(null=True, blank=True)
    end_date = models.DateField(null=True, blank=True)
    is_current = models.BooleanField(default=False)
    description = models.TextField(blank=True, default="")

    class Meta:
        db_table = 'experience'
        ordering = ['-start_date']

    def __str__(self):
        return f"{self.position} — {self.company}"


class FamilyMember(TimeStamped):
    RELATIONS = ['Inan', 'Aman', 'Maun', 'Alin', 'Biin', 'Oan', 'Avó', 'Avô', 'Tiu', 'Tia',
                 'Namorada', 'Namorado', 'Amiga', 'Amigo']
    name = models.CharField(max_length=100)
    relation = models.CharField(max_length=100, blank=True, default="")
    photo = models.ImageField(upload_to=upload_family, blank=True, null=True)
    description = models.TextField(blank=True, default="")

    class Meta:
        db_table = 'family'
        ordering = ['id']

    def __str__(self):
        return self.name


class GalleryItem(TimeStamped):
    CATEGORIES = ['Edukasaun', 'Familia', 'Servisu', 'Projetu', 'Viagem', 'Eventos', 'Pessoal']
    title = models.CharField(max_length=200, blank=True, default="")
    image = models.ImageField(upload_to=upload_gallery)
    category = models.CharField(max_length=100, blank=True, default="")
    description = models.TextField(blank=True, default="")

    class Meta:
        db_table = 'gallery'
        ordering = ['-created_at']


class ContactMessage(TimeStamped):
    sender_name = models.CharField(max_length=100, blank=True, default="")
    sender_email = models.EmailField(max_length=100, blank=True, default="")
    subject = models.CharField(max_length=200, blank=True, default="")
    message = models.TextField(blank=True, default="")
    is_read = models.BooleanField(default=False)

    class Meta:
        db_table = 'contact_messages'
        ordering = ['-created_at']


# ------------------------------------------------------------------
# KRIA CV (dadus adisionál + konfigurasaun)
# ------------------------------------------------------------------
class Language(models.Model):
    LEVELS = (
        ('Nativu', 'Nativu / Lian inan'),
        ('Fluente', 'Fluente'),
        ('Di\'ak', 'Di\'ak'),
        ('Báziku', 'Báziku'),
    )
    name = models.CharField("Lian", max_length=60)
    level = models.CharField("Nivel", max_length=20, choices=LEVELS, default='Fluente')
    order = models.PositiveIntegerField(default=0)

    class Meta:
        db_table = 'cv_languages'
        ordering = ['order', 'id']

    def __str__(self):
        return self.name

    @property
    def percent(self):
        return {'Nativu': 100, 'Fluente': 85, "Di'ak": 65, 'Báziku': 40}.get(self.level, 50)


class Certification(models.Model):
    name = models.CharField("Naran sertifikadu / formasaun", max_length=200)
    issuer = models.CharField("Institusaun", max_length=200, blank=True, default="")
    year = models.PositiveSmallIntegerField("Tinan", null=True, blank=True)
    file = models.FileField(upload_to=upload_certificates, blank=True, null=True)
    order = models.PositiveIntegerField(default=0)

    class Meta:
        db_table = 'cv_certifications'
        ordering = ['order', '-year']

    def __str__(self):
        return self.name


class Reference(models.Model):
    name = models.CharField("Naran", max_length=150)
    position = models.CharField("Pozisaun", max_length=150, blank=True, default="")
    organization = models.CharField("Organizasaun", max_length=200, blank=True, default="")
    phone = models.CharField(max_length=50, blank=True, default="")
    email = models.EmailField(blank=True, default="")
    order = models.PositiveIntegerField(default=0)

    class Meta:
        db_table = 'cv_references'
        ordering = ['order', 'id']

    def __str__(self):
        return self.name


class CVSettings(models.Model):
    TEMPLATES = (
        ('classic', 'Klásiku'),
        ('modern', 'Modernu'),
        ('simple', 'Simples (ATS)'),
        ('elegant', 'Elegante'),
        ('executive', 'Ezekutivu'),
        ('creative', 'Kriativu'),
        ('minimal', 'Minimalista'),
        ('professional', 'Profisionál'),
        ('timeline', 'Timeline'),
        ('compact', 'Kompaktu'),
    )
    TEMPLATE_INFO = {
        'classic': 'Koluna rua, sidebar kór-mean iha karuk.',
        'modern': 'Header boot ho gradiente no foto.',
        'simple': 'Preto-mutin, fasil ba sistema ATS (rekrutamentu online).',
        'elegant': 'Klean no klásiku, títulu iha klaran, letra serif.',
        'executive': 'Sidebar kór-naroman iha kuana, formál.',
        'creative': 'Sidebar ho kór aksentu, moderna no kolorida.',
        'minimal': 'Espasu barak, títulu seksaun iha karuk.',
        'professional': 'Header mutin ho liña kór, foto iha kuana.',
        'timeline': 'Experiénsia no edukasaun hanesan liña tempu.',
        'compact': 'Koluna rua ho letra ki\'ik — informasaun barak iha pájina ida.',
    }
    DEFAULT_COLORS = {'primary_color': '#1a3a5c', 'accent_color': '#c8a84b', 'bg_color': '#ffffff', 'text_color': '#22303f'}
    DEFAULT_IDENTITY = 'birth,gender,nationality,marital_status,religion,father_name,mother_name,origin'
    DEFAULT_DECLARATION = ("Hau deklara katak informasaun hotu iha CV ne'e loos no tuir realidade. "
                           "Hau prontu atu aprezenta dokumentu sira ne'ebé presiza.")

    template = models.CharField(max_length=20, choices=TEMPLATES, default='classic')
    primary_color = models.CharField("Kór prinsipál", max_length=7, default='#1a3a5c')
    bg_color = models.CharField("Kór background", max_length=7, default='#ffffff')
    text_color = models.CharField("Kór letra", max_length=7, default='#22303f')
    # Letra & pájina
    SPACING = (('compact', 'Kompaktu'), ('normal', 'Normál'), ('relaxed', 'Luan'))
    FIT_MODES = (
        ('auto', 'Automátiku — hamenus uitoan se liu pájina ida uitoan'),
        ('one', 'Obriga pájina ida — hamenus letra to\'o tama'),
        ('off', 'La ajusta — CV bele pájina barak'),
    )
    FONT_MIN, FONT_MAX, FONT_DEFAULT = 7.0, 14.0, 10.5
    font_size = models.FloatField("Medida letra (pt)", default=10.5)
    spacing = models.CharField("Espasu", max_length=10, choices=SPACING, default='normal')
    fit_mode = models.CharField("Pájina", max_length=10, choices=FIT_MODES, default='auto')
    accent_color = models.CharField(max_length=7, default='#c8a84b')
    summary = models.TextField("Rezumu profisionál (CV)", blank=True, default="",
                               help_text="Se mamuk, uza Biografia husi Perfil.")
    show_photo = models.BooleanField(default=True)
    show_personal = models.BooleanField("Hatudu dadus pesoál", default=True)
    show_projects = models.BooleanField(default=True)
    show_skills = models.BooleanField(default=True)
    show_languages = models.BooleanField(default=True)
    show_certifications = models.BooleanField(default=True)
    show_references = models.BooleanField(default=True)
    max_projects = models.PositiveSmallIntegerField(default=4)
    public_cv = models.BooleanField("Publika CV iha website (/cv/)", default=True)
    use_generated_cv = models.BooleanField(
        "Butaun 'Download CV' uza CV ne'ebé kria iha sistema", default=False,
        help_text="Se la marka, uza ficheiru CV ne'ebé upload iha Perfil (se iha).")
    identity_fields = models.CharField(max_length=400, blank=True, default=DEFAULT_IDENTITY)
    # Asinatura
    signature = models.ImageField(upload_to=upload_signature, blank=True, null=True)
    show_signature = models.BooleanField("Hatudu asinatura", default=True)
    signature_place = models.CharField("Fatin", max_length=80, blank=True, default="Dili")
    signature_date = models.DateField("Data (mamuk = ohin)", null=True, blank=True)
    show_declaration = models.BooleanField("Hatudu deklarasaun", default=True)
    declaration = models.TextField("Deklarasaun", blank=True, default=DEFAULT_DECLARATION)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'cv_settings'
        verbose_name = "Konfigurasaun CV"

    @classmethod
    def get(cls):
        obj = cls.objects.order_by('id').first()
        return obj or cls.objects.create()

    @property
    def identity_keys(self):
        return [k for k in (self.identity_fields or '').split(',') if k]
