import os
import sys
import logging
import ctypes
from PyQt5.QtWidgets import QApplication

from app.windows_privileges import ensure_admin_privileges
from app.updater_window import UpdaterWindow

LOGGING_ENABLED = True

def main():
    if LOGGING_ENABLED:
        logs_dir = os.path.join(os.getcwd(), 'logs')
        os.makedirs(logs_dir, exist_ok=True)
        log_file_path = os.path.join(logs_dir, 'updater.log')
        logging.basicConfig(
            filename=log_file_path,
            level=logging.DEBUG,
            format='%(asctime)s - %(levelname)s - %(message)s'
        )
        logging.info("Log active and configured in: %s", log_file_path)
    else:
        logging.basicConfig(level=logging.CRITICAL)

    if not ctypes.windll.shell32.IsUserAnAdmin():
        ensure_admin_privileges()
    else:
        logging.info("Starting L2 Updater application in administrator mode.")
        app = QApplication(sys.argv)

        # -- AQUI é o ponto crítico para acessar o config.json dentro do exe --
        if getattr(sys, 'frozen', False):
            # Se empacotado, buscar em _MEIPASS
            base_path = sys._MEIPASS
        else:
            # Se não empacotado, usar a pasta do script
            base_path = os.path.dirname(__file__)

        config_path = os.path.join(base_path, "config.json")

        # Agora passamos esse caminho explicitamente ao UpdaterWindow
        window = UpdaterWindow(config_path=config_path)
        window.show()
        sys.exit(app.exec_())

if __name__ == "__main__":
    main()
