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

## Lancer automatiquement à chaque démarrage de Vibe

Vibe exécute des hooks déclarés dans `~/.vibe/hooks.toml`. Un hook `session_start`
lance le moniteur en arrière-plan à chaque nouvelle session Vibe (CLI ou Desktop) :

```bash
./install_vibe_hook.sh
```

Le script ajoute dans `~/.vibe/hooks.toml` :

```toml
[[hooks]]
name = "agent-monitor"
type = "session_start"
match = "startup"
command = "python3 /chemin/vers/plugin_agents/main.py"
```

La clé API est lue depuis `MISTRAL_API_KEY` ; mets-la dans `~/.vibe/.env`
(Vibe la charge au démarrage et la rend disponible aux hooks) :

```bash
echo 'MISTRAL_API_KEY=ta-cle' >> ~/.vibe/.env
```

Puis relance Vibe (ou `/clear`) : la fenêtre du moniteur s'ouvre à chaque session.
Une garde anti-doublon empêche d'ouvrir deux fenêtres.
