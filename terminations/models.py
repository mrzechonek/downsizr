from django.db import models
from django.core.validators import FileExtensionValidator
from django.utils import timezone


class WorkAgreement(models.Model):
    """Model to store uploaded work agreements"""
    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('processing', 'Processing'),
        ('processed', 'Processed'),
        ('error', 'Error'),
    ]
    
    employee_name = models.CharField(max_length=255)
    employee_email = models.EmailField()
    agreement_file = models.FileField(
        upload_to='agreements/',
        validators=[FileExtensionValidator(allowed_extensions=['pdf', 'doc', 'docx', 'txt'])]
    )
    uploaded_at = models.DateTimeField(auto_now_add=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    extracted_info = models.JSONField(default=dict, blank=True)
    notes = models.TextField(blank=True)
    
    class Meta:
        ordering = ['-uploaded_at']
    
    def __str__(self):
        return f"{self.employee_name} - {self.uploaded_at.strftime('%Y-%m-%d')}"


class TerminationAgent(models.Model):
    """Model to track AI agents that handle terminations"""
    STATUS_CHOICES = [
        ('created', 'Created'),
        ('contacting', 'Contacting'),
        ('terminated', 'Terminated'),
        ('failed', 'Failed'),
    ]
    
    work_agreement = models.OneToOneField(WorkAgreement, on_delete=models.CASCADE, related_name='agent')
    agent_id = models.CharField(max_length=255, unique=True, blank=True)
    chat_token = models.CharField(max_length=64, unique=True, blank=True, null=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='created')
    created_at = models.DateTimeField(auto_now_add=True)
    contacted_at = models.DateTimeField(null=True, blank=True)
    terminated_at = models.DateTimeField(null=True, blank=True)
    contact_log = models.JSONField(default=list, blank=True)
    chat_history = models.JSONField(default=list, blank=True)
    termination_message = models.TextField(blank=True)
    
    class Meta:
        ordering = ['-created_at']
    
    def __str__(self):
        return f"Agent for {self.work_agreement.employee_name} - {self.status}"
