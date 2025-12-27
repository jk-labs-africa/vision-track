"""
Vues pour l'inscription et la gestion des comptes
"""
from django.shortcuts import render, redirect
from django.contrib.auth import login, authenticate
from django.contrib.auth.models import User
from django.contrib import messages
from django.core.mail import send_mail
from django.template.loader import render_to_string
from django.conf import settings
from companies.models import Company
import logging

logger = logging.getLogger(__name__)


def register(request):
    """
    Page d'inscription pour les nouvelles entreprises
    """
    if request.method == 'POST':
        # Récupérer les données du formulaire
        company_name = request.POST.get('company_name')
        email = request.POST.get('email')
        password = request.POST.get('password')
        password_confirm = request.POST.get('password_confirm')
        first_name = request.POST.get('first_name')
        last_name = request.POST.get('last_name')
        phone = request.POST.get('phone', '')
        
        # Validations
        if not all([company_name, email, password, password_confirm, first_name, last_name]):
            messages.error(request, 'Tous les champs obligatoires doivent être remplis.')
            return render(request, 'accounts/register.html')
        
        if password != password_confirm:
            messages.error(request, 'Les mots de passe ne correspondent pas.')
            return render(request, 'accounts/register.html')
        
        if len(password) < 8:
            messages.error(request, 'Le mot de passe doit contenir au moins 8 caractères.')
            return render(request, 'accounts/register.html')
        
        if User.objects.filter(email=email).exists():
            messages.error(request, 'Cette adresse email est déjà utilisée.')
            return render(request, 'accounts/register.html')
        
        try:
            # Créer l'utilisateur
            user = User.objects.create_user(
                username=email,  # Utiliser l'email comme username
                email=email,
                password=password,
                first_name=first_name,
                last_name=last_name
            )
            
            # Créer l'entreprise
            company = Company.objects.create(
                name=company_name,
                owner=user,
                subscription_status='FREE',
                max_employees=10,
                is_active=True
            )
            
            logger.info(f"✅ Nouvelle entreprise créée: {company_name} (API Key: {company.api_key})")
            
            # Envoyer l'email de bienvenue
            try:
                send_welcome_email(user, company)
            except Exception as e:
                logger.error(f"❌ Erreur envoi email: {e}")
                # Ne pas bloquer l'inscription si l'email échoue
            
            # Connecter automatiquement l'utilisateur
            login(request, user)
            
            messages.success(
                request, 
                f'🎉 Bienvenue chez VisionTrack ! Votre clé API : {company.api_key}'
            )
            
            return redirect('dashboard:home')
        
        except Exception as e:
            logger.error(f"❌ Erreur lors de l'inscription: {e}")
            messages.error(request, 'Une erreur est survenue. Veuillez réessayer.')
            return render(request, 'accounts/register.html')
    
    # GET request
    return render(request, 'accounts/register.html')


def send_welcome_email(user, company):
    """
    Envoie l'email de bienvenue avec la clé API
    """
    subject = f'Bienvenue chez VisionTrack - {company.name}'
    
    context = {
        'user': user,
        'company': company,
        'api_key': company.api_key,
        'dashboard_url': f"{settings.SITE_URL}/dashboard/",
        'docs_url': f"{settings.SITE_URL}/docs/",
    }
    
    # Email HTML
    html_message = render_to_string('emails/welcome.html', context)
    
    # Email texte (fallback)
    text_message = f"""
Bonjour {user.first_name},

Bienvenue chez VisionTrack !

Votre entreprise "{company.name}" a été créée avec succès.

📋 Informations de connexion :
- Email : {user.email}
- Dashboard : {settings.SITE_URL}/dashboard/

🔑 Votre clé API :
{company.api_key}

⚠️ IMPORTANT : Conservez cette clé en lieu sûr, elle est nécessaire pour connecter vos agents locaux.

📥 Installation de l'agent local :
1. Téléchargez l'agent : {settings.SITE_URL}/download/agent/
2. Configurez avec votre clé API
3. Suivez le guide : {settings.SITE_URL}/docs/setup-agent/

📚 Documentation :
- Guide de démarrage : {settings.SITE_URL}/docs/quickstart/
- API Documentation : {settings.SITE_URL}/docs/api/
- Support : support@visiontrack.com

Besoin d'aide ? Notre équipe est là pour vous accompagner !

Cordialement,
L'équipe VisionTrack
    """
    
    send_mail(
        subject=subject,
        message=text_message,
        from_email=settings.DEFAULT_FROM_EMAIL,
        recipient_list=[user.email],
        html_message=html_message,
        fail_silently=False,
    )
    
    logger.info(f"📧 Email de bienvenue envoyé à {user.email}")


def login_view(request):
    """
    Page de connexion (déjà gérée par dashboard/login.html)
    Redirige vers le dashboard login
    """
    return redirect('dashboard:login')
