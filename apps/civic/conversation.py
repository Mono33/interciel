"""Bounded text conversation with server-owned evidence and citation validation."""
from providers import ChatError


def validate_messages(payload):
    if not isinstance(payload, dict) or set(payload) != {'messages', 'contentVersion'}:
        raise ChatError('invalid_request', 'Send only conversation messages and the content version.', 400)
    messages = payload['messages']
    if not isinstance(messages, list) or not 1 <= len(messages) <= 9 or len(messages) % 2 != 1:
        raise ChatError('invalid_request', 'This preview supports up to four previous conversation turns.', 400)
    total = 0
    for index, message in enumerate(messages):
        if not isinstance(message, dict) or set(message) != {'role', 'content'}:
            raise ChatError('invalid_request', 'Invalid conversation message.', 400)
        role = 'user' if index % 2 == 0 else 'assistant'
        text = message['content']
        if message['role'] != role or not isinstance(text, str) or not text.strip() or len(text) > (1500 if role == 'user' else 6000):
            raise ChatError('invalid_request', 'Keep questions under 1,500 characters and use a valid conversation sequence.', 400)
        total += len(text)
    if total > 18000:
        raise ChatError('invalid_request', 'The conversation is too long. Clear it and start a new question.', 400)
    return messages


def validate_answer(answer, evidence):
    if not isinstance(answer, dict) or set(answer) != {'status', 'paragraphs'} or answer['status'] not in {'answered', 'out_of_scope'}:
        raise ChatError('invalid_answer', 'The AI answer did not pass the response checks.')
    paragraphs = answer['paragraphs']
    if not isinstance(paragraphs, list) or len(paragraphs) > 3:
        raise ChatError('invalid_answer', 'The AI answer did not pass the response checks.')
    if answer['status'] == 'out_of_scope':
        return {'status': 'out_of_scope', 'paragraphs': [], 'citations': [],
                'message': 'This first AI collection explains Article 3 of the Italian Constitution. It cannot assess an incident, identify a remedy or deadline, or answer from laws outside this collection. You can ask about Article 3, explore the four destinations, or prepare your own concern draft.'}
    allowed = {entry['id']: entry for entry in evidence}
    cited = []
    if not paragraphs:
        raise ChatError('invalid_answer', 'The AI did not provide a supported answer.')
    for paragraph in paragraphs:
        if not isinstance(paragraph, dict) or set(paragraph) != {'text', 'citations'}:
            raise ChatError('invalid_answer', 'The AI answer did not pass the response checks.')
        refs = paragraph['citations']
        if (not isinstance(paragraph['text'], str) or not 1 <= len(paragraph['text'].strip()) <= 2000
                or not isinstance(refs, list) or not 1 <= len(refs) <= 2
                or any(not isinstance(ref, str) or ref not in allowed for ref in refs)):
            raise ChatError('invalid_citation', 'The AI answer could not be linked to the available source passages. No answer is being shown.')
        cited.extend(refs)
    return {'status': 'answered', 'paragraphs': paragraphs,
            'citations': [allowed[ref] for ref in dict.fromkeys(cited)], 'message': None}


class ConversationService:
    def __init__(self, registry, settings, provider):
        self.registry, self.settings, self.provider = registry, settings, provider

    def status(self):
        return {**self.settings.public(), 'contentVersion': self.registry.data['version'],
                'evidenceCount': len(self.registry.evidence()), 'scope': 'Article 3 of the Italian Constitution',
                'historyLimit': 4, 'storesConversations': False}

    def answer(self, payload):
        messages = validate_messages(payload)
        if payload['contentVersion'] != self.registry.data['version']:
            raise ChatError('content_changed', 'The source collection changed. Reload the page before asking again.', 409)
        evidence = self.registry.evidence()
        if not evidence:
            raise ChatError('no_current_sources', 'The source passages need rechecking before AI answers can resume.', 503)
        if self.provider is None or not self.settings.configured:
            raise ChatError('not_configured', 'AI is not configured. Set the server-side OpenAI key; collection search still works.', 503)
        result = validate_answer(self.provider.complete(messages, evidence), evidence)
        # Recheck before returning: stale/withdrawn evidence must not survive an in-flight answer.
        if {c['id'] for c in evidence} != {c['id'] for c in self.registry.evidence()}:
            raise ChatError('content_changed', 'Source eligibility changed while answering. Please reload.', 409)
        return {**result, 'provider': self.settings.provider, 'model': self.settings.model,
                'contentVersion': self.registry.data['version'], 'reviewStatus': 'ai_unreviewed'}
