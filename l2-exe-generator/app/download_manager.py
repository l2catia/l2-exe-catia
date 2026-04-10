# app/download_manager.py
import os
import logging
import hashlib
import requests
import zipfile
from PyQt5.QtWidgets import QApplication

def get_file_sha1(file_path):
    """
    Calcula o hash SHA1 de um arquivo e retorna em maiúsculas.
    """
    sha1 = hashlib.sha1()
    try:
        with open(file_path, 'rb') as file:
            while True:
                data = file.read(65536)  # Ler em chunks de 64kb
                if not data:
                    break
                sha1.update(data)
        return sha1.hexdigest().upper()
    except Exception as e:
        logging.error("Error calculating SHA1 for %s: %s", file_path, e)
        return ""

def download_file(url, file_path, progress_bar=None):
    """
    Faz o download de um arquivo a partir de uma URL e salva em `file_path`.
    Se houver uma QProgressBar, atualiza durante o download.
    """
    try:
        logging.debug("Starting download: %s", url)
        response = requests.get(url, stream=True)
        response.raise_for_status()
        total_size = int(response.headers.get('content-length', 0))
        block_size = 1024

        if progress_bar is not None:
            progress_bar.setValue(0)
            progress_bar.setMaximum(total_size)

        logging.info("Downloading file from %s to %s", url, file_path)
        with open(file_path, 'wb') as file:
            for data in response.iter_content(block_size):
                file.write(data)
                if progress_bar is not None:
                    current = progress_bar.value() + len(data)
                    progress_bar.setValue(current)
                    QApplication.processEvents()

        logging.info("Download complete: %s", file_path)
    except Exception as e:
        logging.error("Error downloading file %s: %s", url, e)

def extract_zip(zip_path, extract_to):
    """
    Extrai um arquivo ZIP para a pasta `extract_to`.
    Remove o ZIP após extrair.
    """
    try:
        with zipfile.ZipFile(zip_path, 'r') as zip_ref:
            zip_ref.extractall(extract_to)
        logging.info("Complete extraction: %s", zip_path)
        os.remove(zip_path)  # Deleta o arquivo ZIP após a extração
    except Exception as e:
        logging.error("Error extracting %s: %s", zip_path, e)
