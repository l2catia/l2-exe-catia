# app/windows_privileges.py
import sys
import ctypes
import logging

def ensure_admin_privileges():
    """
    Se o usuário não for administrador, abre a UAC prompt.
    Se o usuário recusar, sai do programa.
    """
    try:
        ctypes.windll.shell32.ShellExecuteW(
            None, 
            "runas", 
            sys.executable, 
            " ".join(sys.argv), 
            None, 
            1
        )
    except Exception as e:
        logging.error("Error requesting elevated privileges: %s", e)
    finally:
        # Se chegou aqui, ou o user negou a UAC ou ocorreu erro
        sys.exit(1)
