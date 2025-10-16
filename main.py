import sys
import os
from PyQt6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QLineEdit, QPushButton, QListWidget, QLabel, QProgressBar,
    QListWidgetItem, QFileDialog, QMessageBox, QComboBox, QTabWidget,
    QToolButton, QMenu
)
from PyQt6.QtCore import Qt, QPropertyAnimation, QEasingCurve, QTimer, QPoint
from PyQt6.QtGui import QIcon, QAction, QFontDatabase, QFont, QPalette, QBrush, QPixmap
from pytubefix import YouTube, Search
from yt_dlp import YoutubeDL
import subprocess
import threading
import time
import requests
import xml.etree.ElementTree as ET

# Load Creepster font for Autumn theme
# font_id = QFontDatabase.addApplicationFont("Creepster-Regular.ttf")
# if font_id != -1:
#     families = QFontDatabase.applicationFontFamilies(font_id)
#     creepster_family = families[0] if families else "Arial, sans-serif"
# else:
#     creepster_family = "Arial, sans-serif"
creepster_family = "Arial, sans-serif"

# Configuration du proxy Tor
proxies = {
    'http': 'socks5h://127.0.0.1:9050',
    'https': 'socks5h://127.0.0.1:9050'
}

def check_existing_file(filename):
    """
    Vérifie si un fichier au format [nom] existe dans le dossier Downloads
    Retourne le chemin du fichier s'il existe, None sinon
    """
    # Vérifier si le nom est au format [nom]
    if not (filename.startswith('[') and filename.endswith(']')):
        return None

    # Extraire le nom entre les crochets
    search_name = filename[1:-1]  # Enlever les crochets

    # Chercher les fichiers correspondants dans Downloads
    downloads_dir = "Downloads"
    if not os.path.exists(downloads_dir):
        return None

    # Chercher tous les fichiers qui commencent par le nom recherché
    for file in os.listdir(downloads_dir):
        if file.startswith(search_name + '.'):
            return os.path.join(downloads_dir, file)

    return None

