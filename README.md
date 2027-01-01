# Moniteur d'agents Mistral

Fenêtre desktop (Tkinter) qui affiche en temps réel tes agents Mistral :
tâche en cours (conversation), dernier message, durée, statut, heure de mise à jour.

## Prérequis

- Python 3.11+ (Tkinter est inclus avec Python sur Windows/macOS ; sur Linux : `sudo apt install python3-tk`)
- Une clé API Mistral : `export MISTRAL_API_KEY="..."`

## Lancement

```bash
python3 main.py
```

Options :

- `--refresh 30` : intervalle de rafraîchissement en secondes (défaut 10)
- `--headless --once` : affiche le tableau en console sans fenêtre (utile pour tester)

## Données affichées

Source : API publique `https://api.mistral.ai/v1`

- `GET /v1/agents` (ou `/v1/agents/pages`) : liste des agents
- `GET /v1/conversations` : conversations récentes par agent
- `GET /v1/conversations/{id}/messages` : dernier message, `created_at` / `completed_at` → durée

## Test sans clé API

```bash
python3 test_headless.py
```
