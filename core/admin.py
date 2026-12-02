from django.contrib import admin
from . import models

for m in (models.Profile, models.Skill, models.Education, models.Experience, models.FamilyMember,
          models.GalleryItem, models.ContactMessage, models.Language, models.Certification,
          models.Reference, models.CVSettings, models.ProjectImage, models.ProjectFile):
    admin.site.register(m)


class ProjectImageInline(admin.TabularInline):
    model = models.ProjectImage
    extra = 0


class ProjectFileInline(admin.TabularInline):
    model = models.ProjectFile
    extra = 0


@admin.register(models.Project)
class ProjectAdmin(admin.ModelAdmin):
    list_display = ('title', 'category', 'status', 'is_public', 'is_featured', 'created_at')
    prepopulated_fields = {'slug': ('title',)}
    inlines = [ProjectImageInline, ProjectFileInline]
