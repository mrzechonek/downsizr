from django.contrib import admin
from .models import WorkAgreement, TerminationAgent


@admin.register(WorkAgreement)
class WorkAgreementAdmin(admin.ModelAdmin):
    list_display = ['employee_name', 'employee_email', 'status', 'uploaded_at']
    list_filter = ['status', 'uploaded_at']
    search_fields = ['employee_name', 'employee_email']
    readonly_fields = ['uploaded_at']


@admin.register(TerminationAgent)
class TerminationAgentAdmin(admin.ModelAdmin):
    list_display = ['agent_id', 'work_agreement', 'status', 'created_at']
    list_filter = ['status', 'created_at']
    search_fields = ['agent_id', 'work_agreement__employee_name']
    readonly_fields = ['created_at', 'contacted_at', 'terminated_at']