class YouTubeDownloaderApp(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("YouTube Downloader & Player")
        self.setGeometry(100, 100, 980, 700)

        # Crée les dossiers nécessaires
        os.makedirs("Playlists", exist_ok=True)
        os.makedirs("Downloads", exist_ok=True)

        # Variables pour le déplacement de la fenêtre
        self.is_dragging = False
        self.drag_position = QPoint()

        # Variables globales
        self.vlc_process = None
        self.is_playing = False
        self.current_audio_file = None
        self.audio_position = 0
        self.current_playlist = None
        self.current_index = 0
        self.playback_start_time = 0
        self.search_results = []
        self.total_duration = 0
        self.stop_monitor = threading.Event()
        self.current_video_url = None
        self.use_tor = False
        self.radio_stations = []
        self.current_radio_url = None
        self.current_custom_filename = None  # Nom personnalisé pour le fichier

        # Thèmes disponibles
        self.themes = {
            "Dracula": {
                "main_bg": "#282a36",
                "widget_bg": "#44475a",
                "button_bg": "#6272a4",
                "button_hover": "#bd93f9",
                "button_pressed": "#ff79c6",
                "input_bg": "#44475a",
                "input_focus": "#6272a4",
                "text_color": "#f8f8f2",
                "border_color": "rgba(98, 114, 164, 100)",
                "tab_selected": "#bd93f9",
                "progress_gradient": "qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #ff79c6, stop:1 #bd93f9)"
            },
            "Dark": {
                "main_bg": "#1e1e1e",
                "widget_bg": "#2e2e2e",
                "button_bg": "#3e3e3e",
                "button_hover": "#5e5e5e",
                "button_pressed": "#7e7e7e",
                "input_bg": "#3e3e3e",
                "input_focus": "#5e5e5e",
                "text_color": "#ffffff",
                "border_color": "rgba(100, 100, 100, 100)",
                "tab_selected": "#888888",
                "progress_gradient": "qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #666666, stop:1 #aaaaaa)"
            },
            "Light": {
                "main_bg": "#f0f0f0",
                "widget_bg": "#ffffff",
                "button_bg": "#e0e0e0",
                "button_hover": "#c0c0c0",
                "button_pressed": "#a0a0a0",
                "input_bg": "#ffffff",
                "input_focus": "#e0e0e0",
                "text_color": "#000000",
                "border_color": "rgba(150, 150, 150, 100)",
                "tab_selected": "#cccccc",
                "progress_gradient": "qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #888888, stop:1 #666666)"
            },
            "Neon": {
                "main_bg": "#000000",
                "widget_bg": "#111111",
                "button_bg": "#00ffff",
                "button_hover": "#00cccc",
                "button_pressed": "#009999",
                "input_bg": "#111111",
                "input_focus": "#333333",
                "text_color": "#ffffff",
                "border_color": "rgba(0, 255, 255, 100)",
                "tab_selected": "#ff00ff",
                "progress_gradient": "qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #00ffff, stop:1 #ff00ff)"
            },
            "Grey": {
                "main_bg": "#808080",
                "widget_bg": "#909090",
                "button_bg": "#a0a0a0",
                "button_hover": "#b0b0b0",
                "button_pressed": "#c0c0c0",
                "input_bg": "#909090",
                "input_focus": "#a0a0a0",
                "text_color": "#000000",
                "border_color": "rgba(120, 120, 120, 100)",
                "tab_selected": "#d0d0d0",
                "progress_gradient": "qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #a0a0a0, stop:1 #c0c0c0)"
            },
            "Autumn": {
                "main_bg": "rgb(10, 10, 10)",           # presque noir
                "widget_bg": "rgb(40, 0, 40)",          # violet très sombre
                "button_bg": "rgb(180, 40, 0)",         # orange brûlé, plus sombre
                "button_hover": "rgb(210, 85, 0)",      # orange plus chaud
                "button_pressed": "rgb(100, 0, 0)",     # rouge foncé, sang foncé
                "input_bg": "rgb(40, 0, 40)",           # violet très sombre
                "input_focus": "rgb(180, 40, 0)",       # orange brûlé
                "text_color": "rgb(210, 85, 0)",        # orange clair foncé
                "border_color": "rgba(180, 40, 0, 180)",# bordure orange semi-transparente
                "tab_selected": "rgb(100, 0, 0)",       # rouge sang foncé
                "progress_gradient": "qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 rgb(210, 85, 0), stop:1 rgb(100, 0, 0))",
                "font_family": creepster_family,
                "font_size": "20px"
            },
            "Noel": {
                "main_bg": "rgb(50, 50, 50)",           # blanc cassé, style neige douce
                "widget_bg": "rgb(50, 50, 50)",         # vert clair doux, style feuillage
                "button_bg": "rgba(50, 50, 50, 120)",      # gris sombre légèrement transparent
                "button_hover": "rgba(70, 70, 70, 150)",   # gris un peu plus clair au survol
                "button_pressed": "rgba(30, 30, 30, 180)", # gris sombre au clic
                "input_bg": "rgb(255, 255, 255)",           # blanc pur pour saisie
                "input_focus": "rgb(180, 30, 30)",          # rouge vif pour focus
                "text_color": "#FFFFFF",                     # blanc pour contraste sur fond gris
                "border_color": "rgba(30, 100, 30, 180)",   # vert sapin semi-transparent
                "tab_selected": "rgb(30, 100, 30)",         # vert sapin pour onglet sélectionné
                "progress_gradient": "qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 rgb(180, 30, 30), stop:1 rgb(30, 100, 30))",
                "font_family": "Mountains of Christmas"      # police manuscrite chaleureuse
            }



        }
        self.current_theme = "Dracula"

        # Widgets
        self.init_ui()

        # Apply initial theme
        self.change_theme(self.current_theme)

        # Set up background image for Noel theme
        self.setup_background_image()



    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self.is_dragging = True
            self.drag_position = event.globalPosition().toPoint() - self.frameGeometry().topLeft()
            event.accept()

    def mouseMoveEvent(self, event):
        if event.buttons() == Qt.MouseButton.LeftButton and self.is_dragging:
            self.move(event.globalPosition().toPoint() - self.drag_position)
            event.accept()

    def mouseReleaseEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self.is_dragging = False
            event.accept()

    def init_ui(self):
        # Widget principal
        main_widget = QWidget()
        main_layout = QVBoxLayout(main_widget)
        main_layout.setContentsMargins(0, 0, 0, 0)

        # Widget de contenu
        content_widget = QWidget()
        content_widget.setStyleSheet("background: transparent;")
        content_layout = QVBoxLayout(content_widget)
        content_layout.setContentsMargins(10, 10, 10, 10)

        # Création de l'onglet principal
        self.tab_widget = QTabWidget()

        # Onglet Recherche
        self.tab_search = QWidget()
        self.tab_search_layout = QVBoxLayout(self.tab_search)
        self.init_search_tab()

        # Onglet Playlists
        self.tab_playlist = QWidget()
        self.tab_playlist_layout = QVBoxLayout(self.tab_playlist)
        self.init_playlist_tab()

        # Onglet Radios
        self.tab_radio = QWidget()
        self.tab_radio_layout = QVBoxLayout(self.tab_radio)
        self.init_radio_tab()

        # Contrôles de lecture (communs)
        self.controls_layout = QHBoxLayout()
        self.prev_button = QPushButton("Précédent")
        self.prev_button.setObjectName("bottom_button")
        self.prev_button.clicked.connect(self.prev_track)
        self.play_button = QPushButton("Play/Pause")
        self.play_button.setObjectName("bottom_button")
        self.play_button.clicked.connect(self.toggle_play_pause)
        self.next_button = QPushButton("Suivant")
        self.next_button.setObjectName("bottom_button")
        self.next_button.clicked.connect(self.next_track)
        self.progress_bar = QProgressBar()
        self.progress_bar.setRange(0, 101)
        self.progress_bar.setValue(0)
        self.progress_bar.setTextVisible(True)
        self.progress_bar.setFormat("0:00 / 0:00")
        self.progress_bar.mousePressEvent = self.progress_bar_clicked
        self.controls_layout.addWidget(self.prev_button)
        self.controls_layout.addWidget(self.play_button)
        self.controls_layout.addWidget(self.next_button)
        self.controls_layout.addWidget(self.progress_bar)

        # Métadonnées (titre de la piste)
        self.title_label = QLabel("Aucune vidéo sélectionnée")
        self.title_label.setWordWrap(False)
        self.title_label.setFixedHeight(30)
        self.title_label.setMaximumHeight(30)
        self.title_label.setAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)

        # Label de statut Tor
        self.tor_status_label = QLabel("Vérification de Tor...")
        self.tor_status_label.setStyleSheet("color: #FFA500; font-weight: bold;")
        self.tor_status_label.setFixedHeight(25)
        self.tor_status_label.setAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)

        # Bouton de thème (icône pinceau)
        self.theme_button = QToolButton()
        self.theme_button.setText("🎨")  # Icône pinceau emoji
        self.theme_button.setToolTip("Changer de thème")
        self.theme_button.setFixedSize(30, 30)
        self.theme_button.setStyleSheet("""
            QToolButton {
                background-color: transparent;
                border: none;
                font-size: 16px;
                color: #E0E0E0;
            }
            QToolButton:hover {
                background-color: rgba(100, 100, 150, 50);
                border-radius: 5px;
            }
        """)

        # Menu des thèmes
        self.theme_menu = QMenu(self)
        for theme_name in self.themes.keys():
            action = QAction(theme_name, self)
            action.triggered.connect(lambda checked, name=theme_name: self.change_theme(name))
            self.theme_menu.addAction(action)
        self.theme_button.setMenu(self.theme_menu)
        self.theme_button.setPopupMode(QToolButton.ToolButtonPopupMode.InstantPopup)

        # Téléchargement (commun)
        self.download_layout = QHBoxLayout()
        self.download_layout.addWidget(self.theme_button)  # Ajouter le bouton thème au début
        self.download_audio_button = QPushButton("Télécharger Audio")
        self.download_audio_button.setObjectName("bottom_button")
        self.download_audio_button.clicked.connect(self.download_audio_with_custom_name)
        self.download_video_button = QPushButton("Télécharger Vidéo")
        self.download_video_button.setObjectName("bottom_button")
        self.download_video_button.clicked.connect(self.download_video)
        self.download_layout.addWidget(self.download_audio_button)
        self.download_layout.addWidget(self.download_video_button)

        # Ajout des onglets
        self.tab_widget.addTab(self.tab_search, "Recherche")
        self.tab_widget.addTab(self.tab_playlist, "Playlists")
        self.tab_widget.addTab(self.tab_radio, "Radios")

        # Ajout des contrôles et téléchargement en bas
        content_layout.addWidget(self.tab_widget)
        content_layout.addWidget(self.tor_status_label)
        content_layout.addWidget(self.title_label)
        content_layout.addLayout(self.controls_layout)
        content_layout.addLayout(self.download_layout)

        # Définir les proportions d'expansion
        content_layout.setStretch(0, 1)  # L'onglet (contenant les listes) prendra tout l'espace disponible
        content_layout.setStretch(1, 0)  # Le statut Tor garde sa taille fixe
        content_layout.setStretch(2, 0)  # Le titre garde sa taille fixe
        content_layout.setStretch(3, 0)  # Les contrôles gardent leur taille fixe
        content_layout.setStretch(4, 0)  # Les boutons de téléchargement gardent leur taille fixe

        main_layout.addWidget(content_widget)
        self.setCentralWidget(main_widget)

        # Vérification du proxy Tor
        self.check_tor_proxy()

        # Timer pour mettre à jour le statut Tor périodiquement
        self.tor_timer = QTimer()
        self.tor_timer.timeout.connect(self.check_tor_proxy)
        self.tor_timer.start(30000)  # Vérifier toutes les 30 secondes

    def init_search_tab(self):
        # Barre de recherche
        self.search_widget = QWidget()
        self.search_widget.setObjectName("search_widget")
        search_layout = QHBoxLayout(self.search_widget)
        search_layout.setContentsMargins(0, 0, 0, 0)
        self.search_edit = QLineEdit()
        self.search_edit.setPlaceholderText("Rechercher une vidéo YouTube...")
        self.search_button = QPushButton("Rechercher")
        self.search_button.clicked.connect(self.perform_search)
        search_layout.addWidget(self.search_edit)
        search_layout.addWidget(self.search_button)

        # Liste des résultats - maintenant avec expansion
        self.results_list = QListWidget()
        self.results_list.itemDoubleClicked.connect(self.play_selected_search_result)

        # Ajout au layout de l'onglet Recherche
        self.tab_search_layout.addWidget(self.search_widget)
        self.tab_search_layout.addWidget(self.results_list)

        # Définir les proportions d'expansion pour l'onglet Recherche
        self.tab_search_layout.setStretch(0, 0)  # Barre de recherche garde sa taille fixe
        self.tab_search_layout.setStretch(1, 1)  # Liste des résultats prend tout l'espace disponible

    def init_playlist_tab(self):
        # Playlists
        self.playlist_widget = QWidget()
        self.playlist_widget.setObjectName("playlist_widget")
        playlist_layout = QHBoxLayout(self.playlist_widget)
        playlist_layout.setContentsMargins(0, 0, 0, 0)
        self.playlist_combo = QComboBox()
        self.playlist_combo.addItem("Choisir une playlist")
        self.load_playlists()
        self.load_playlist_button = QPushButton("Charger")
        self.load_playlist_button.clicked.connect(self.load_selected_playlist)
        playlist_layout.addWidget(self.playlist_combo)
        playlist_layout.addWidget(self.load_playlist_button)

        # Liste des playlists - maintenant avec expansion
        self.playlist_list = QListWidget()
        self.playlist_list.itemDoubleClicked.connect(self.play_selected_playlist_song)

        # Ajout au layout de l'onglet Playlists
        self.tab_playlist_layout.addWidget(self.playlist_widget)
        self.tab_playlist_layout.addWidget(self.playlist_list)

        # Définir les proportions d'expansion pour l'onglet Playlists
        self.tab_playlist_layout.setStretch(0, 0)  # Sélecteur de playlist garde sa taille fixe
        self.tab_playlist_layout.setStretch(1, 1)  # Liste des pistes prend tout l'espace disponible

    def init_radio_tab(self):
        # Bouton de rafraîchissement
        self.refresh_widget = QWidget()
        self.refresh_widget.setObjectName("refresh_widget")
        refresh_layout = QHBoxLayout(self.refresh_widget)
        refresh_layout.setContentsMargins(0, 0, 0, 0)
        self.refresh_radio_button = QPushButton("Actualiser")
        self.refresh_radio_button.clicked.connect(self.load_radio_stations)
        refresh_layout.addWidget(self.refresh_radio_button)
        refresh_layout.addStretch()

        # Liste des stations de radio
        self.radio_list = QListWidget()
        self.radio_list.itemDoubleClicked.connect(self.play_selected_radio)

        # Ajout au layout de l'onglet Radios
        self.tab_radio_layout.addWidget(self.refresh_widget)
        self.tab_radio_layout.addWidget(self.radio_list)

        # Définir les proportions d'expansion pour l'onglet Radios
        self.tab_radio_layout.setStretch(0, 0)  # Bouton de rafraîchissement garde sa taille fixe
        self.tab_radio_layout.setStretch(1, 1)  # Liste des radios prend tout l'espace disponible

        # Charger les stations de radio au démarrage
        self.load_radio_stations()

    def load_playlists(self):
        self.playlist_combo.clear()
        self.playlist_combo.addItem("Nouvelle playlist")
        playlists_dir = "Playlists"
        if not os.path.exists(playlists_dir):
            os.makedirs(playlists_dir)
        for filename in os.listdir(playlists_dir):
            if filename.endswith('.txt'):
                self.playlist_combo.addItem(filename)

    def check_tor_proxy(self):
        """Vérifie la connexion Tor et met à jour le statut"""
        try:
            r = requests.get("https://api.ipify.org?format=json", proxies=proxies, timeout=10)
            ip = r.json()["ip"]
            self.tor_status_label.setText(f"🟢 Connecté à Tor (IP: {ip})")
            self.tor_status_label.setStyleSheet("color: #00FF00; font-weight: bold;")
            self.use_tor = True
        except requests.exceptions.RequestException as e:
            self.tor_status_label.setText("🔴 Tor non disponible")
            self.tor_status_label.setStyleSheet("color: #FF0000; font-weight: bold;")
            self.use_tor = False
        except Exception as e:
            self.tor_status_label.setText("🟡 Erreur Tor inconnue")
            self.tor_status_label.setStyleSheet("color: #FFA500; font-weight: bold;")
            self.use_tor = False

    def perform_search(self):
        query = self.search_edit.text()
        if not query:
            return
        self.results_list.clear()

        try:
            # Configuration des variables d'environnement pour Tor
            env = os.environ.copy()
            env['http_proxy'] = 'socks5://127.0.0.1:9050'
            env['https_proxy'] = 'socks5://127.0.0.1:9050'

            # Utiliser la recherche YouTube avec configuration Tor
            self.search_results = Search(query).videos

            for result in self.search_results:
                item = QListWidgetItem(result.title)
                item.setData(Qt.ItemDataRole.UserRole, result)
                self.results_list.addItem(item)
        except Exception as e:
            QMessageBox.critical(self, "Erreur", f"Erreur de recherche YouTube via Tor: {e}")

    def play_selected_search_result(self, item):
        video = item.data(Qt.ItemDataRole.UserRole)

        # Vérifier si le fichier existe déjà au format [nom] pour le titre de la vidéo
        existing_file = check_existing_file(video.title)
        if existing_file:
            self.title_label.setText(f"Lecture du fichier local: {video.title}")
            self.current_video_url = video.watch_url
            self.total_duration = 0  # Durée inconnue pour les fichiers locaux
            self.progress_bar.setRange(0, 100)
            self.current_custom_filename = video.title
            audio_file = existing_file
            self.play_audio_vlc(audio_file)
            return

        self.title_label.setText(f"Lecture: {video.title}")
        self.current_video_url = video.watch_url
        self.total_duration = video.length
        self.progress_bar.setRange(0, self.total_duration)

        # Utiliser le titre de la vidéo comme nom de fichier personnalisé
        self.current_custom_filename = video.title
        audio_file = self.download_audio(video, custom_filename=self.current_custom_filename)
        if audio_file:
            self.play_audio_vlc(audio_file)

    def download_audio(self, video=None, custom_filename=None):
        if not hasattr(self, 'current_video_url') and video is None:
            QMessageBox.warning(self, "Attention", "Aucune vidéo sélectionnée.")
            return
        if video is None:
            if not self.current_video_url:
                QMessageBox.warning(self, "Attention", "Aucune vidéo sélectionnée.")
                return
            # Utiliser une session avec proxy Tor pour YouTube
            video = YouTube(self.current_video_url)

        # Utiliser le nom personnalisé s'il est fourni, sinon utiliser le titre de la vidéo
        filename = custom_filename if custom_filename else video.title

        # Vérifier si le fichier existe déjà au format [nom]
        existing_file = check_existing_file(filename)
        if existing_file:
            self.title_label.setText(f"Lecture du fichier local: {filename}")
            return existing_file

        try:
            streams = video.streams.filter(only_audio=True, file_extension='webm')
            if streams:
                stream = streams.order_by('abr').desc().first()
                audio_file = stream.download(output_path="Downloads", filename=f"{filename}.webm")
                return audio_file
            else:
                QMessageBox.warning(self, "Erreur", "Aucun flux audio disponible.")
                return None
        except Exception as e:
            QMessageBox.critical(self, "Erreur", f"Téléchargement audio via Tor échoué: {e}")
            return None

    def download_audio_with_custom_name(self):
        """Télécharge l'audio avec un nom personnalisé si disponible"""
        custom_name = getattr(self, 'current_custom_filename', None)
        if custom_name:
            # Utiliser le nom personnalisé
            video = YouTube(self.current_video_url)
            audio_file = self.download_audio(video, custom_filename=custom_name)
            if audio_file:
                QMessageBox.information(self, "Succès", f"Audio téléchargé avec le nom: {custom_name}")
        else:
            # Utiliser la fonction normale
            audio_file = self.download_audio()
            if audio_file:
                QMessageBox.information(self, "Succès", "Audio téléchargé")

    def download_video(self):
        if not hasattr(self, 'current_video_url') or not self.current_video_url:
            QMessageBox.warning(self, "Attention", "Aucune vidéo sélectionnée.")
            return

        # Configuration yt_dlp avec proxy Tor obligatoire
        ydl_opts = {
            'outtmpl': os.path.join("Downloads", '%(title)s.%(ext)s'),
            'format': 'bestvideo+bestaudio/best',
            'merge_output_format': 'mp4',
            'noplaylist': True,
            'proxy': 'socks5://127.0.0.1:9050',
            'quiet': True,
        }

        try:
            with YoutubeDL(ydl_opts) as ydl:
                info_dict = ydl.extract_info(self.current_video_url, download=True)
                downloaded_file = ydl.prepare_filename(info_dict)
                downloaded_file = downloaded_file.replace('.webm', '.mp4').replace('.mkv', '.mp4')
                QMessageBox.information(self, "Succès", f"Vidéo téléchargée via Tor :\n{downloaded_file}")
                # Ouvre le dossier de téléchargement
                if sys.platform == "win32":
                    os.startfile(os.path.dirname(downloaded_file))
                elif sys.platform == "darwin":
                    subprocess.Popen(["open", os.path.dirname(downloaded_file)])
                else:
                    subprocess.Popen(["xdg-open", os.path.dirname(downloaded_file)])
        except Exception as e:
            QMessageBox.critical(self, "Erreur", f"Téléchargement vidéo via Tor échoué :\n{str(e)}")

    def play_audio_vlc(self, audio_file, start_time=0):
        self.stop_monitor.set()
        self.current_audio_file = audio_file
        self.is_playing = True
        self.playback_start_time = time.time() - start_time
        if self.vlc_process:
            try:
                self.vlc_process.terminate()
                self.vlc_process.wait(timeout=1)
            except:
                pass
        try:
            # Configuration de l'environnement pour que VLC utilise Tor
            env = os.environ.copy()
            env['http_proxy'] = 'socks5://127.0.0.1:9050'
            env['https_proxy'] = 'socks5://127.0.0.1:9050'

            self.vlc_process = subprocess.Popen(
                ['vlc', '--intf', 'dummy', '--play-and-exit', '--start-time', str(start_time), '--http-proxy', 'socks5://127.0.0.1:9050', audio_file],
                stderr=subprocess.PIPE, stdout=subprocess.PIPE,
                env=env
            )
            threading.Thread(target=self.monitor_playback, daemon=True).start()
            threading.Thread(target=self.update_progress_bar, daemon=True).start()
        except Exception as e:
            QMessageBox.critical(self, "Erreur", f"Impossible de lancer VLC via Tor: {e}")

    def monitor_playback(self):
        while self.is_playing and self.vlc_process:
            if self.vlc_process.poll() is not None:
                self.is_playing = False
                self.next_track()
                break
            time.sleep(0.5)

    def update_progress_bar(self):
        while self.is_playing:
            try:
                current_time = time.time() - self.playback_start_time
                if hasattr(self, 'total_duration') and self.total_duration > 0:
                    # Mettre à jour la valeur de la barre
                    progress_value = min(int((current_time / self.total_duration) * 268), 268)
                    self.progress_bar.setValue(progress_value)

                    # Mettre à jour le texte avec le format temps
                    current_time_str = self.format_time(current_time)
                    total_time_str = self.format_time(self.total_duration)
                    self.progress_bar.setFormat(f"{current_time_str} / {total_time_str}")
                else:
                    # Pour les streams sans durée définie (radio)
                    current_time_str = self.format_time(current_time)
                    self.progress_bar.setFormat(f"{current_time_str} / ∞")
                time.sleep(0.5)
            except:
                break

    def toggle_play_pause(self):
        if self.is_playing:
            if self.vlc_process:
                try:
                    self.vlc_process.terminate()
                    self.vlc_process.wait(timeout=1)
                except:
                    pass
            self.is_playing = False
            self.title_label.setText("Arrêté")
        else:
            # Vérifier s'il y a une radio en cours ou un fichier audio
            if hasattr(self, 'current_radio_url') and self.current_radio_url:
                self.play_radio_vlc(self.current_radio_url)
            elif hasattr(self, 'current_audio_file') and self.current_audio_file:
                self.play_audio_vlc(self.current_audio_file, getattr(self, 'audio_position', 0))
            self.is_playing = True

    def next_track(self):
        if self.current_playlist is not None and self.current_index < len(self.current_playlist) - 1:
            self.current_index += 1
            self.play_song(self.current_index)

    def prev_track(self):
        if self.current_playlist is not None and self.current_index > 0:
            self.current_index -= 1
            self.play_song(self.current_index)

    def play_song(self, index):
        if self.current_playlist is None or index < 0 or index >= len(self.current_playlist):
            return
        self.current_index = index
        song_title = self.current_playlist[index]

        # Vérifier si le fichier existe déjà au format [nom]
        existing_file = check_existing_file(song_title)
        if existing_file:
            self.title_label.setText(f"Lecture du fichier local: {song_title}")
            self.current_audio_file = existing_file
            # Pour les fichiers locaux, on ne peut pas connaître la durée à l'avance
            self.total_duration = 0
            self.progress_bar.setRange(0, 100)
            self.play_audio_vlc(existing_file)
            return

        self.title_label.setText(f"Recherche: {song_title}...")
        QApplication.processEvents()
        try:
            # Configuration des variables d'environnement pour Tor
            env = os.environ.copy()
            env['http_proxy'] = 'socks5://127.0.0.1:9050'
            env['https_proxy'] = 'socks5://127.0.0.1:9050'

            # Utiliser Tor pour la recherche de pistes de playlist
            search_results = Search(song_title + " audio").videos
            if not search_results:
                QMessageBox.critical(self, "Erreur", f"Aucun résultat trouvé pour: {song_title}")
                return
            video = YouTube(search_results[0].watch_url)
            self.current_video_url = search_results[0].watch_url
            self.total_duration = video.length
            self.progress_bar.setRange(0, self.total_duration)
            self.title_label.setText(f"Lecture: {video.title}")

            # Utiliser le nom de la chanson de la playlist comme nom de fichier personnalisé
            self.current_custom_filename = song_title
            audio_file = self.download_audio(video, custom_filename=self.current_custom_filename)
            if audio_file:
                self.play_audio_vlc(audio_file)
        except Exception as e:
            QMessageBox.critical(self, "Erreur", f"Erreur de lecture pour '{song_title}': {e}")
            self.is_playing = False

    def load_selected_playlist(self):
        playlist_name = self.playlist_combo.currentText()
        if playlist_name == "Nouvelle playlist":
            return
        try:
            playlist_path = os.path.join('Playlists', playlist_name)
            if not os.path.exists(playlist_path):
                QMessageBox.critical(self, "Erreur", f"Playlist '{playlist_name}' introuvable.")
                return
            with open(playlist_path, 'r', encoding='utf-8') as f:
                self.current_playlist = [line.strip() for line in f.readlines() if line.strip()]
            self.playlist_list.clear()
            for song_title in self.current_playlist:
                item = QListWidgetItem(song_title)
                item.setData(Qt.ItemDataRole.UserRole, song_title)
                self.playlist_list.addItem(item)
            self.current_index = 0
            self.play_song(self.current_index)
        except Exception as e:
            QMessageBox.critical(self, "Erreur", f"Erreur de chargement: {e}")

    def play_selected_playlist_song(self, item):
        song_title = item.data(Qt.ItemDataRole.UserRole)
        index = self.current_playlist.index(song_title)
        self.play_song(index)

    def load_radio_stations(self):
        """Charge les stations de radio depuis le fichier XSPF"""
        self.radio_list.clear()
        xspf_file = "Playlists/Radios.xspf"

        if not os.path.exists(xspf_file):
            QMessageBox.warning(self, "Attention", f"Fichier {xspf_file} introuvable.")
            return

        try:
            tree = ET.parse(xspf_file)
            root = tree.getroot()

            # Namespace XSPF
            ns = {'xspf': 'http://xspf.org/ns/0/'}

            self.radio_stations = []
            for track in root.findall('.//xspf:track', ns):
                title_elem = track.find('xspf:title', ns)
                location_elem = track.find('xspf:location', ns)

                if title_elem is not None and location_elem is not None:
                    title = title_elem.text or "Station inconnue"
                    location = location_elem.text

                    if location:
                        self.radio_stations.append({
                            'title': title,
                            'location': location
                        })

                        item = QListWidgetItem(title)
                        item.setData(Qt.ItemDataRole.UserRole, location)
                        self.radio_list.addItem(item)

        except ET.ParseError as e:
            QMessageBox.critical(self, "Erreur", f"Erreur de parsing XML: {e}")
        except Exception as e:
            QMessageBox.critical(self, "Erreur", f"Erreur lors du chargement: {e}")

    def play_selected_radio(self, item):
        """Joue la station de radio sélectionnée"""
        radio_url = item.data(Qt.ItemDataRole.UserRole)
        if not radio_url:
            return

        self.current_radio_url = radio_url
        self.title_label.setText(f"Radio: {item.text()}")
        self.play_radio_vlc(radio_url)

    def play_radio_vlc(self, radio_url):
        """Joue une station de radio avec VLC via Tor"""
        self.stop_monitor.set()
        self.is_playing = True

        # Les radios n'ont pas de durée définie
        self.total_duration = 0

        if self.vlc_process:
            try:
                self.vlc_process.terminate()
                self.vlc_process.wait(timeout=1)
            except:
                pass

        try:
            # Configuration de l'environnement pour que VLC utilise Tor
            env = os.environ.copy()
            env['http_proxy'] = 'socks5://127.0.0.1:9050'
            env['https_proxy'] = 'socks5://127.0.0.1:9050'

            self.vlc_process = subprocess.Popen(
                ['vlc', '--intf', 'dummy', '--http-proxy', 'socks5://127.0.0.1:9050', radio_url],
                stderr=subprocess.PIPE, stdout=subprocess.PIPE,
                env=env
            )
            self.title_label.setText(f"Lecture radio via Tor: {radio_url}")
            # Démarrer le suivi de progression pour les radios
            threading.Thread(target=self.update_progress_bar, daemon=True).start()
        except Exception as e:
            QMessageBox.critical(self, "Erreur", f"Impossible de lancer VLC via Tor: {e}")
            self.is_playing = False

    def format_time(self, seconds):
        """Formate les secondes en MM:SS"""
        if seconds is None or seconds < 0:
            return "0:00"

        minutes = int(seconds // 60)
        seconds = int(seconds % 60)
        return f"{minutes}:{seconds:02d}"

    def progress_bar_clicked(self, event):
        """Gère le clic sur la barre de progression pour le seeking"""
        if not hasattr(self, 'total_duration') or self.total_duration <= 0:
            return

        # Calculer la position basée sur la position du clic
        progress_bar_width = self.progress_bar.width()
        click_position = event.pos().x()

        if progress_bar_width > 0:
            # Calculer le pourcentage et la position en secondes
            percentage = min(max(click_position / progress_bar_width, 0.0), 1.0)
            seek_position = percentage * self.total_duration

            # Si une piste est en cours de lecture, effectuer le seeking
            if self.is_playing and hasattr(self, 'current_audio_file') and self.current_audio_file:
                self.seek_to_position(seek_position)
            elif self.is_playing and hasattr(self, 'current_radio_url') and self.current_radio_url:
                # Pour les radios, on peut essayer de relancer la lecture depuis la position
                self.seek_to_position(seek_position)

    def seek_to_position(self, position):
        """Effectue le seeking vers une position donnée"""
        if hasattr(self, 'current_audio_file') and self.current_audio_file:
            # Arrêter la lecture actuelle
            if self.vlc_process:
                try:
                    self.vlc_process.terminate()
                    self.vlc_process.wait(timeout=1)
                except:
                    pass

            # Relancer la lecture depuis la nouvelle position
            self.audio_position = position
            self.playback_start_time = time.time() - position
            self.play_audio_vlc(self.current_audio_file, position)

    def setup_background_image(self):
        """Configure the background image for themes that support it"""
        if self.current_theme == "Noel" and os.path.exists("xmas4.jpg"):
            # Set background image using palette, scaled to window size
            palette = self.palette()
            pixmap = QPixmap("xmas4.jpg")
            if not pixmap.isNull():
                scaled_pixmap = pixmap.scaled(self.size(), Qt.AspectRatioMode.KeepAspectRatioByExpanding, Qt.TransformationMode.SmoothTransformation)
                brush = QBrush(scaled_pixmap)
                palette.setBrush(QPalette.ColorRole.Window, brush)
                self.setPalette(palette)
                # Make sure the background is visible
                self.setAutoFillBackground(True)
        else:
            # Reset to default background
            palette = self.palette()
            palette.setBrush(QPalette.ColorRole.Window, QBrush())
            self.setPalette(palette)
            self.setAutoFillBackground(False)

    def resizeEvent(self, event):
        """Handle window resize to update background image scaling"""
        super().resizeEvent(event)
        if self.current_theme == "Noel" and os.path.exists("xmas3.jpg"):
            self.setup_background_image()

    def change_theme(self, theme_name):
        """Change le thème de l'application"""
        if theme_name not in self.themes:
            return

        self.current_theme = theme_name
        theme = self.themes[theme_name]

        # Load Creepster font specifically for Autumn theme
        if theme_name == "Autumn":
            font_id = QFontDatabase.addApplicationFont("Creepster-Regular.ttf")
            if font_id != -1:
                families = QFontDatabase.applicationFontFamilies(font_id)
                if families:
                    theme['font_family'] = families[0]
                else:
                    theme['font_family'] = "Arial, sans-serif"
            else:
                theme['font_family'] = "Arial, sans-serif"

        # Load Mountains of Christmas font specifically for Noel theme
        if theme_name == "Noel":
            font_id = QFontDatabase.addApplicationFont("MountainsOfChristmas.ttf")
            if font_id != -1:
                families = QFontDatabase.applicationFontFamilies(font_id)
                if families:
                    theme['font_family'] = families[0]
                else:
                    theme['font_family'] = "Arial, sans-serif"
            else:
                theme['font_family'] = "Arial, sans-serif"

        # Special Christmas stylesheet for Noel theme
        if theme_name == "Noel":
            stylesheet = f"""
                QMainWindow {{
                    color: #FFFFFF;  /* texte or global */
                    border: 2px solid {theme['border_color']};
                    border-radius: 15px;
                    background-image: url(path/to/ton/image.jpg);  /* si tu veux */
                    background-position: center;
                    background-repeat: no-repeat;
                }}

                /* Fond semi-transparent général pour widgets contenant du texte */
                QWidget {{
                    background-color: rgba(50, 50, 50, 0.05);
                    border-radius: 10px;
                }}

                /* Labels, champs texte, listes, combo : texte or */
                QLabel, QLineEdit, QListWidget, QComboBox {{
                    color: #FFFFFF;
                    font-family: {theme.get('font_family', 'Arial, sans-serif')};
                    font-size: 18px;
                }}

                /* Focus pour input */
                QLineEdit:focus, QListWidget:focus, QComboBox:focus {{
                    border: 3px solid rgba(180, 30, 30, 0.3);
                    background-color: rgba(255, 255, 255, 0.2);
                }}

                /* Style général QPushButton */
                QPushButton {{
                    background-color: rgba(50, 50, 50, 0.8);
                    border: 1px solid rgba(150, 0, 0, 0.8);
                    border-radius: 8px;
                    padding: 10px;
                    font-weight: bold;
                    font-size: 16px;
                    color: #FFFFFF;
                    font-family: {theme.get('font_family', 'Arial, sans-serif')};
                    font-size: 20px;
                }}

                /* Hover général QPushButton */
                QPushButton:hover {{
                    background-color: rgba(70, 70, 70, 0.8);
                    border: 1px solid rgba(255, 0, 0, 1);
                }}

                /* Pressed général QPushButton */
                QPushButton:pressed {{
                    background-color: rgba(30, 30, 30, 0.9);
                    border: 1px solid rgba(150, 0, 0, 0.8);
                }}

                /* Disabled général QPushButton */
                QPushButton:disabled {{
                    background-color: rgb(100, 100, 100);
                    color: rgba(200, 200, 200, 1);
                    border: 1px solid rgba(100, 100, 100, 0.8);
                }}

                /* Boutons avec objectName="bottom_button" (download audio/video) */
                QPushButton#bottom_button {{
                    background-color: rgba(50, 50, 50, 0.6);
                    color: #FFFFFF;
                    border: 2px solid rgba(150, 0, 0, 0.8);
                }}

                /* Hover bottom_button */
                QPushButton#bottom_button:hover {{
                    background-color: rgba(70, 70, 70, 0.9);
                    border: 2px solid rgba(255, 215, 0, 1);
                    color: #FFF8DC;
                }}

                /* Pressed bottom_button */
                QPushButton#bottom_button:pressed {{
                    background-color: rgba(30, 30, 30, 1);
                    border: 2px solid rgba(180, 150, 0, 0.8);
                }}

                /* QToolButton style */
                QToolButton {{
                    background-color: rgba(50, 50, 50, 0.8);
                    border: 1px solid rgba(30, 100, 30, 0.8);
                    border-radius: 5px;
                    font-size: 18px;
                    color: #FFFFFF;
                }}

                QToolButton:hover {{
                    background-color: rgba(70, 70, 70, 0.9);
                    border: 1px solid rgba(255, 215, 0, 1);
                    color: #FFF8DC;
                }}

                /* QTabWidget and QTabBar */
                QTabWidget::pane {{
                    border: 2px solid rgba(30, 100, 30, 0.8);
                    border-radius: 10px;
                    background-color: rgba(50, 50, 50, 0.6);
                }}

                QTabBar::tab {{
                    background-color: rgba(50, 50, 50, 0.6);
                    color: #FFFFFF;
                    padding: 8px 15px;
                    border-top-left-radius: 6px;
                    border-top-right-radius: 6px;
                    border: 2px solid rgba(30, 100, 30, 0.8);
                    font-family: {theme.get('font_family', 'Arial, sans-serif')};
                }}

                QTabBar::tab:selected {{
                    background-color: rgb(30, 100, 30);
                    color: white;
                    border-bottom-color: rgba(200, 230, 200, 0.9);
                }}

                /* ProgressBar */
                QProgressBar {{
                    background-color: rgba(255, 255, 255, 0.1);
                    border: 2px solid rgba(30, 100, 30, 0.8);
                    border-radius: 8px;
                    text-align: center;
                    color: #FFD700;
                    font-family: {theme.get('font_family', 'Arial, sans-serif')};
                }}

                QProgressBar::chunk {{
                    background: {theme['progress_gradient']};
                    border-radius: 6px;
                }}
                """

        else:
            # Standard stylesheet for other themes
            stylesheet = f"""
                QMainWindow {{
                    background-color: {theme['main_bg']};
                    color: {theme['text_color']};
                    border: 1px solid {theme['border_color']};
                    border-radius: 10px;
                }}
                QWidget {{
                    background-color: {theme['widget_bg']};
                    border-radius: 8px;
                    border: 1px solid {theme['border_color']};
                    padding: 8px;
                }}
                QPushButton {{
                    background-color: {theme['button_bg']};
                    border: 1px solid rgba(150, 150, 200, 150);
                    padding: 8px;
                    border-radius: 5px;
                    color: {theme['text_color']};
                    font-weight: bold;
                    font-size: 14px;
                    text-align: center;
                }}
                QPushButton:hover {{
                    background-color: {theme['button_hover']};
                    border: 1px solid rgba(180, 180, 230, 200);
                }}
                QPushButton:pressed {{
                    background-color: {theme['button_pressed']};
                    border: 1px solid rgba(130, 130, 180, 200);
                }}
                QPushButton:disabled {{
                    background-color: rgb(60, 60, 60);
                    color: rgba(150, 150, 150, 255);
                    border: 1px solid rgba(100, 100, 100, 200);
                }}
                QLineEdit, QListWidget, QComboBox {{
                    background-color: {theme['input_bg']};
                    border: 1px solid rgba(120, 120, 150, 80);
                    border-radius: 5px;
                    padding: 8px;
                    color: {theme['text_color']};
                    font-size: 14px;
                }}
                QLineEdit:focus, QListWidget:focus, QComboBox:focus {{
                    border: 2px solid rgba(180, 180, 255, 200);
                    background-color: {theme['input_focus']};
                }}
                QProgressBar {{
                    background-color: {theme['input_bg']};
                    border: 1px solid rgba(100, 100, 120, 60);
                    border-radius: 5px;
                    text-align: center;
                    color: {theme['text_color']};
                }}
                QProgressBar::chunk {{
                    background-color: {theme['progress_gradient']};
                    border-radius: 4px;
                }}
                QLabel {{
                    color: {theme['text_color']};
                    font-size: {theme.get('font_size', '14px')};
                    font-weight: normal;
                    padding: 5px;
                    font-family: {theme.get('font_family', 'Arial, sans-serif')};
                }}
                QPushButton {{
                    font-family: {theme.get('font_family', 'Arial, sans-serif')};
                    font-size: {theme.get('font_size', '14px')};
                }}
                QLineEdit {{
                    font-family: {theme.get('font_family', 'Arial, sans-serif')};
                    font-size: {theme.get('font_size', '14px')};
                }}
                QListWidget {{
                    font-family: {theme.get('font_family', 'Arial, sans-serif')};
                    font-size: {theme.get('font_size', '14px')};
                }}
                QComboBox {{
                    font-family: {theme.get('font_family', 'Arial, sans-serif')};
                    font-size: {theme.get('font_size', '14px')};
                }}
                QTabBar::tab {{
                    font-family: {theme.get('font_family', 'Arial, sans-serif')};
                    font-size: {theme.get('font_size', '14px')};
                }}
                QListWidget {{
                    background-color: {theme['input_bg']};
                    color: {theme['text_color']};
                    border: 1px solid rgba(120, 120, 150, 60);
                    border-radius: 5px;
                    padding: 5px;
                }}
                QListWidget::item {{
                    padding: 6px;
                    border-radius: 4px;
                    margin: 2px;
                }}
                QListWidget::item:hover {{
                    background-color: rgba(90, 90, 130, 160);
                    color: #FFFFFF;
                }}
                QComboBox {{
                    background-color: {theme['input_bg']};
                    border: 1px solid rgba(120, 120, 150, 60);
                    border-radius: 5px;
                    padding: 6px;
                    color: {theme['text_color']};
                }}
                QComboBox:hover {{
                    background-color: {theme['button_hover']};
                    color: #FFFFFF;
                }}
                QComboBox QAbstractItemView {{
                    background-color: {theme['button_hover']};
                    border: 1px solid rgba(180, 180, 200, 120);
                    selection-background-color: {theme['tab_selected']};
                    color: #FFFFFF;
                }}
                QTabWidget::pane {{
                    border: 1px solid rgba(120, 120, 150, 60);
                    border-radius: 5px;
                    background-color: {theme['widget_bg']};
                }}
                QTabBar::tab {{
                    background-color: {theme['input_bg']};
                    color: {theme['text_color']};
                    padding: 6px 12px;
                    border-top-left-radius: 4px;
                    border-top-right-radius: 4px;
                    border: 1px solid rgba(120, 120, 150, 60);
                }}
                QTabBar::tab:selected {{
                    background-color: {theme['tab_selected']};
                    color: white;
                    border-bottom-color: {theme['widget_bg']};
                }}
                QToolButton {{
                    background-color: transparent;
                    border: none;
                    font-size: 16px;
                    color: {theme['text_color']};
                }}
                QToolButton:hover {{
                    background-color: rgba(100, 100, 150, 50);
                    border-radius: 5px;
                }}
            """

        self.setStyleSheet(stylesheet)

        # Update background image after theme change
        self.setup_background_image()

        # Mettre à jour le statut Tor avec la nouvelle couleur
        if hasattr(self, 'tor_status_label'):
            if self.use_tor:
                self.tor_status_label.setStyleSheet(f"color: #00FF00; font-weight: bold;")
            else:
                self.tor_status_label.setStyleSheet(f"color: #FF0000; font-weight: bold;")

if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = YouTubeDownloaderApp()
    window.show()
    sys.exit(app.exec())
