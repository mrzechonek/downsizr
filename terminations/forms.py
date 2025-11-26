from django import forms
from .models import WorkAgreement


class WorkAgreementForm(forms.ModelForm):
    class Meta:
        model = WorkAgreement
        fields = ['employee_name', 'employee_email', 'agreement_file', 'notes']
        widgets = {
            'employee_name': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Enter employee name'
            }),
            'employee_email': forms.EmailInput(attrs={
                'class': 'form-control',
                'placeholder': 'Enter employee email'
            }),
            'agreement_file': forms.FileInput(attrs={
                'class': 'form-control',
                'accept': '.pdf,.doc,.docx,.txt'
            }),
            'notes': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 4,
                'placeholder': 'Optional notes about this termination'
            }),
        }

