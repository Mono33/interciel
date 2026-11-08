"""Explicit Civic-only configuration. Never reads inherited Jarvis credentials."""
from dataclasses import dataclass, field
import os
from pathlib import Path
import re

ENV_PATH = Path(__file__).parent / '.env'
ALLOWED = {'OPENAI_API_KEY', 'CIVIC_PROVIDER', 'CIVIC_MODEL', 'CIVIC_REASONING'}


@dataclass(frozen=True)
class Settings:
    api_key: str = field(default='', repr=False)
    provider: str = 'openai'
    model: str = 'gpt-6.1-sol'
    reasoning: str = 'low'

    @property
    def configured(self):
        return self.provider == 'openai' and bool(self.api_key)

    def public(self):
        return {'provider': self.provider, 'model': self.model, 'configured': self.configured,
                'reason': None if self.configured else 'missing_key' if self.provider == 'openai' else 'adapter_unavailable'}


def load_settings(path=ENV_PATH, environ=None):
    values = {}
    if Path(path).is_file():
        for line in Path(path).read_text().splitlines():
            if not line.strip() or line.lstrip().startswith('#'):
                continue
            key, sep, value = line.partition('=')
            if sep and key.strip() in ALLOWED:
                values[key.strip()] = value.strip().strip('"\'')
    env = os.environ if environ is None else environ
    values.update({key: env[key] for key in ALLOWED if key in env})
    config = Settings(api_key=values.get('OPENAI_API_KEY', ''), provider=values.get('CIVIC_PROVIDER', 'openai'),
                      model=values.get('CIVIC_MODEL', 'gpt-6.1-sol'), reasoning=values.get('CIVIC_REASONING', 'low'))
    if not re.fullmatch(r'[a-zA-Z0-9._:-]{1,100}', config.model):
        raise ValueError('Invalid CIVIC_MODEL')
    if config.provider not in {'openai', 'anthropic', 'ollama'}:
        raise ValueError('Invalid CIVIC_PROVIDER')
    if config.reasoning not in {'low', 'medium', 'high', 'xhigh', 'max'}:
        raise ValueError('Invalid CIVIC_REASONING')
    if '\n' in config.api_key or '\r' in config.api_key:
        raise ValueError('Invalid key format')
    return config
