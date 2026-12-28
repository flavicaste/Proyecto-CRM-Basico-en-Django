from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin

from .models import Client, Company, Interaction, User


@admin.register(User)
class UserAdmin(BaseUserAdmin):
    list_display = ('username', 'first_name', 'last_name', 'email', 'role', 'department', 'is_active')
    list_filter = ('role', 'department', 'is_active', 'is_staff')
    search_fields = ('username', 'first_name', 'last_name', 'email')
    fieldsets = BaseUserAdmin.fieldsets + (
        ('Información comercial', {'fields': ('role', 'phone', 'department', 'job_title')}),
    )
    add_fieldsets = BaseUserAdmin.add_fieldsets + (
        ('Información comercial', {'fields': ('first_name', 'last_name', 'email', 'role', 'phone', 'department', 'job_title')}),
    )


class ClientInline(admin.TabularInline):
    model = Client
    extra = 0
    fields = ('first_name', 'last_name', 'email', 'sales_rep', 'status', 'estimated_value')
    show_change_link = True


@admin.register(Company)
class CompanyAdmin(admin.ModelAdmin):
    list_display = ('name', 'industry', 'city', 'country', 'phone', 'email', 'created_at')
    list_filter = ('industry', 'country', 'city')
    search_fields = ('name', 'tax_id', 'email', 'city')
    inlines = [ClientInline]


class InteractionInline(admin.TabularInline):
    model = Interaction
    extra = 0
    fields = ('interaction_type', 'subject', 'user', 'date', 'outcome', 'next_follow_up')
    show_change_link = True


@admin.register(Client)
class ClientAdmin(admin.ModelAdmin):
    list_display = ('full_name', 'email', 'company', 'sales_rep', 'status', 'estimated_value', 'created_at')
    list_filter = ('status', 'company', 'sales_rep', 'created_at')
    search_fields = ('first_name', 'last_name', 'email', 'phone', 'company__name')
    autocomplete_fields = ('company', 'sales_rep')
    inlines = [InteractionInline]


@admin.register(Interaction)
class InteractionAdmin(admin.ModelAdmin):
    list_display = ('subject', 'client', 'interaction_type', 'user', 'date', 'outcome', 'next_follow_up')
    list_filter = ('interaction_type', 'outcome', 'user', 'date')
    search_fields = ('subject', 'summary', 'client__first_name', 'client__last_name', 'client__company__name')
    date_hierarchy = 'date'


admin.site.site_header = 'CRM Básico — Administración'
admin.site.site_title = 'CRM Básico Admin'
admin.site.index_title = 'Panel de gestión comercial'
