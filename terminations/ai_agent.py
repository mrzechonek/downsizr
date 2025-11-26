"""
AI Agent functionality for processing work agreements and handling terminations
"""
import os
import uuid
from django.conf import settings
from django.utils import timezone
from openai import OpenAI
from .models import WorkAgreement, TerminationAgent


def get_openai_client():
    """Get OpenAI client"""
    api_key = settings.OPENAI_API_KEY
    if not api_key:
        raise ValueError("OPENAI_API_KEY not set in environment variables")
    return OpenAI(api_key=api_key)


def extract_agreement_info(agreement):
    """
    Extract information from the work agreement file using AI
    This is a simplified version - in production, you'd use document parsing
    """
    client = get_openai_client()
    
    # Read the file content (simplified - in production, use proper PDF/DOC parsing)
    try:
        if agreement.agreement_file:
            # Open and read the file
            with agreement.agreement_file.open('r') as f:
                # For text files, read directly
                if agreement.agreement_file.name.endswith('.txt'):
                    content = f.read()
                else:
                    # For PDF/DOC files, you'd use libraries like PyPDF2 or python-docx
                    # For now, we'll create a placeholder with basic info
                    content = f"Work agreement for {agreement.employee_name}\nEmail: {agreement.employee_email}\n\n[Note: PDF/DOC file parsing not fully implemented. In production, use PyPDF2 or python-docx to extract full text.]"
        else:
            content = ""
    except Exception as e:
        content = f"Error reading file: {str(e)}"
    
    # Use OpenAI to extract key information
    prompt = f"""
    Extract the following information from this work agreement:
    - Employee name
    - Employee email
    - Position/Title
    - Start date
    - Termination clauses
    - Notice period
    - Any special conditions
    
    Agreement content:
    {content}
    
    Return a JSON object with the extracted information.
    """
    
    try:
        response = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[
                {"role": "system", "content": "You are a helpful assistant that extracts information from work agreements. Return only valid JSON."},
                {"role": "user", "content": prompt}
            ],
            temperature=0.3,
        )
        
        extracted_text = response.choices[0].message.content
        # Parse JSON (simplified - add proper error handling)
        import json
        try:
            extracted_info = json.loads(extracted_text)
        except:
            extracted_info = {"raw_response": extracted_text}
        
        return extracted_info
    except Exception as e:
        return {"error": str(e), "content": content}


def process_agreement(agreement):
    """Process a work agreement and extract information"""
    agreement.status = 'processing'
    agreement.save()
    
    try:
        extracted_info = extract_agreement_info(agreement)
        agreement.extracted_info = extracted_info
        agreement.status = 'processed'
        agreement.save()
    except Exception as e:
        agreement.status = 'error'
        agreement.notes = f"Processing error: {str(e)}"
        agreement.save()
        raise


def create_termination_agent(agreement):
    """Create an AI agent for handling the termination"""
    if not agreement.status == 'processed':
        raise ValueError("Agreement must be processed before creating an agent")
    
    agent_id = str(uuid.uuid4())
    chat_token = uuid.uuid4().hex  # Generate a secure token for chat access
    
    agent = TerminationAgent.objects.create(
        work_agreement=agreement,
        agent_id=agent_id,
        chat_token=chat_token,
        status='created'
    )
    
    return agent


def generate_contact_message(agent, chat_url):
    """Generate a professional termination contact message"""
    client = get_openai_client()
    agreement = agent.work_agreement
    
    prompt = f"""
    Generate a professional, respectful termination message for an employee.
    
    Employee Information:
    - Name: {agreement.employee_name}
    - Email: {agreement.employee_email}
    - Agreement Details: {agreement.extracted_info}
    
    Create a clear, professional message that:
    1. Acknowledges their service
    2. Clearly states the termination decision
    3. Provides next steps
    4. Maintains a respectful tone
    5. Mentions that they can use the exit interview chat link to ask questions: {chat_url}
    
    Keep it concise and professional. Include the chat link naturally in the message.
    """
    
    try:
        response = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[
                {"role": "system", "content": "You are a professional HR assistant. Write clear, respectful termination communications."},
                {"role": "user", "content": prompt}
            ],
            temperature=0.7,
        )
        
        return response.choices[0].message.content
    except Exception as e:
        return f"Error generating message: {str(e)}"


