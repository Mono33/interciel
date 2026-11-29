"""Interactive secret setup. Does not contact a provider or expose keys in shell history."""
import os
import sys
from getpass import getpass
from pathlib import Path

if __name__ == '__main__':
    target = Path(__file__).parent / '.env'
    if target.exists():
        sys.exit('Le fichier Studio .env existe déjà. Modifiez-le localement; rien n’a été remplacé.')
    if not sys.stdin.isatty():
        sys.exit('Exécutez ce script dans votre terminal interactif.')
    key = getpass('Clé OpenAI (masquée, vide pour le mode guidé local) : ').strip()
    if any(c.isspace() for c in key):
        sys.exit('Format de clé invalide; rien enregistré.')
    model = input('Modèle [gpt-6.1-sol] (ou gpt-6-astra) : ').strip() or 'gpt-6.1-sol'
    if model not in {'gpt-6.1-sol', 'gpt-6-astra'}:
        sys.exit('Choisissez un des deux modèles proposés.')
    with os.fdopen(os.open(target, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), 'w') as output:
        output.write(f'OPENAI_API_KEY={key}\nSTUDIO_MODEL={model}\nSTUDIO_STT_MODEL=gpt-transcribe\nSTUDIO_VOICE=piper\nSTUDIO_MAC_VOICE=Thomas\n')
    print('Configuration Studio enregistrée dans .env (ignoré par Git). Redémarrez le serveur. Aucun appel API effectué.')
