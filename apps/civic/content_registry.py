"""Versioned content and deterministic evidence eligibility. No network or LLM imports."""
from copy import deepcopy
from datetime import date
import hashlib
import json
from pathlib import Path
from urllib.parse import urlsplit

REGISTRY_PATH = Path(__file__).parent / 'content' / 'registry.json'
OFFICIAL_HOSTS = {'www.senato.it', 'www.gazzettaufficiale.it', 'unar.pcm.gov.it',
                  'have-your-say.ec.europa.eu', 'www.consultazione.gov.it', 'www.esteri.it'}


def validate_registry(data):
    if data.get('schemaVersion') != 1 or not data.get('version') or data.get('jurisdiction') != 'IT':
        raise ValueError('Unsupported content release')
    sources = data['sources']
    for source in sources.values():
        url = urlsplit(source['url'])
        if url.scheme != 'https' or url.hostname not in OFFICIAL_HOSTS or url.username or url.password:
            raise ValueError('Non-allowlisted source URL')
        if source['status'] not in {'active', 'withdrawn'} or source['reviewStatus'] not in {'pending', 'reviewed'}:
            raise ValueError('Invalid source state')
        for name in ['checkedAt', 'reviewDue']:
            date.fromisoformat(source[name])
        if source['reviewStatus'] == 'reviewed' and not (source.get('reviewer') and source.get('reviewedAt')):
            raise ValueError('Reviewed content needs named reviewer and date')
    ids = set()
    for chunk in data['chunks']:
        if chunk['id'] in ids or chunk['sourceId'] not in sources:
            raise ValueError('Duplicate or dangling evidence ID')
        ids.add(chunk['id'])
        date.fromisoformat(chunk['effectiveFrom'])
        if chunk['effectiveTo']: date.fromisoformat(chunk['effectiveTo'])
        if chunk['status'] not in {'active', 'withdrawn'}: raise ValueError('Invalid passage state')
        if hashlib.sha256(chunk['text'].encode()).hexdigest() != chunk['sha256']:
            raise ValueError('Evidence text hash mismatch')
        if chunk['aiUse'] not in {'primary_text', 'disabled'} or chunk['kind'] != 'primary_text':
            raise ValueError('Unsupported evidence type')
    entries = [*data['articles'].values(), *data['changes'], *data['concernRoutes'].values(), *data['directories']]
    for item in entries:
        if not item['version'] or any(s not in sources for s in item['sourceIds']):
            raise ValueError('Invalid entry provenance')
        if item['aiUse'] != 'disabled':
            raise ValueError('Editorial text is not AI evidence in this milestone')
    for item in data['articles'].values():
        if any(i not in ids for i in item['originalChunkIds']):
            raise ValueError('Unknown article paragraph')
    return data


class ContentRegistry:
    def __init__(self, path=REGISTRY_PATH, data=None):
        self.data = validate_registry(deepcopy(data) if data is not None else json.loads(Path(path).read_text()))

    def evidence(self, today=None):
        today = today or date.today()
        result = []
        for chunk in self.data['chunks']:
            source = self.data['sources'][chunk['sourceId']]
            if (chunk['status'] != 'active' or chunk['aiUse'] != 'primary_text'
                    or source['status'] != 'active' or source['sourceCheckStatus'] != 'text_verified'
                    or not date.fromisoformat(source['checkedAt']) <= today <= date.fromisoformat(source['reviewDue'])
                    or today < date.fromisoformat(chunk['effectiveFrom'])
                    or (chunk['effectiveTo'] and today > date.fromisoformat(chunk['effectiveTo']))):
                continue
            result.append({**chunk, 'title': source['title'], 'url': source['url'],
                           'checkedAt': source['checkedAt'], 'reviewDue': source['reviewDue'],
                           'jurisdiction': source['jurisdiction'], 'sourceVersion': source['version']})
        return result

    def public(self):
        result = deepcopy(self.data)
        eligible = {c['id'] for c in self.evidence()}
        for chunk in result['chunks']:
            chunk['eligibleForAI'] = chunk['id'] in eligible
        return result


if __name__ == '__main__':
    registry = ContentRegistry()
    print(f"Content {registry.data['version']}: {len(registry.data['sources'])} sources; "
          f"{len(registry.evidence())} currently eligible primary-text passages.")
