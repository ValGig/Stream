# Stream

Cette application se divise en trois fenêtres: Radio, recherche et Playlists

## Radio
Cette partie de l'application permet de lire des flux radio contenus dans le fichier Playlists/Radios.xcsf. Pour ajouter un flux il suffit d'ajouter un flux dans le fichier Rdaios.xcsf.

## Recherche
Cette fenêtre permet de rechercher un titre sur youtube. L'application renvoie les premiers résultats de recherhe. En double cliquant sur un résultat, l'audio est téléchargé dans le fichier 'Downloads' puis joué via vlc. Si le titre est déja présent dans le dossier 'Downloads', alors celui-ci est joué sans relancer le téléchargement.

## Playlists
Cette fenêtre permet de charger une playlist, un fichier au format txt. L'application cherche, pour chaque titre le résultat youtube le plus pertinent, le télécharge s'il n'est pas présent dans "downloads" et le joue. Pour ajouter des titres dans une playlist, il suffit de modifier le fichier txt correspondant. Pour ajouter une playlist, il suffit de créer un nouveau fichier .txt avec la meme structure que celui donné en exemple dans ce projet.

## Autres informations 
### Prérequis
Pour faire fonctionner l'application il convient d'installer VLC et Tor.

### Tor
Pour garantir une navigation privée, tout le trafic passe par le réseau tor qui garantit un bon niveau d'anonymat. Lorsque que l'application se lance, vérifiez que dans la partie basse de la fenêtre le message "Connecté à Tor (IP: xxx;xxx;xxx;xxx)" est bien affiché en ver. Si ce n'est pas le cas, relancez le service tor avec sudo systemctl restart tor.

## Installation
Pour installer et lancer l'application il suffit de cloner ce git. Puis : //
  source Env3_13/bin/activate //
  pip install -f /Env3_13/requirements.txt //
  python main.py
