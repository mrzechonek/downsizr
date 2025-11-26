from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.http import JsonResponse
from django.views.decorators.http import require_http_methods
from django.views.decorators.csrf import csrf_exempt
from .models import WorkAgreement, TerminationAgent
from .forms import WorkAgreementForm
from .ai_agent import create_termination_agent, process_agreement, contact_employee, execute_termination, get_chat_response
import json


def home(request):
    """Home page showing list of work agreements"""
    agreements = WorkAgreement.objects.all()
    return render(request, 'terminations/home.html', {'agreements': agreements})


def upload_agreement(request):
    """View for uploading a work agreement"""
    if request.method == 'POST':
        form = WorkAgreementForm(request.POST, request.FILES)
        if form.is_valid():
            agreement = form.save()
            messages.success(request, f'Work agreement for {agreement.employee_name} uploaded successfully.')
            
            # Process the agreement asynchronously (in a real app, use Celery)
            try:
                process_agreement(agreement)
            except Exception as e:
                messages.error(request, f'Error processing agreement: {str(e)}')
            
            return redirect('agreement_detail', pk=agreement.pk)
    else:
        form = WorkAgreementForm()
    
    return render(request, 'terminations/upload.html', {'form': form})


def agreement_detail(request, pk):
    """View showing details of a work agreement and its agent"""
    agreement = get_object_or_404(WorkAgreement, pk=pk)
    agent = getattr(agreement, 'agent', None)
    return render(request, 'terminations/agreement_detail.html', {
        'agreement': agreement,
        'agent': agent,
    })


def create_agent(request, pk):
    """Create an AI agent for a work agreement"""
    agreement = get_object_or_404(WorkAgreement, pk=pk)
    
    if hasattr(agreement, 'agent'):
        messages.warning(request, 'An agent already exists for this agreement.')
        return redirect('agreement_detail', pk=pk)
    
    try:
        agent = create_termination_agent(agreement)
        messages.success(request, 'Termination agent created successfully.')
    except Exception as e:
        messages.error(request, f'Error creating agent: {str(e)}')
    
    return redirect('agreement_detail', pk=pk)


def contact_employee_view(request, pk):
    """Trigger agent to contact the employee"""
    agreement = get_object_or_404(WorkAgreement, pk=pk)
    
    if not hasattr(agreement, 'agent'):
        messages.error(request, 'No agent exists for this agreement. Please create one first.')
        return redirect('agreement_detail', pk=pk)
    
    agent = agreement.agent
    
    try:
        contact_employee(agent, request)
        messages.success(request, 'Employee contacted successfully.')
    except Exception as e:
        messages.error(request, f'Error contacting employee: {str(e)}')
    
    return redirect('agreement_detail', pk=pk)


def execute_termination_view(request, pk):
    """Execute the termination"""
    agreement = get_object_or_404(WorkAgreement, pk=pk)
    
    if not hasattr(agreement, 'agent'):
        messages.error(request, 'No agent exists for this agreement.')
        return redirect('agreement_detail', pk=pk)
    
    agent = agreement.agent
    
    try:
        execute_termination(agent)
        messages.success(request, 'Termination executed successfully.')
    except Exception as e:
        messages.error(request, f'Error executing termination: {str(e)}')
    
    return redirect('agreement_detail', pk=pk)


def delete_agreement(request, pk):
    """Delete a work agreement"""
    agreement = get_object_or_404(WorkAgreement, pk=pk)
    if request.method == 'POST':
        agreement.delete()
        messages.success(request, 'Work agreement deleted successfully.')
        return redirect('home')
    return render(request, 'terminations/delete_confirm.html', {'agreement': agreement})


def employee_chat(request, chat_token):
    """Chat interface for employees to conduct exit interview"""
    agent = get_object_or_404(TerminationAgent, chat_token=chat_token)
    agreement = agent.work_agreement
    
    return render(request, 'terminations/employee_chat.html', {
        'agent': agent,
        'agreement': agreement,
    })


@require_http_methods(["POST"])
def chat_message(request, chat_token):
    """Handle chat messages from employees"""
    agent = get_object_or_404(TerminationAgent, chat_token=chat_token)
    
    try:
        data = json.loads(request.body)
        user_message = data.get('message', '').strip()
        
        if not user_message:
            return JsonResponse({'error': 'Message cannot be empty'}, status=400)
        
        # Get AI response
        response = get_chat_response(agent, user_message)
        
        return JsonResponse({
            'response': response,
            'success': True
        })
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)
