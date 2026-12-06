# re-sandbox

**Une sandbox d'analyse de malware sur Proxmox, coupée du réseau local, pilotée par une seule commande.**

Une VM Debian avec les outils de reverse (Ghidra, IDA Free, Cutter, pwndbg…) que j'utilise pour ouvrir et exécuter des fichiers suspects sans risque pour le reste de mon homelab. La VM n'a accès qu'à Internet, et seulement via un VPN. Le LAN, l'hôte Proxmox et mon tailnet lui sont invisibles. Si une seule couche d'isolation saute, la VM est arrêtée.

![re-sandbox verif : tous les tests d'isolation passent](captures/07-verif-isolation.png)

## Architecture

```mermaid
flowchart LR
    PC["Portable<br/>commande re-sandbox"]
    subgraph PVE["Hôte Proxmox"]
        FW["Pare-feu nftables<br/>+ hookscript + garde-fou"]
        VPN["Tunnel WireGuard<br/>Cloudflare WARP"]
    end
    VM["VM re-sandbox<br/>Debian 13 + XFCE<br/>outils de reverse"]
    NET(("Internet"))
    LAN["LAN · hôte Proxmox<br/>tailnet · lab AD"]

    PC -- "SSH par Tailscale<br/>(rebond, tunnel RDP)" --> PVE
    PVE -. "SSH / RDP / console" .-> VM
    VM -- "pont vmbr2<br/>sans port physique" --> FW
    FW -- "Internet seulement" --> VPN --> NET
    FW -. "toujours bloqué" .-x LAN
```

![La VM 210 dans Proxmox](captures/01-vm210-resume.png)

## Points clés

- **Réseau isolé** : la VM est seule sur un pont sans carte physique. Le pare-feu (nftables) ne laisse passer que l'Internet public. Tout est bloqué vers le LAN, l'hôte, le tailnet et le lab, ainsi que l'IPv6, l'usurpation d'IP ou de MAC et le SMTP. Les connexions sont plafonnées.
- **Fail-closed** : un hookscript Proxmox refuse de démarrer la VM si une règle manque, si la carte réseau n'est pas sur le bon pont, ou si un passthrough USB/PCI ou un partage de dossier est ajouté.
- **Garde-fou** : un service sur l'hôte revérifie l'isolation toutes les 5 secondes et coupe la VM au moindre écart.
- **Sortie par VPN avec coupe-circuit** : Internet passe par Cloudflare WARP. Si le tunnel tombe, plus d'Internet du tout, sans repli vers la box. L'IP de chez moi n'apparaît jamais.
- **Vérification qui ne se fie pas à la VM** : `re-sandbox verif` lance les tests depuis la VM, puis contrôle que les compteurs du pare-feu de l'hôte ont bien bougé. Une VM compromise pourrait afficher de faux ✔, pas faire monter ces compteurs.
- **Retour à zéro en une commande** : `re-sandbox reset` restaure le snapshot « propre ».

## Utilisation

```bash
re-sandbox status                 # VM, VPN, Internet, garde-fou, snapshots
re-sandbox net off                # si l'échantillon n'a pas besoin d'Internet
re-sandbox send echantillon.zip   # arrive dans ~/samples de la VM
re-sandbox console                # bureau par la console Proxmox pour l'exécuter
re-sandbox get samples/notes.txt  # récupérer ses notes (texte uniquement)
re-sandbox reset                  # retour à l'état propre
```

Les 14 commandes, leurs options et les erreurs courantes : **[docs/COMMANDES.md](docs/COMMANDES.md)**.

## Outils dans la VM

Ghidra 12 · IDA Free 9 · Cutter · radare2 · pwndbg · Detect It Easy · ImHex · jadx · pycdc · tshark

## Côté Proxmox

| | |
|---|---|
| ![Matériel de la VM 210](captures/02-vm210-materiel.png) | ![Options de la VM 210](captures/03-vm210-options.png) |
| Matériel : une seule carte réseau, sur `vmbr2`. Le pare-feu Proxmox est désactivé exprès : l'isolation passe par une table nftables dédiée, et le hookscript refuse `firewall=1` | Options : le hookscript `re-sandbox-hook.sh` vérifie l'isolation avant chaque démarrage |
| ![Ponts réseau de l'hôte](captures/04-pve-reseau-vmbr2.png) | ![Snapshot propre](captures/05-vm210-snapshot.png) |
| Ponts de l'hôte : `vmbr2` réservé à la sandbox, sans port physique | Snapshot « propre », restauré par `re-sandbox reset` |

## Captures

| | |
|---|---|
| ![Bureau XFCE et menu des outils](captures/11-bureau.png) | ![Ghidra : fonction décompilée](captures/12-ghidra.png) |
| Bureau XFCE, menu Développement | Ghidra : `verifier()` décompilée (XOR 0x5a) |
| ![pwndbg arrêté dans la fonction](captures/14-pwndbg.png) | ![Graphe de la fonction dans Cutter](captures/15-cutter.png) |
| pwndbg arrêté dans `verifier` | Graphe de `verifier` dans Cutter |
| ![Le garde-fou coupe la VM](captures/10-garde-fou.png) | ![Coupe-circuit du VPN](captures/21-vpn-coupe-circuit.png) |
| Faille simulée : la VM est coupée, puis son démarrage est refusé | VPN coupé : plus d'Internet, aucun repli vers la box |

Le binaire analysé dans les captures est un crackme écrit pour l'occasion.

## Limites

- VM Linux uniquement pour l'instant (une VM Windows type FLARE-VM suivrait le même schéma réseau).
- Avec `net on`, l'échantillon peut joindre Internet (via le VPN) : couper avec `net off` quand ce n'est pas nécessaire.
- Le bureau RDP ouvre un canal plus riche que la console : pour exécuter un échantillon, utiliser `re-sandbox console`.
- pycdc ne décompile pas encore le bytecode Python 3.13.

---
Projet perso de homelab · Makarin0
