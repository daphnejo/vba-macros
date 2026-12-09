from django.contrib import admin
from django.urls import reverse
from django.utils.html import format_html
from django.utils.translation import gettext_lazy as _

from .models import Modullar, Mavzular, AmaliyModul, AmaliyMavzu, TestModul, TestSavol, TestNatija, TopshiriqModul, Topshiriq, YuborilganTopshiriq

@admin.register(Modullar)
class ModullarAdmin(admin.ModelAdmin):
    list_display = ('id', 'title')

@admin.register(Mavzular)
class MavzularAdmin(admin.ModelAdmin):
    list_display = ('id', 'title', 'modul', 'order', 'created_at')
    list_filter = ('modul',)
    search_fields = ('title', 'content')
    ordering = ('modul', 'order')

@admin.register(AmaliyModul)
class AmaliyModulAdmin(admin.ModelAdmin):
    list_display = ('id', 'name')
    search_fields = ('name',)


@admin.register(AmaliyMavzu)
class AmaliyMavzuAdmin(admin.ModelAdmin):
    list_display = ('id', 'title', 'modul', 'created_at', 'order')
    list_filter = ('modul', 'created_at')
    search_fields = ('title', 'task_description', 'step_by_step_guide', 'explanation', 'code_example')
    ordering = ('order',)
    readonly_fields = ('created_at',)


@admin.register(TestModul)
class TestModulAdmin(admin.ModelAdmin):
    list_display = ('id', 'name')
    search_fields = ('name',)


@admin.register(TestSavol)
class TestSavolAdmin(admin.ModelAdmin):
    list_display = ('id', 'question', 'modul', 'correct_answer')
    search_fields = ('question',)
    list_filter = ('modul',)
    list_per_page = 20


@admin.register(TestNatija)
class TestNatijaAdmin(admin.ModelAdmin):
    list_display = ('user', 'modul', 'correct_answers', 'wrong_answers', 'score_percent', 'grade', 'created_at')
    list_filter = ('modul', 'grade', 'created_at')
    search_fields = ('user__email', 'modul__name')
    ordering = ('-created_at',)


@admin.register(TopshiriqModul)
class TopshiriqModulAdmin(admin.ModelAdmin):
    list_display = ('id', 'name')
    search_fields = ('name',)

@admin.register(Topshiriq)
class TopshiriqAdmin(admin.ModelAdmin):
    list_display = ('id', 'title', 'modul', 'deadline', 'created_at')
    list_filter = ('modul',)
    search_fields = ('title', 'description')
    date_hierarchy = 'created_at'

@admin.register(YuborilganTopshiriq)
class YuborilganTopshiriqAdmin(admin.ModelAdmin):
    list_display = ('id', 'user', 'topshiriq', 'submitted_at', 'status', 'download_link')
    list_filter = ('status', 'submitted_at')
    list_editable = ('status',)
    search_fields = ('user__email', 'topshiriq__title')
    readonly_fields = ('submitted_at', 'download_link')

    @admin.display(description=_("Solution file"))
    def download_link(self, obj):
        # Solutions are private uploads: link to the permission-checked view.
        if not obj.pk or not obj.solution_file:
            return "-"
        return format_html('<a href="{}">{}</a>', reverse('submission_file', args=[obj.pk]), _("Download"))
