"""Browser display profiles; canonical data and API routes remain shared."""
from urllib.parse import urlsplit

PROFILES = {
    'iphone': {'preview_max': 1024, 'page_max': 1408},
    'mac': {'preview_max': 1800, 'page_max': 1800},
}


class Display:
    def __init__(self, external_origin=''):
        self.external_host = urlsplit(external_origin).netloc

    def resolve(self, profile=None):
        if profile is None:
            from connexion import request
            profile = ('iphone' if self.external_host and
                       request.headers.get('Host') == self.external_host else 'mac')
        if profile not in PROFILES:
            raise ValueError('Neznámý profil zobrazení.')
        return profile
