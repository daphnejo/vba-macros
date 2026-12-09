from django.conf import settings
from django.db import models
from django.utils.translation import gettext_lazy as _

from .helpers import youtube


class Modullar(models.Model):
    title = models.CharField(max_length=100)

    def __str__(self):
        return self.title


class Mavzular(models.Model):
    modul = models.ForeignKey(Modullar, on_delete=models.CASCADE)
    title = models.CharField(max_length=255)
    content = models.TextField()
    code_example = models.TextField(blank=True, null=True)
    explanation = models.TextField(blank=True, null=True)
    file_attachment = models.FileField(upload_to='nazariy_qisim_fayllari/', blank=True, null=True)
    video_url = models.URLField(blank=True, null=True)
    order = models.PositiveIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.title


class AmaliyModul(models.Model):
    name = models.CharField(max_length=100)

    def __str__(self):
        return self.name


class AmaliyMavzu(models.Model):
    modul = models.ForeignKey(AmaliyModul, on_delete=models.CASCADE)
    title = models.CharField(max_length=255)
    task_description = models.TextField(help_text="Bu darsda nima o'rganiladi")
    step_by_step_guide = models.TextField(help_text="Bosqichma-bosqich qanday qilish")
    code_example = models.TextField(blank=True, null=True, help_text="Agar VBA kodi kerak bo‘lsa")
    explanation = models.TextField(blank=True, null=True, help_text="Qo‘shimcha tushuntirish yoki eslatma")
    file_attachment = models.FileField(upload_to='amaliy_fayllar/', blank=True, null=True)
    video_url = models.URLField(blank=True, null=True)
    order = models.PositiveIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)

    def get_embed_url(self):
        return youtube.embed_url(self.video_url)

    def get_video_id(self):
        return youtube.extract_video_id(self.video_url)

    def get_thumbnail_url(self):
        return youtube.thumbnail_url(self.video_url)

    @property
    def step_guide_list(self):
        return [s.strip() for s in (self.step_by_step_guide or "").split('.') if s.strip()]

    @property
    def video_duration(self):
        """Human readable duration, or None when unknown (no API key / API error)."""
        return youtube.get_video_duration(self.video_url, self.get_video_id())

    def __str__(self):
        return self.title


class TestModul(models.Model):
    name = models.CharField(max_length=100)

    def __str__(self):
        return self.name


class TestSavol(models.Model):
    modul = models.ForeignKey(TestModul, on_delete=models.CASCADE, related_name='savollar')
    question = models.TextField()
    option_a = models.CharField(max_length=255)
    option_b = models.CharField(max_length=255)
    option_c = models.CharField(max_length=255)
    option_d = models.CharField(max_length=255)
    correct_answer = models.CharField(max_length=1, choices=[('A', 'A'), ('B', 'B'), ('C', 'C'), ('D', 'D')])

    def __str__(self):
        return self.question


class TestNatija(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    modul = models.ForeignKey("TestModul", on_delete=models.CASCADE)
    correct_answers = models.IntegerField()
    wrong_answers = models.IntegerField()
    score_percent = models.IntegerField()
    grade = models.CharField(max_length=20)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.user} - {self.modul} - {self.score_percent}%"



class TopshiriqModul(models.Model):
    name = models.CharField(max_length=100)

    def __str__(self):
        return self.name

class Topshiriq(models.Model):
    modul = models.ForeignKey(TopshiriqModul, on_delete=models.CASCADE)
    title = models.CharField(max_length=255)
    description = models.TextField()
    requirements = models.TextField(blank=True, null=True)
    example_file = models.FileField(upload_to='topshiriq_examples/', blank=True, null=True)
    deadline = models.DateTimeField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.title

class YuborilganTopshiriq(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    topshiriq = models.ForeignKey(Topshiriq, on_delete=models.CASCADE)
    solution_file = models.FileField(upload_to='yechimlar/')
    comment = models.TextField(blank=True, null=True)
    submitted_at = models.DateTimeField(auto_now_add=True)
    STATUS_CHOICES = [
        # Uzbek msgids are kept on purpose: they match the existing migration state,
        # so translating the labels does not require a new migration.
        ('pending', _('Yuborilgan')),
        ('reviewed', _('Tekshirilgan')),
        ('rejected', _('Qaytarilgan')),
    ]
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')

    def __str__(self):
        return f"{self.user} - {self.topshiriq.title}"

