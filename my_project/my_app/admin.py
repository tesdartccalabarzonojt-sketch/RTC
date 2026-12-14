from django.contrib import admin

from .models import DatasetEntry, Office, StaffProfile


@admin.register(Office)
class OfficeAdmin(admin.ModelAdmin):
    list_display = ('name', 'key', 'description')
    search_fields = ('name', 'key')


@admin.register(StaffProfile)
class StaffProfileAdmin(admin.ModelAdmin):
    list_display = ('user', 'created_at')
    filter_horizontal = ('offices',)
    search_fields = ('user__username', 'user__first_name', 'user__last_name')


@admin.register(DatasetEntry)
class DatasetEntryAdmin(admin.ModelAdmin):
    list_display = (
        'office',
        'key',
        'value',
        'workbook_name',
        'sheet_url',
        'sheet_tab',
        'sheet_synced_at',
        'updated_by',
        'updated_at',
    )
    list_filter = ('office',)
    search_fields = (
        'office__name',
        'key',
        'value',
        'note',
        'workbook_name',
        'sheet_url',
        'sheet_tab',
    )
