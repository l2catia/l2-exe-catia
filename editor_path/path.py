import os
import hashlib
import json
import zipfile
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

# Listas padrão (podem ser editadas ou expandidas)
DEFAULT_SYSTEM_PATHS = ["System_en", "System_ru", "System"]
DEFAULT_EXTERNAL_PATHS = ["SysTextures", "Textures", "L2text", "Maps", 
                          "Sounds", "music", "StaticMeshes", "L2text_classic", 
                          "Animations"]

class ConfiguradorClient:
    def __init__(self, master):
        self.master = master
        self.master.title("Gerenciador de Arquivos L2")

        # Estrutura de dados que representará o nosso JSON
        self.config_data = {
            "ip": "127.0.0.1",
            "system_paths": DEFAULT_SYSTEM_PATHS.copy(),
            "external_paths": DEFAULT_EXTERNAL_PATHS.copy(),
            "files": [],
            "full_system_url": "https://exemplo.com/fullsystem.json"
        }

        # Diretório onde está este script
        self.script_folder = os.path.dirname(os.path.abspath(__file__))

        # Diretórios para PATH (arquivos fonte) e UPDATER (saída de zips)
        self.root_folder = os.path.join(self.script_folder, "PATH")
        self.updater_folder = os.path.join(self.script_folder, "UPDATER")

        # Certifica-se de criar as pastas se não existirem
        os.makedirs(self.root_folder, exist_ok=True)
        os.makedirs(self.updater_folder, exist_ok=True)

        # ------------------------------------------------------------------
        # SEÇÃO SUPERIOR: IP, URL GERAL, URL PREFIXO
        # ------------------------------------------------------------------
        frame_top = tk.Frame(self.master)
        frame_top.pack(padx=10, pady=5, fill="x")

        # Campo de IP
        tk.Label(frame_top, text="IP: ").pack(side="left")
        self.ip_entry = tk.Entry(frame_top, width=15)
        self.ip_entry.pack(side="left", padx=5)
        self.ip_entry.insert(0, self.config_data["ip"])

        # Campo de Full System URL
        tk.Label(frame_top, text="Full System URL: ").pack(side="left")
        self.fullsystem_entry = tk.Entry(frame_top, width=45)
        self.fullsystem_entry.pack(side="left", padx=5)
        self.fullsystem_entry.insert(0, self.config_data["full_system_url"])

        # Botão para atualizar IP e FullSystemURL
        self.btn_atualizar_ip_full = tk.Button(
            frame_top, text="Atualizar IP e URL",
            command=self.atualizar_ip_full
        )
        self.btn_atualizar_ip_full.pack(side="left", padx=5)

        # Campo de URL prefixo
        frame_prefix = tk.Frame(self.master)
        frame_prefix.pack(padx=10, pady=(0,5), fill="x")
        tk.Label(frame_prefix, text="URL padrão dos arquivos: ").pack(side="left")
        self.default_url_entry = tk.Entry(frame_prefix, width=60)
        self.default_url_entry.pack(side="left", padx=5)
        # Exemplo de valor inicial
        self.default_url_entry.insert(0, "https://meusite.com/updater")

        # Checkbutton: usar subpastas no link ou não
        self.var_include_subfolders = tk.BooleanVar(value=True)
        self.chk_subfolders = tk.Checkbutton(
            frame_prefix,
            text="Incluir subpastas no link?",
            variable=self.var_include_subfolders
        )
        self.chk_subfolders.pack(side="left", padx=5)

        # ------------------------------------------------------------------
        # BOTÕES DE SELEÇÃO, ATUALIZAÇÃO DE URL E REMOÇÃO
        # ------------------------------------------------------------------
        frame_btn = tk.Frame(self.master)
        frame_btn.pack(padx=10, pady=5, fill="x")

        # Botão para ler arquivos dentro de PATH e gerar a lista
        self.btn_selecionar_pasta = tk.Button(
            frame_btn, text="Selecionar Pasta (PATH)", 
            command=self.selecionar_pasta
        )
        self.btn_selecionar_pasta.pack(side="left", padx=5)

        # Botão para alterar URL de TODOS
        self.btn_aplicar_url_todos = tk.Button(
            frame_btn, text="URL => Todos",
            command=self.aplicar_url_todos
        )
        self.btn_aplicar_url_todos.pack(side="left", padx=5)

        # Botão para alterar URL dos SELECIONADOS
        self.btn_aplicar_url_selecionados = tk.Button(
            frame_btn, text="URL => Selecionados",
            command=self.aplicar_url_selecionados
        )
        self.btn_aplicar_url_selecionados.pack(side="left", padx=5)

        # Botão para remover itens selecionados
        self.btn_remover_selecionados = tk.Button(
            frame_btn, text="Remover Selecionados",
            command=self.remover_selecionados
        )
        self.btn_remover_selecionados.pack(side="left", padx=5)

        # ------------------------------------------------------------------
        # LISTAGEM DE ARQUIVOS (TREEVIEW)
        # ------------------------------------------------------------------
        self.frame_arquivos = tk.LabelFrame(self.master, text="Arquivos Encontrados")
        self.frame_arquivos.pack(padx=10, pady=5, fill="both", expand=True)

        # Treeview com colunas: Nome do Arquivo, SHA1, URL_LINK
        self.tree = ttk.Treeview(
            self.frame_arquivos, 
            columns=("filename","sha1","url_link"), 
            show="headings", 
            height=15
        )
        self.tree.heading("filename", text="Nome do Arquivo")
        self.tree.heading("sha1", text="SHA1")
        self.tree.heading("url_link", text="URL_LINK")

        self.tree.column("filename", width=220)
        self.tree.column("sha1", width=230)
        self.tree.column("url_link", width=300)

        self.tree.pack(side="left", fill="both", expand=True)

        # Barra de rolagem vertical
        self.scrollbar = ttk.Scrollbar(self.frame_arquivos, orient="vertical", command=self.tree.yview)
        self.scrollbar.pack(side="right", fill="y")
        self.tree.configure(yscroll=self.scrollbar.set)

        # Botão para editar o item selecionado (URL_LINK) individualmente
        self.btn_editar_url = tk.Button(self.master, text="Editar URL Selecionado", command=self.editar_url_item)
        self.btn_editar_url.pack(pady=5)

        # ------------------------------------------------------------------
        # BOTÕES DE GERAR ARQUIVOS
        # ------------------------------------------------------------------
        frame_gerar = tk.Frame(self.master)
        frame_gerar.pack(padx=10, pady=5, fill="x")

        self.btn_gerar_sem_zip = tk.Button(frame_gerar, text="Gerar Sem Compactar", command=self.gerar_sem_compactar)
        self.btn_gerar_sem_zip.pack(side="left", padx=5)

        self.btn_gerar_zip = tk.Button(frame_gerar, text="Gerar Compactado (Zips)", command=self.gerar_compactado)
        self.btn_gerar_zip.pack(side="left", padx=5)

    # ----------------------------------------------------------------
    # FUNÇÕES AUXILIARES
    # ----------------------------------------------------------------

    def atualizar_ip_full(self):
        """
        Botão para atualizar IP e FullSystemURL no config_data.
        """
        self.config_data["ip"] = self.ip_entry.get()
        self.config_data["full_system_url"] = self.fullsystem_entry.get()
        messagebox.showinfo("Sucesso", "IP e FullSystemURL atualizados em config_data.")

    def selecionar_pasta(self):
        """
        - Limpa a lista de arquivos anterior.
        - Lê system_paths + external_paths dentro de PATH.
        - Para cada arquivo encontrado, calcula o SHA1 e gera o URL_LINK
          usando o prefixo default (se existir).
        - Se 'Incluir subpastas' estiver desmarcado, remove subpastas do link.
        - Atualiza a Treeview.
        """
        if not os.path.isdir(self.root_folder):
            # Tenta criar se não existir
            try:
                os.makedirs(self.root_folder, exist_ok=True)
            except Exception as e:
                messagebox.showerror("Erro", f"Não foi possível criar a pasta {self.root_folder}.\n{e}")
                return

        # Limpa a lista de arquivos e Treeview
        self.config_data["files"] = []
        for row in self.tree.get_children():
            self.tree.delete(row)

        # Lê o prefixo da Entry
        default_prefix = self.default_url_entry.get().rstrip("/")

        # Pastas que vamos varrer
        all_paths = self.config_data["system_paths"] + self.config_data["external_paths"]

        # Verifica se inclui subpastas no link ou não
        include_subfolders = self.var_include_subfolders.get()

        for folder in all_paths:
            full_folder_path = os.path.join(self.root_folder, folder)
            if not os.path.isdir(full_folder_path):
                # Se a pasta não existir, apenas ignora
                continue

            # Percorre todos os arquivos dentro daquela pasta
            for root, dirs, files in os.walk(full_folder_path):
                for f in files:
                    full_file_path = os.path.join(root, f)
                    # Caminho relativo a self.root_folder, para montar o "fileName"
                    rel_path = os.path.relpath(full_file_path, self.root_folder)
                    # Substituir barras para o formato Windows se quiser
                    rel_path_win = rel_path.replace("/", "\\")

                    # Calcula SHA1
                    sha1_hash = self.calcular_sha1(full_file_path)

                    # Monta o URL
                    if include_subfolders:
                        # prefixo + / + rel_path_unix
                        rel_path_unix = rel_path_win.replace("\\", "/")
                        file_url = f"{default_prefix}/{rel_path_unix}"
                    else:
                        # prefixo + / + nome do arquivo, sem pasta
                        file_url = f"{default_prefix}/{f}"

                    file_info = {
                        "fileName": rel_path_win,  # Ex: System_en\L2.bin
                        "SHA1": sha1_hash,
                        "URL_LINK": file_url
                    }
                    self.config_data["files"].append(file_info)

        # Preenche o Treeview
        for i, item in enumerate(self.config_data["files"]):
            # i será o "iid" do item para edição futura
            self.tree.insert("", "end", iid=i,
                             values=(item["fileName"], item["SHA1"], item["URL_LINK"]))

        messagebox.showinfo("Sucesso", "Arquivos listados com sucesso!")

    def calcular_sha1(self, file_path):
        """
        Lê o arquivo em blocos de 8192 bytes e calcula o SHA1.
        """
        sha1 = hashlib.sha1()
        try:
            with open(file_path, "rb") as f:
                while True:
                    data = f.read(8192)
                    if not data:
                        break
                    sha1.update(data)
            return sha1.hexdigest()
        except Exception as e:
            print(f"Erro ao calcular SHA1 de {file_path}: {e}")
            return ""

    # ----------------------------------------------------------------
    # FUNÇÕES PARA MANIPULAÇÃO DE URL (todos / selecionados) E REMOVER
    # ----------------------------------------------------------------

    def aplicar_url_todos(self):
        """
        Aplica o URL padrão (prefixo) em TODOS os arquivos da lista,
        incluindo ou não subpastas, dependendo da checkbox.
        """
        prefix = self.default_url_entry.get().rstrip("/")
        include_subfolders = self.var_include_subfolders.get()

        for i, file_info in enumerate(self.config_data["files"]):
            file_name_win = file_info["fileName"]  # ex: System_en\L2.bin
            rel_path_unix = file_name_win.replace("\\", "/")
            filename_only = os.path.basename(file_name_win)

            if include_subfolders:
                novo_url = f"{prefix}/{rel_path_unix}"
            else:
                novo_url = f"{prefix}/{filename_only}"

            file_info["URL_LINK"] = novo_url
            # Atualiza a Treeview
            self.tree.set(i, "url_link", novo_url)

        messagebox.showinfo("Sucesso", "URL padrão aplicado a todos os arquivos.")

    def aplicar_url_selecionados(self):
        """
        Aplica o URL padrão (prefixo) APENAS nos arquivos selecionados,
        incluindo ou não subpastas, dependendo da checkbox.
        """
        selection = self.tree.selection()
        if not selection:
            messagebox.showwarning("Atenção", "Nenhum item selecionado.")
            return

        prefix = self.default_url_entry.get().rstrip("/")
        include_subfolders = self.var_include_subfolders.get()

        for item_id in selection:
            i = int(item_id)
            file_name_win = self.config_data["files"][i]["fileName"]
            rel_path_unix = file_name_win.replace("\\", "/")
            filename_only = os.path.basename(file_name_win)

            if include_subfolders:
                novo_url = f"{prefix}/{rel_path_unix}"
            else:
                novo_url = f"{prefix}/{filename_only}"

            self.config_data["files"][i]["URL_LINK"] = novo_url
            self.tree.set(item_id, "url_link", novo_url)

        messagebox.showinfo("Sucesso", "URL padrão aplicado aos itens selecionados.")

    def remover_selecionados(self):
        """
        Remove do Treeview e do self.config_data["files"] todos os itens selecionados.
        """
        selection = self.tree.selection()
        if not selection:
            messagebox.showwarning("Atenção", "Nenhum item selecionado para remover.")
            return

        # Converter para lista e ordenar reverso, 
        # para não bagunçar os índices enquanto removemos
        ids_para_remover = sorted([int(i) for i in selection], reverse=True)

        for iid in ids_para_remover:
            # Remover do config_data
            del self.config_data["files"][iid]
            # Remover da Treeview
            self.tree.delete(iid)

        # Reatualizar os iids (pois agora os índices mudaram)
        # Limpamos e reinserimos
        self._rebuild_tree()

        messagebox.showinfo("Sucesso", "Arquivos selecionados removidos.")

    def _rebuild_tree(self):
        """
        Depois de remover itens, precisamos reconstruir o tree
        para manter iid = índice do arquivo em config_data["files"].
        """
        # Apagar tudo
        for row in self.tree.get_children():
            self.tree.delete(row)
        # Recriar
        for i, item in enumerate(self.config_data["files"]):
            self.tree.insert("", "end", iid=i,
                             values=(item["fileName"], item["SHA1"], item["URL_LINK"]))

    # ----------------------------------------------------------------
    # EDITAR URL ITEM (individual)
    # ----------------------------------------------------------------
    def editar_url_item(self):
        """
        Permite editar o URL_LINK do item selecionado no Treeview (um por vez).
        """
        selection = self.tree.selection()
        if not selection:
            messagebox.showwarning("Atenção", "Nenhum item selecionado.")
            return

        # Pega o primeiro item selecionado
        item_id = selection[0]
        index = int(item_id)  # pois usamos 'i' como iid

        # Cria uma janela popup para editar o URL
        edit_window = tk.Toplevel(self.master)
        edit_window.title("Editar URL_LINK")

        tk.Label(edit_window, text="Novo URL_LINK:").pack(padx=10, pady=5)
        url_entry = tk.Entry(edit_window, width=60)
        url_entry.pack(padx=10, pady=5)
        url_entry.insert(0, self.config_data["files"][index]["URL_LINK"])

        def salvar_url():
            novo_url = url_entry.get()
            self.config_data["files"][index]["URL_LINK"] = novo_url
            # Atualizar Treeview
            self.tree.set(item_id, "url_link", novo_url)
            edit_window.destroy()

        btn_salvar = tk.Button(edit_window, text="Salvar", command=salvar_url)
        btn_salvar.pack(pady=5)

    # ----------------------------------------------------------------
    # GERAR ARQUIVOS
    # ----------------------------------------------------------------

    def gerar_sem_compactar(self):
        """
        Gera apenas o JSON (config.json) na pasta PATH, sem compactar arquivos.
        """
        # Atualiza ip e full_system_url
        self.atualizar_ip_full()  # Se quiser atualizar automaticamente aqui

        output_path = os.path.join(self.root_folder, "config.json")
        try:
            with open(output_path, "w", encoding="utf-8") as f:
                json.dump(self.config_data, f, indent=2, ensure_ascii=False)
            messagebox.showinfo("Sucesso", f"Arquivo JSON gerado em:\n{output_path}")
        except Exception as e:
            messagebox.showerror("Erro", f"Não foi possível salvar o JSON.\n{e}")

    def gerar_compactado(self):
        """
        Gera o JSON e cria, dentro da pasta UPDATER, subpastas com
        arquivos ZIP separados (um ZIP por arquivo).
        Ao final, atualiza o URL_LINK de cada arquivo para o link do ZIP 
        e salva o config.json atualizado em UPDATER.
        
        Se "Incluir subpastas" estiver desmarcado, o link do ZIP é sem subpastas.
        
        Estrutura final em UPDATER:
          ├─ System_en
          │   ├─ L2.bin.zip
          │   ├─ ...
          ├─ System_ru
          │   ├─ ...
          └─ config.json  (com os URL_LINKs = link do zip)
        """
        # Atualiza ip e full_system_url
        self.atualizar_ip_full()

        # Precisamos definir qual prefixo de URL usaremos para apontar para os ZIPS.
        zip_prefix = self.default_url_entry.get().rstrip("/")
        include_subfolders = self.var_include_subfolders.get()

        # Para cada arquivo listado, cria um zip separado na pasta UPDATER
        # e atualiza o URL_LINK para apontar ao ZIP.
        for i, file_info in enumerate(self.config_data["files"]):
            rel_path_win = file_info["fileName"]  # ex: System_en\L2.bin
            rel_path_unix = rel_path_win.replace("\\", "/")

            # Caminho completo do arquivo original dentro de PATH
            full_src_path = os.path.join(self.root_folder, rel_path_unix)

            if not os.path.isfile(full_src_path):
                print(f"Arquivo não encontrado: {full_src_path}. Ignorando.")
                continue

            # Ex: System_en/L2.bin -> pasta = "System_en", arquivo = "L2.bin"
            folder_part = os.path.dirname(rel_path_unix)   # "System_en"
            file_part = os.path.basename(rel_path_unix)    # "L2.bin"

            # Cria a subpasta correspondente dentro de UPDATER, se estiver usando subpastas
            if include_subfolders and folder_part:
                target_subfolder = os.path.join(self.updater_folder, folder_part)
            else:
                # Se não inclui subpasta, vamos criar tudo direto em UPDATER
                target_subfolder = self.updater_folder

            os.makedirs(target_subfolder, exist_ok=True)

            # Nome do zip -> "L2.bin.zip"
            zip_name = file_part + ".zip"
            zip_full_path = os.path.join(target_subfolder, zip_name)

            # Cria o ZIP (contendo somente o arquivo atual)
            try:
                with zipfile.ZipFile(zip_full_path, "w", zipfile.ZIP_DEFLATED) as zf:
                    # No zip, vamos armazenar o arquivo com o nome base (sem subpastas)
                    zf.write(full_src_path, arcname=file_part)
            except Exception as e:
                print(f"Erro ao criar o zip de {full_src_path}: {e}")
                continue

            # Agora atualiza o URL_LINK no config_data para apontar ao ZIP
            if include_subfolders and folder_part:
                # URL final = zip_prefix + / + folder_part + / + zip_name
                zip_url = f"{zip_prefix}/{folder_part}/{zip_name}"
            else:
                # URL final sem subpastas
                zip_url = f"{zip_prefix}/{zip_name}"

            self.config_data["files"][i]["URL_LINK"] = zip_url

        # Finalmente, salva o config.json atualizado na pasta UPDATER
        json_path = os.path.join(self.updater_folder, "config.json")
        try:
            with open(json_path, "w", encoding="utf-8") as f:
                json.dump(self.config_data, f, indent=2, ensure_ascii=False)
            messagebox.showinfo("Sucesso", f"Zips criados e config.json gerado em:\n{json_path}")
        except Exception as e:
            messagebox.showerror("Erro", f"Não foi possível salvar o JSON em {json_path}.\n{e}")

def main():
    root = tk.Tk()
    app = ConfiguradorClient(root)
    root.mainloop()

if __name__ == "__main__":
    main()
