"""Rate limiting básico (slowapi) para proteger endpoints sensíveis contra brute-force."""
from slowapi import Limiter
from slowapi.util import get_remote_address

limiter = Limiter(key_func=get_remote_address)