def contact_employee(agent, request=None):
    """Contact the employee via the AI agent"""
    if agent.status not in ['created', 'contacting']:
        raise ValueError(f"Cannot contact employee. Agent status: {agent.status}")
    
    agent.status = 'contacting'
    agent.save()
    
    try:
        # Generate chat URL
        if request:
            chat_url = request.build_absolute_uri(f'/chat/{agent.chat_token}/')
        else:
            # Fallback if no request object
            chat_url = f"http://localhost:8000/chat/{agent.chat_token}/"
        
        message = generate_contact_message(agent, chat_url)
        
        # Log the contact
        contact_log = agent.contact_log or []
        contact_log.append({
            'timestamp': timezone.now().isoformat(),
            'message': message,
            'method': 'email',
            'recipient': agent.work_agreement.employee_email,
            'chat_url': chat_url
        })
        
        agent.contact_log = contact_log
        agent.contacted_at = timezone.now()
        agent.status = 'contacting'
        agent.save()
        
        # In a real application, you would send the email here
        # For now, we'll just log it
        print(f"Would send email to {agent.work_agreement.employee_email}:")
        print(message)
        print(f"\nChat URL: {chat_url}")
        
        return message
    except Exception as e:
        agent.status = 'failed'
        agent.save()
        raise


def generate_termination_message(agent):
    """Generate the final termination message"""
    client = get_openai_client()
    agreement = agent.work_agreement
    
    prompt = f"""
    Generate a final termination confirmation message for an employee.
    
    Employee Information:
    - Name: {agreement.employee_name}
    - Email: {agreement.employee_email}
    - Agreement Details: {agreement.extracted_info}
    - Previous Contact: {agent.contact_log[-1]['message'] if agent.contact_log else 'None'}
    
    Create a final termination message that:
    1. Confirms the termination
    2. Provides details about final pay, benefits, etc.
    3. Explains the next steps
    4. Maintains professionalism
    
    Keep it clear and comprehensive.
    """
    
    try:
        response = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[
                {"role": "system", "content": "You are a professional HR assistant. Write comprehensive termination confirmation messages."},
                {"role": "user", "content": prompt}
            ],
            temperature=0.7,
        )
        
        return response.choices[0].message.content
    except Exception as e:
        return f"Error generating termination message: {str(e)}"


def execute_termination(agent):
    """Execute the termination"""
    if agent.status != 'contacting':
        raise ValueError(f"Cannot execute termination. Agent status: {agent.status}")
    
    try:
        termination_message = generate_termination_message(agent)
        
        # Log the termination
        contact_log = agent.contact_log or []
        contact_log.append({
            'timestamp': timezone.now().isoformat(),
            'message': termination_message,
            'method': 'email',
            'recipient': agent.work_agreement.employee_email,
            'type': 'termination'
        })
        
        agent.termination_message = termination_message
        agent.contact_log = contact_log
        agent.terminated_at = timezone.now()
        agent.status = 'terminated'
        agent.save()
        
        # In a real application, you would send the email here
        print(f"Would send termination email to {agent.work_agreement.employee_email}:")
        print(termination_message)
        
        return termination_message
    except Exception as e:
        agent.status = 'failed'
        agent.save()
        raise


def get_chat_response(agent, user_message):
    """Get AI response to employee questions in the exit interview chat"""
    client = get_openai_client()
    agreement = agent.work_agreement
    
    # Get chat history
    chat_history = agent.chat_history or []
    
    # Build system prompt with context
    system_prompt = f"""You are a professional HR assistant conducting an exit interview. 
    
Employee Information:
- Name: {agreement.employee_name}
- Email: {agreement.employee_email}
- Agreement Details: {agreement.extracted_info}

You should:
1. Be empathetic and respectful
2. Answer questions about the termination professionally
3. Provide information about their work agreement, benefits, final pay, etc.
4. Be helpful in explaining the termination process
5. If asked why they were terminated, be diplomatic and refer to company policy or the terms of their agreement
6. Keep responses concise but informative

Remember: This is a sensitive situation. Be professional, clear, and respectful."""
    
    # Build messages for OpenAI
    messages = [{"role": "system", "content": system_prompt}]
    
    # Add chat history (last 10 messages to avoid token limits)
    for msg in chat_history[-10:]:
        messages.append({"role": msg.get("role", "user"), "content": msg.get("content", "")})
    
    # Add current user message
    messages.append({"role": "user", "content": user_message})
    
    try:
        response = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=messages,
            temperature=0.7,
        )
        
        ai_response = response.choices[0].message.content
        
        # Update chat history
        chat_history.append({
            "role": "user",
            "content": user_message,
            "timestamp": timezone.now().isoformat()
        })
        chat_history.append({
            "role": "assistant",
            "content": ai_response,
            "timestamp": timezone.now().isoformat()
        })
        
        agent.chat_history = chat_history
        agent.save()
        
        return ai_response
    except Exception as e:
        return f"I apologize, but I'm experiencing technical difficulties. Please try again later. Error: {str(e)}"

