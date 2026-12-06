# re-sandbox : toutes les commandes

[← Retour au README](../README.md)

`re-sandbox` pilote la sandbox d'analyse (VM 210 sur le pve, Debian + XFCE, réseau isolé `vmbr2`).
Depuis le portable, tout passe par SSH en rebond par le pve : la VM ne voit jamais le réseau local.

**Avant toute commande** : Tailscale actif et clé chargée dans l'agent (`ssh-add ~/.ssh/id_ed25519_arch`).
Les commandes qui en ont besoin démarrent la VM toutes seules.

## Résumé

| Commande | Ce qu'elle fait |
|---|---|
| `re-sandbox help` | Affiche l'aide (aussi `-h`, `--help`, ou sans argument) |
| `re-sandbox status` | État de la VM, du VPN, d'Internet, du garde-fou et des snapshots |
| `re-sandbox start` | Démarre la VM et attend qu'elle réponde en SSH |
| `re-sandbox stop` | Arrête proprement la VM (arrêt forcé au bout de 60 s) |
| `re-sandbox send <fichiers…>` | Envoie des fichiers ou dossiers dans `~/samples` de la VM |
| `re-sandbox get <chemin> [dossier]` | Rapatrie un fichier ou dossier de la VM sur le portable |
| `re-sandbox ssh` | Ouvre un terminal dans la VM |
| `re-sandbox gui [-c]` | Ouvre le bureau de la VM en RDP (`-c` = presse-papiers partagé) |
| `re-sandbox console` | Ouvre le bureau par la console Proxmox (noVNC), le plus sûr pour lancer un malware |
| `re-sandbox net on\|off\|status` | Active, coupe ou affiche l'accès Internet de la VM |
| `re-sandbox verif` | Rejoue les tests d'isolation, contrôlés par les compteurs du pve |
| `re-sandbox reset` | Revient au snapshot « propre » (efface tout dans la VM) |
| `re-sandbox snapshot` | Fait de l'état actuel le nouveau snapshot « propre » |
| `re-sandbox ida [x.run lic.hexlic]` | Installe IDA Free dans la VM |

## Détail

### `status`
```
re-sandbox status
```
Affiche : état de la VM (`running` / `stopped`), VPN Cloudflare WARP (dernière poignée de main), Internet on/off, paquets bloqués par le pare-feu, garde-fou actif ou non, liste des snapshots.

### `start` / `stop`
```
re-sandbox start
re-sandbox stop
```
Le démarrage est **refusé par le pve** si l'isolation n'est pas en place (pare-feu absent, carte réseau hors `vmbr2`, garde-fou arrêté…).
Un arrêt ou un redémarrage **ne remet pas** l'état propre : pour ça, c'est `reset`.

### `send`
```
re-sandbox send malware.zip
re-sandbox send echantillon.bin notes.txt dossier/
```
- Arrive dans `~/samples/` de la VM.
- Les liens symboliques sont refusés (scp enverrait leur cible, par exemple une clé de `~/.ssh`). Pour un dossier qui en contient : envoie une archive.

### `get`
```
re-sandbox get samples/rapport.txt
re-sandbox get samples/extraits ~/Documents/analyse
```
- Dossier par défaut : `~/Téléchargements/re-sandbox`.
- 2 Gio maximum (sinon compresse dans la VM d'abord).
- Les bits d'exécution sont retirés à l'arrivée. **N'exécute jamais sur le portable ce qui sort de la sandbox.**

### `ssh`
```
re-sandbox ssh
```
Terminal dans la VM (utilisateur `re`).

### `gui`
```
re-sandbox gui        # presse-papiers coupé
re-sandbox gui -c     # presse-papiers partagé
```
Bureau XFCE en 1600×900, clavier AZERTY, par un tunnel SSH local (127.0.0.1:13389). Le mot de passe est lu dans le fichier d'identifiants, il n'apparaît jamais dans la liste des processus.
Un seul bureau à la fois. Fermer la fenêtre ferme le tunnel.
Laisse le presse-papiers coupé quand un échantillon tourne.

### `console`
```
re-sandbox console
```
Ouvre la console Proxmox dans le navigateur (connexion `root@pam` + TOTP, puis login `re`).
Seuls des pixels transitent : aucun canal RDP entre la VM et le portable. **À utiliser pour exécuter un malware.**

### `net`
```
re-sandbox net status
re-sandbox net off    # coupe Internet
re-sandbox net on     # rétablit Internet
```
Internet sort toujours par le VPN WARP (jamais par l'IP de la box). Le LAN, le pve, le tailnet et le lab restent **toujours** bloqués, que `net` soit sur `on` ou sur `off`.

### `verif`
```
re-sandbox verif
```
Depuis la VM : box, pve, pve2, Nextcloud, PBS, DC01 du lab et MagicDNS doivent être bloqués, et l'IPv6 ne doit répondre nulle part. Si Internet est actif, `verif` contrôle aussi la sortie par WARP, le blocage de l'usurpation d'IP et le masquage de l'IP de chez toi.
Ensuite, contrôle indépendant : les compteurs du pare-feu du pve doivent avoir bougé (une VM compromise pourrait afficher de faux ✔, pas faire monter ces compteurs).
Dernière ligne : `Isolation OK`, ou `Isolation à vérifier` avec le détail au-dessus.

### `reset`
```
re-sandbox reset
```
Demande une confirmation, puis restaure le snapshot « propre » et relance la VM.
**Tout ce qui est dans la VM est effacé** : samples, notes, bases IDA et Ghidra. Récupère d'abord ce que tu veux garder avec `get`.

### `snapshot`
```
re-sandbox snapshot
```
Demande une confirmation, arrête la VM et remplace « propre » par l'état actuel (l'ancien n'est supprimé qu'une fois le nouveau enregistré).
**Jamais après avoir lancé un malware** : l'état infecté deviendrait ton état propre. À faire seulement après une installation d'outil sur une VM saine.

### `ida`
```
re-sandbox ida                                   # cherche ida*.run et *.hexlic dans ~/Downloads et ~/Téléchargements
re-sandbox ida ~/Downloads/ida-free.run ~/Downloads/ida.hexlic
```
Installe IDA Free dans `/opt/ida`, avec l'entrée de menu (Développement) et la commande `ida`. Ensuite : `re-sandbox snapshot` pour le garder après un reset.

## Analyser un malware, dans l'ordre

1. `re-sandbox status` : VM et garde-fou OK.
2. `re-sandbox net off` si l'échantillon n'a pas besoin d'Internet.
3. `re-sandbox send echantillon.zip`
4. `re-sandbox console` puis extraction et exécution dans la VM.
5. `re-sandbox get samples/mes-notes.txt` (texte uniquement).
6. `re-sandbox reset`
7. `re-sandbox net on` si tu l'avais coupé.

## Messages d'erreur courants

| Message | Que faire |
|---|---|
| `Clé du pve absente de l'agent SSH` | `ssh-add ~/.ssh/id_ed25519_arch` |
| `pve injoignable` | Vérifier Tailscale, tester `ssh pve-ts` |
| `Démarrage refusé` | L'isolation n'est pas en place : sur le pve, `systemctl status re-sandbox-net` et `journalctl -t re-sandbox-hook` |
| `La clé SSH de la VM a changé` | Normal seulement si la VM a été recréée : `ssh-keygen -R 10.99.0.10` |
| `Un bureau re-sandbox est déjà ouvert` | Fermer l'autre fenêtre `gui` |
| `Confirmation interactive requise` | Lancer `reset` / `snapshot` dans un vrai terminal |
