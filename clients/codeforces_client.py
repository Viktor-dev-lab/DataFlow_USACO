import time
import hashlib
import random
import string
import requests
from config.settings import config

class CodeforcesClient:
    def __init__(self):
        self.api_key = config.CF_API_KEY
        self.api_secret = config.CF_API_SECRET
        self.base_url = "https://codeforces.com/api/"

    def _generate_api_sig(self, method_name, params):
        rand = ''.join(random.choices(string.ascii_lowercase + string.digits, k=6))
        
        params['apiKey'] = self.api_key
        params['time'] = int(time.time())
        
        sorted_params = sorted([(str(k), str(v)) for k, v in params.items()])
        query_string = '&'.join([f"{k}={v}" for k, v in sorted_params])
        
        base_string = f"{rand}/{method_name}?{query_string}#{self.api_secret}"
        hash_hex = hashlib.sha512(base_string.encode('utf-8')).hexdigest()
        
        return f"{rand}{hash_hex}"

    def get(self, method_name, params=None):
        if params is None:
            params = {}
            
        request_params = params.copy()
        request_params['apiSig'] = self._generate_api_sig(method_name, request_params)
        url = f"{self.base_url}{method_name}"
        
        try:
            response = requests.get(url, params=request_params, timeout=30)
            response.raise_for_status()
            return response.json()
        except requests.exceptions.RequestException as e:
            print(f"[Client Error] Codeforces API: {e}")
            return None
        
        
        