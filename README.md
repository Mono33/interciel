# Interciel AI

**Comprendre, créer et agir avec l’intelligence artificielle.**

*[English version](README.en.md)*

Interciel AI est le projet d’entreprise de **Louis Mono**. Ce dépôt rassemble les premières applications de la plateforme : des outils pour comprendre ses droits, participer à la société et créer des conversations qui donnent une place centrale à la voix humaine.

Le développement avance par prototypes locaux, testables dans le navigateur. **Interciel Studio est la priorité actuelle.** Civic & Rights reste une branche à part entière, avec ses quatre entrées permanentes. Les autres branches de la vision seront intégrées progressivement.

## Les applications

| Espace | Ce qui existe aujourd’hui |
| --- | --- |
| **Interciel Studio** | Entretiens en français, enregistrement de la voix, questions préparées ou relances générées, transcription, relecture et export audio. |
| **Civic & Rights** | Connaître la loi, soulever une préoccupation, consulter les changements de loi et les consultations publiques. Première conversation avec sources centrée sur l’article 3 de la Constitution italienne. |

Ces applications sont des **prototypes locaux**, pas encore une plateforme publique de production. Les fonctions et les limites de chaque application sont détaillées dans leurs guides.

## Démarrer depuis le dépôt

L’environnement Python `.venv` existe sur la machine de développement actuelle. Les commandes suivantes l’utilisent directement, sans activation préalable. Un nouveau clone demande de préparer son environnement et les dépendances décrites dans les guides.

**Studio — entretiens et relecture :**

```sh
.venv/bin/python apps/studio/server.py --port 8092
```

Ouvrir [Interciel Studio](http://127.0.0.1:8092). Voir le [guide Studio](apps/studio/README.md) pour la voix, les modèles et les exports.

**Civic & Rights — dans un autre terminal :**

```sh
.venv/bin/python apps/civic/server.py --port 8089
```

Ouvrir [Civic & Rights](http://127.0.0.1:8089). Si ce port est occupé, utiliser `--port 8090`. Voir le [guide Civic](apps/civic/README.md).

Ces adresses sont accessibles sur cet ordinateur. La vue étroite du navigateur permet de tester la disposition mobile ; elle ne rend pas le serveur accessible depuis un téléphone distinct.

## Studio : de la prise à l’entretien

- **Questions préparées :** un parcours guidé sans génération de relances.
- **Relances locales :** Whisper pour transcrire, Ollama pour générer la question suivante et Piper pour la voix, lorsque les dépendances et modèles sont installés.
- **Relances OpenAI :** le modèle configuré produit les questions à partir des transcriptions sélectionnées. Une clé configurée ne garantit pas l’accès : le compte doit disposer du modèle et du crédit nécessaires. La transcription et la synthèse vocale sont des choix séparés.

Enregistrer une réponse la sauvegarde, sans l’approuver automatiquement. Dans l’atelier de relecture :

1. Écouter la prise puis cliquer sur **Approuver cette réponse audio**.
2. Transcrire ou corriger les mots réellement prononcés, puis **Valider la transcription**. Écrire « je valide » dans le texte n’active aucune validation.
3. Pour une fin coupée, utiliser **Enregistrer une suite**. Une note écrite reste distincte de la voix.
4. Télécharger les originaux ou la copie équilibrée, puis écouter le résultat.

Le nombre de questions appartient à chaque entretien : un essai de deux questions est distinct du pilote politique de six questions. Les prises originales sont conservées ; les approbations audio et les relectures du texte sont suivies séparément.

## Documentation

[Guide Interciel Studio](apps/studio/README.md) · [Guide Civic & Rights](apps/civic/README.md) · [Notes de développement](INTERCIEL.md) · [Licence](LICENSE) · [Crédits des voix et modèles](apps/studio/THIRD_PARTY.md)
