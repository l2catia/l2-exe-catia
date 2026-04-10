import os
import sys
import json
import logging
import hashlib
import requests
import zipfile
import subprocess

from PyQt5.QtCore import Qt, QTimer, QSize
from PyQt5.QtGui import QPixmap
from PyQt5.QtWidgets import (
    QMainWindow,
    QLabel,
    QProgressBar,
    QPushButton,
    QApplication
)

import winreg as wrg
import ctypes

class TransparentLabel(QLabel):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setStyleSheet("background: transparent;")

class UpdaterWindow(QMainWindow):
    def __init__(self, config_path="config.json"):
        super().__init__()

        self.config = self.load_config(config_path)
        self.init_window()
        self.init_widgets()

        QTimer.singleShot(100, self.start_update)

    def load_config(self, config_path):
        """Carrega o arquivo JSON de configurações."""
        if not os.path.exists(config_path):
            logging.error(f"Arquivo de configuração não encontrado: {config_path}")
            return {}
        try:
            with open(config_path, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception as e:
            logging.error(f"Erro ao ler config {config_path}: {e}")
            return {}

    def init_window(self):
        """Configura a janela conforme 'window' no config."""
        w_conf = self.config.get("window", {})
        width = w_conf.get("width", 640)
        height = w_conf.get("height", 480)
        self.setFixedSize(width, height)

        self.setWindowTitle(w_conf.get("title", "L2 Updater"))

        # Frameless
        if w_conf.get("frameless", False):
            self.setWindowFlags(Qt.FramelessWindowHint)

        # Sempre no topo
        if w_conf.get("alwaysOnTop", False):
            self.setWindowFlags(self.windowFlags() | Qt.WindowStaysOnTopHint)

        self.setAttribute(Qt.WA_TranslucentBackground, True)

    def init_widgets(self):
        """Cria e posiciona widgets."""
        # === BACKGROUND LABEL ===
        self.background_label = QLabel(self)
        b_conf = self.config.get("background", {})
        bg_width = b_conf.get("width", self.width())
        bg_height = b_conf.get("height", self.height())
        self.background_label.setGeometry(0, 0, bg_width, bg_height)
        image_path = b_conf.get("image_path", "")
        self.load_background_image(image_path, b_conf.get("scale_mode", "fill"))

        # === PROGRESS BAR ===
        pb_conf = self.config.get("progress_bar", {})
        self.progress_bar = QProgressBar(self)
        self.progress_bar.setGeometry(
            pb_conf.get("x", 260),
            pb_conf.get("y", 255),
            pb_conf.get("width", 220),
            pb_conf.get("height", 20)
        )
        self.progress_bar.setStyleSheet(pb_conf.get("style", "background: transparent;"))

        # === PROGRESS LABEL ===
        pl_conf = self.config.get("progress_label", {})
        default_text = pl_conf.get("text", "Verificando atualizações...")
        self.progress_label_max_chars = pl_conf.get("max_characters", 40)
        self.progress_label = TransparentLabel(default_text, self)
        self.progress_label.setGeometry(
            pl_conf.get("x", 270),
            pl_conf.get("y", 225),
            pl_conf.get("width", 190),
            pl_conf.get("height", 80)
        )
        style_label = pl_conf.get("style", "color: white; background: transparent;")
        self.progress_label.setStyleSheet(style_label)
        # Seta o texto inicial através do nosso método de truncar
        self.set_progress_label_text(default_text)

        # === DOWNLOAD BUTTON ===
        db_conf = self.config.get("download_button", {})
        self.download_button = QPushButton(db_conf.get("text", "Download System"), self)
        self.download_button.setGeometry(
            db_conf.get("x", 245),
            db_conf.get("y", 380),
            db_conf.get("width", 150),
            db_conf.get("height", 30)
        )
        self.download_button.setStyleSheet(db_conf.get("style", "background: transparent;"))
        self.download_button.clicked.connect(self.download_full_system)
        self.download_button.hide()

        # === CLOSE BUTTON ===
        cb_conf = self.config.get("close_button", None)
        if cb_conf:
            self.close_button = QPushButton("", self)
            x = cb_conf.get("x", 610)
            y = cb_conf.get("y", 5)
            w = cb_conf.get("width", 24)
            h = cb_conf.get("height", 24)

            self.close_button.setGeometry(x, y, w, h)
            icon_path = cb_conf.get("icon_path", "")
            if icon_path:
                icon_full_path = self.resolve_path(icon_path)
                from PyQt5.QtGui import QIcon, QPixmap
                pix = QPixmap(icon_full_path)
                if not pix.isNull():
                    btn_icon = QIcon(pix)
                    self.close_button.setIcon(btn_icon)
                    # Força o ícone a caber exatamente em w×h
                    self.close_button.setIconSize(QSize(w, h))  # <--

            style_button = cb_conf.get("style", "")
            if style_button:
                self.close_button.setStyleSheet(style_button)

            self.close_button.clicked.connect(self.close)


    def resolve_path(self, relative_path):
        """
        Retorna o caminho absoluto considerando se está empacotado ou não (PyInstaller).
        """
        base_path = os.path.dirname(__file__)
        if getattr(sys, 'frozen', False):
            base_path = sys._MEIPASS
        return os.path.join(base_path, relative_path)

    def load_background_image(self, image_path, scale_mode="fill"):
        """Carrega e redimensiona a imagem de fundo."""
        if not image_path:
            logging.warning("No background image defined.")
            return

        full_img_path = self.resolve_path(image_path)
        pixmap = QPixmap(full_img_path)
        if pixmap.isNull():
            logging.error(f"Failed to load background image: {full_img_path}")
            return

        if scale_mode == "fill":
            scaled = pixmap.scaled(self.background_label.width(), self.background_label.height())
            self.background_label.setPixmap(scaled)
        elif scale_mode == "keep_aspect":
            scaled = pixmap.scaled(
                self.background_label.width(),
                self.background_label.height(),
                Qt.KeepAspectRatio,
                Qt.SmoothTransformation
            )
            self.background_label.setPixmap(scaled)
        else:
            self.background_label.setPixmap(pixmap)

    def start_update(self):
        """Consulta a URL do servidor, baixa o JSON de atualização e processa os arquivos."""
        server_conf = self.config.get("server", {})
        json_url = server_conf.get("update_json_url", "")
        if not json_url:
            self.progress_label.setText("No update URL defined in config.")
            logging.error("No update URL defined in config.")
            return

        self.progress_label.setText("Baixando atualizações...")

        try:
            response = requests.get(json_url)
            logging.info("JSON URL response status: %s", response.status_code)
            response.raise_for_status()
            data = response.json()
            logging.info("JSON data: %s", data)

            self.system_paths = [p.lower() for p in data.get("system_paths", [])]
            self.external_paths = [p.lower() for p in data.get("external_paths", [])]
            self.files_info = data.get("files", [])
            self.full_system_url = data.get("full_system_url", "")

            l2_exe_path = os.path.join(os.getcwd(), "l2.exe")
            current_dir = os.path.basename(os.getcwd()).lower()

            if not os.path.exists(l2_exe_path) or current_dir not in self.system_paths:
                self.base_dir = os.path.join(os.getcwd(), self.system_paths[0])
                os.makedirs(self.base_dir, exist_ok=True)
                logging.info("Created base directory for the entire system: %s", self.base_dir)
            else:
                self.base_dir = os.getcwd()

            self.updated_files = []
            for file_info in self.files_info:
                self.process_file(file_info, current_dir)

            self.progress_label.setText("Updates completed.")
            self.start_game()
        except Exception as e:
            self.progress_label.setText("Failed to get update information.")
            logging.error("Error getting update information: %s", e)

        if self.config.get("registry_setup", False):
            self.setup_registry()

    def set_progress_label_text(self, text: str):
        """Trunca o texto se exceder self.progress_label_max_chars."""
        if len(text) > self.progress_label_max_chars:
            text = text[:self.progress_label_max_chars] + "..."
        self.progress_label.setText(text)

    def process_file(self, file_info, current_dir):
        """Verifica se o arquivo precisa ser baixado, baixa e extrai se necessário."""
        file_name = file_info["fileName"]
        file_sha1 = file_info["SHA1"]
        file_url = file_info["URL_LINK"]
        logging.debug("Processing file: %s", file_name)

        file_name_lower = file_name.lower()
        is_external = any(ext_path in file_name_lower for ext_path in self.external_paths)

        if is_external:
            if current_dir in self.system_paths:
                local_file_path = os.path.join(
                    os.path.dirname(os.getcwd()),
                    os.path.dirname(file_name),
                    os.path.basename(file_url).split('?')[0]
                )
            else:
                local_file_path = os.path.join(
                    os.getcwd(),
                    os.path.dirname(file_name),
                    os.path.basename(file_url).split('?')[0]
                )
        else:
            local_file_path = os.path.join(
                self.base_dir,
                os.path.basename(file_url).split('?')[0]
            )

        local_dir = os.path.dirname(local_file_path)
        if not os.path.exists(local_dir):
            os.makedirs(local_dir)
            logging.info("Created directory: %s", local_dir)

        try:
            # Verificar hash local
            if os.path.exists(local_file_path):
                existing_sha = self.get_file_sha1(local_file_path)
                # Normaliza
                existing_sha = existing_sha.upper()
                expected_sha = file_sha1.upper()

                if existing_sha == expected_sha:
                    self.progress_label.setText(f"{file_name} is up to date.")
                    logging.info("%s is up to date. SHA1: %s", file_name, file_sha1)
                    self.updated_files.append(file_name)
                    return

            # Verificar ZIP extraído
            if local_file_path.endswith('.zip'):
                extracted_file_path = local_file_path.replace('.zip', '.utx')
                if os.path.exists(extracted_file_path):
                    extracted_sha = self.get_file_sha1(extracted_file_path).upper()
                    if extracted_sha == expected_sha:
                        return

            self.progress_label.setText(f"Downloading {file_name}...")
            logging.info("Downloading %s...", file_name)
            self.download_file(file_url, local_file_path)
            self.progress_label.setText(f"{file_name} downloaded.")
            logging.info("%s downloaded.", file_name)

            # Se for zip, extrair
            if local_file_path.endswith('.zip'):
                self.progress_label.setText(f"Extracting {file_name}...")
                self.extract_zip(local_file_path, local_dir)
                logging.info("%s extracted to %s.", file_name, local_dir)

        except Exception as e:
            logging.error("Erro ao processar arquivo %s: %s", file_name, e)

    def start_game(self):
        """Tenta iniciar o jogo (l2.bin)."""
        try:
            cmd = f'start "" "{self.base_dir}\\l2.bin" IP=127.0.0.1'
            logging.info("Starting game with command: %s", cmd)
            proc = subprocess.run(cmd, shell=True, check=True)
            if proc.returncode != 0:
                self.progress_label.setText("Error starting l2.bin.")
                logging.error("Error starting l2.bin.")
                self.terminate_processes()
            else:
                self.progress_label.setText("Game started successfully.")
                logging.info("Game started successfully.")
                QTimer.singleShot(1000, self.close)
        except subprocess.CalledProcessError as e:
            self.progress_label.setText(f"Failed to start game: {e}")
            logging.error("Failed to start game: %s", e)
            self.terminate_processes()

    def terminate_processes(self):
        """Finaliza processos l2.bin e l2.exe se estiverem rodando."""
        try:
            subprocess.run(["taskkill", "/F", "/IM", "l2.bin"], check=True, shell=True)
            subprocess.run(["taskkill", "/F", "/IM", "l2.exe"], check=True, shell=True)
            logging.info("Processos terminados.")
        except subprocess.CalledProcessError as e:
            self.progress_label.setText(f"Error terminating processes: {e}")
            logging.error("Error terminating processes: %s", e)

    def download_full_system(self):
        """Caso o usuário deseje baixar todo o system de uma só vez."""
        if not self.full_system_url:
            self.progress_label.setText("Full download URL not available.")
            logging.error("Full download URL not available.")
            return

        try:
            response = requests.get(self.full_system_url)
            response.raise_for_status()
            full_system_data = response.json()
            logging.info("Full system JSON data: %s", full_system_data)

            self.progress_label.setText("Baixando e atualizando sistema completo...")
            current_dir = os.path.basename(os.getcwd()).lower()
            l2_exe_path = os.path.join(os.getcwd(), "l2.exe")

            if not os.path.exists(l2_exe_path) or current_dir not in [
                p.lower() for p in full_system_data["system_paths"]
            ]:
                self.base_dir = os.path.join(os.getcwd(), full_system_data["system_paths"][0])
                os.makedirs(self.base_dir, exist_ok=True)
                logging.info("Created base directory for the entire system: %s", self.base_dir)
            else:
                self.base_dir = os.getcwd()

            self.updated_files = []
            for file_info in full_system_data.get("files", []):
                self.process_file(file_info, current_dir)

            self.progress_label.setText("Complete system downloaded and updated.")
            self.download_button.hide()
        except Exception as e:
            self.progress_label.setText("Failed to get full download information.")
            logging.error("Failed to get full download information: %s", e)

    def setup_registry(self):
        """Exemplo de configuração de chaves no registro do Windows."""
        try:
            location = wrg.HKEY_CURRENT_USER
            soft = wrg.OpenKeyEx(location, r"SOFTWARE\\")
            key_1 = wrg.CreateKey(soft, "Geeks")
            wrg.SetValueEx(key_1, "value One", 0, wrg.REG_SZ, "GeeksforGeeks is Best")
            wrg.SetValueEx(key_1, "value Two", 0, wrg.REG_SZ, "Participate in Technical Scripter")
            if key_1:
                wrg.CloseKey(key_1)

            # Registrar extensão .bin como exefile
            with wrg.CreateKey(wrg.HKEY_CLASSES_ROOT, r".bin") as key_bin:
                wrg.SetValue(key_bin, "", wrg.REG_SZ, "exefile")
                wrg.SetValueEx(key_bin, "Content Type", 0, wrg.REG_SZ, "application/x-msdownload")
                with wrg.CreateKey(key_bin, r"PersistentHandler") as key_ph:
                    wrg.SetValue(key_ph, "", wrg.REG_SZ, "{098f2470-bae0-11cd-b579-08002b30bfeb}")

            logging.info("Registry keys configured successfullyo.")
        except Exception as e:
            logging.error("Error configuring registry keys: %s", e)

    def get_file_sha1(self, file_path):
        """Calcula o hash SHA1 de um arquivo."""
        sha1 = hashlib.sha1()
        try:
            with open(file_path, 'rb') as file:
                while True:
                    data = file.read(65536)
                    if not data:
                        break
                    sha1.update(data)
            return sha1.hexdigest().upper()
        except Exception as e:
            logging.error("Error calculating SHA1 for %s: %s", file_path, e)
            return ""

    def download_file(self, url, file_path):
        """Faz o download de um arquivo e atualiza a barra de progresso."""
        try:
            logging.debug("Starting download: %s", url)
            response = requests.get(url, stream=True)
            response.raise_for_status()
            total_size = int(response.headers.get('content-length', 0))
            block_size = 1024

            self.progress_bar.setValue(0)
            self.progress_bar.setMaximum(total_size)

            logging.info("Downloading file from %s to %s", url, file_path)
            with open(file_path, 'wb') as file:
                for data in response.iter_content(block_size):
                    file.write(data)
                    current = self.progress_bar.value() + len(data)
                    self.progress_bar.setValue(current)
                    QApplication.processEvents()

            logging.info("Download completed: %s", file_path)
        except Exception as e:
            logging.error("Error downloading file %s: %s", url, e)

    def extract_zip(self, zip_path, extract_to):
        """Extrai um arquivo ZIP e remove o ZIP após extrair."""
        try:
            with zipfile.ZipFile(zip_path, 'r') as zip_ref:
                zip_ref.extractall(extract_to)
            logging.info("Complete extraction: %s", zip_path)
            os.remove(zip_path)
        except Exception as e:
            logging.error("Error extracting %s: %s", zip_path, e)
