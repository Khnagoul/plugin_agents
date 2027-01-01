import argparse
import os
import sys
import threading

from mistral_client import MistralAPIError, MistralClient
from monitor import collect_rows, render_text

REFRESH_SECONDS = 10

COLUMNS = (
    ("name", "Agent", 180),
    ("task", "Tâche en cours", 220),
    ("last_message", "Dernier message", 320),
    ("duration", "Durée", 90),
    ("status", "Statut", 80),
    ("updated", "Mise à jour", 90),
)


def run_once(client):
    rows = collect_rows(client)
    return rows


def main(argv=None):
    parser = argparse.ArgumentParser(description="Moniteur d'agents Mistral en fenêtre locale")
    parser.add_argument("--headless", action="store_true", help="affiche le tableau en console sans fenêtre")
    parser.add_argument("--once", action="store_true", help="un seul rafraîchissement puis quitter")
    parser.add_argument("--check", action="store_true", help="teste juste la clé API et quitte")
    parser.add_argument("--refresh", type=int, default=REFRESH_SECONDS, help="intervalle de rafraîchissement en secondes")
    args = parser.parse_args(argv)

    client = MistralClient()

    if args.check:
        if not client.api_key:
            print("ECHEC: MISTRAL_API_KEY est vide dans l'environnement.")
            print("  Lance d'abord:  $env:MISTRAL_API_KEY = \"ta-cle\"   (PowerShell)")
            return 1
        try:
            client.check_key()
            print("CLE OK: l'API Mistral repond (GET /v1/models).")
            return 0
        except MistralAPIError as exc:
            print("ECHEC: %s" % exc)
            return 1

    if args.headless:
        try:
            rows = run_once(client)
        except MistralAPIError as exc:
            print("Erreur API: %s" % exc)
            return 1
        print(render_text(rows))
        return 0

    lock_path = os.path.join(os.path.expanduser("~"), ".agent-monitor.lock")
    if os.path.exists(lock_path):
        try:
            with open(lock_path) as handle:
                pid = int(handle.read().strip())
            os.kill(pid, 0)
            print("Une fenêtre du moniteur est déjà ouverte (pid %d)." % pid)
            return 0
        except (ValueError, ProcessLookupError, PermissionError, OSError):
            pass
    with open(lock_path, "w") as handle:
        handle.write(str(os.getpid()))

    import tkinter as tk
    from tkinter import ttk

    root = tk.Tk()
    root.title("Moniteur d'agents Mistral")
    root.geometry("1000x420")

    status_var = tk.StringVar(value="chargement…")
    tree = ttk.Treeview(root, columns=[c[0] for c in COLUMNS], show="headings")
    for key, label, width in COLUMNS:
        tree.heading(key, text=label)
        tree.column(key, width=width, anchor="w")
    tree.pack(fill="both", expand=True)
    ttk.Label(root, textvariable=status_var, anchor="w").pack(fill="x")

    def refresh():
        def worker():
            try:
                rows = run_once(client)
                error = None
            except MistralAPIError as exc:
                rows = []
                error = str(exc)

            def apply():
                tree.delete(*tree.get_children())
                for row in rows:
                    tree.insert(
                        "",
                        "end",
                        values=(row.name, row.task, row.last_message, row.duration, row.status, row.updated),
                    )
                if error:
                    status_var.set("Erreur API: %s" % error)
                else:
                    from datetime import datetime

                    status_var.set("%d agent(s) — rafraîchi à %s" % (len(rows), datetime.now().strftime("%H:%M:%S")))

            root.after(0, apply)
            if not args.once:
                root.after(max(2, args.refresh) * 1000, refresh)

        threading.Thread(target=worker, daemon=True).start()

    refresh()
    if args.once:
        root.after(1500, root.destroy)
    root.mainloop()
    try:
        os.remove(lock_path)
    except OSError:
        pass
    return 0


if __name__ == "__main__":
    sys.exit(main())
