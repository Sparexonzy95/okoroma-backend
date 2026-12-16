from django.contrib import admin
from apps.journal.models import Article, Category


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ("name", "slug", "created_at")
    prepopulated_fields = {"slug": ("name",)}


@admin.register(Article)
class ArticleAdmin(admin.ModelAdmin):
    list_display = ("title", "status", "category", "featured", "published_iso")
    list_filter = ("status", "featured", "category")
    search_fields = ("title", "slug", "topic")
    prepopulated_fields = {"slug": ("title",)}
