"""
Authentification par API Key pour l'agent local
"""
from rest_framework.authentication import BaseAuthentication
from rest_framework.exceptions import AuthenticationFailed
from cloud_portal.companies.models import Company


class ApiKeyAuthentication(BaseAuthentication):
    """
    Authentification basée sur l'API Key de la Company
    
    Header attendu: Authorization: ApiKey VT_xxxxxxxxxxxx
    """
    keyword = 'ApiKey'
    
    def authenticate(self, request):
        """
        Valide l'API Key et retourne (user, auth)
        """
        auth_header = request.META.get('HTTP_AUTHORIZATION', '')
        
        if not auth_header:
            return None
        
        try:
            keyword, api_key = auth_header.split()
        except ValueError:
            raise AuthenticationFailed('Invalid authorization header format')
        
        if keyword != self.keyword:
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
    
    def authenticate_header(self, request):
        """
        Retourne le challenge pour WWW-Authenticate
        """
        return self.keyword
