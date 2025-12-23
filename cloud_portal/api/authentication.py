"""
Authentification par API Key pour l'agent local
"""
from rest_framework.authentication import BaseAuthentication
from rest_framework.exceptions import AuthenticationFailed
from companies.models import Company


class ApiKeyAuthentication(BaseAuthentication):
    """
    Authentification basée sur l'API Key de la Company
    
    Header attendu: X-API-Key: VT_xxxxxxxxxxxx
    """
    
    def authenticate(self, request):
        """
        Valide l'API Key et retourne (user, company)
        """
        api_key = request.META.get('HTTP_X_API_KEY', '')
        
        if not api_key:
            return None
        
        return self.authenticate_credentials(api_key)
    
    def authenticate_credentials(self, api_key):
        """
        Vérifie que l'API Key correspond à une Company active
        """
        try:
            company = Company.objects.select_related('owner').get(
                api_key=api_key,
                is_active=True
            )
        except Company.DoesNotExist:
            raise AuthenticationFailed('Invalid API key or company inactive')
        
        # Retourne (user, company) pour utilisation dans les vues
        return (company.owner, company)
