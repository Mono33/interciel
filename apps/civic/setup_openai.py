"""Run interactively to configure Civic without putting a key in chat or shell history."""
from getpass import getpass
import os
from pathlib import Path
import sys


def main():
    target = Path(__file__).parent / '.env'
    if target.exists():
        print('Civic .env already exists; edit it locally or use environment variables. Nothing overwritten.')
        return 1
    if not sys.stdin.isatty():
        print('Run this setup in your own interactive terminal.')
        return 1
    key = getpass('OpenAI API key (hidden): ').strip()
    if not key or any(c.isspace() for c in key):
        print('No valid key entered. Nothing saved.')
        return 1
    model = input('Model [gpt-6.1-sol] (or gpt-6-astra): ').strip() or 'gpt-6.1-sol'
    if model not in {'gpt-6.1-sol', 'gpt-6-astra'}:
        print('Choose one of the two supported setup choices. Nothing saved.')
        return 1
    fd = os.open(target, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    with os.fdopen(fd, 'w') as output:
        output.write(f'OPENAI_API_KEY={key}\nCIVIC_PROVIDER=openai\nCIVIC_MODEL={model}\nCIVIC_REASONING=low\n')
    print('Saved to the ignored Civic .env file. Restart the Civic server to apply it. No API request was made.')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
