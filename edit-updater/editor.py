import sys
import json
from PyQt5 import QtWidgets, QtGui, QtCore
from PyQt5.QtWidgets import (
    QFileDialog,
    QColorDialog,
    QLineEdit,
    QLabel,
    QPushButton,
    QVBoxLayout,
    QHBoxLayout,
    QFormLayout,
    QMessageBox,
    QGroupBox
)

# Config inicial (pode carregar de um arquivo JSON real)
config_data = {
    "window": {
        "width": 640,
        "height": 480,
        "frameless": True,
        "alwaysOnTop": True,
        "title": "L2 Updater"
    },
    "background": {
        "image_path": "resources/images/spl1.png",
        "scale_mode": "fill"
    },
    "progress_bar": {
        "x": 160,
        "y": 415,
        "width": 320,
        "height": 20,
        "style": "background: transparent;"
    },
    "progress_label": {
        "text": "Checking for updates...",
        "x": 170,
        "y": 385,
        "width": 190,
        "height": 80,
        "style": "color: black; background: transparent;",
        "max_characters": 40
    },
    "download_button": {
        "text": "Download System",
        "x": 145,
        "y": 430,
        "width": 150,
        "height": 30,
        "style": "background: transparent;"
    },
    "close_button": {
        "text": "X",
        "x": 550,
        "y": 1,
        "width": 20,
        "height": 20,
        "icon_path": "resources/images/close.png",
        "style": "background: transparent;"
    },
    "registry_setup": True,
    "server": {
        "update_json_url": "https://pub-d5fe88f324d44d4195a78e48a11fa5d8.r2.dev/l2unknown.json"
    }
}


class DraggableLabel(QtWidgets.QLabel):
    """
    QLabel que pode ser arrastado com o mouse para ajustar x, y.
    """
    clicked = QtCore.pyqtSignal(object)  # Emite sinal quando clicado

    def __init__(self, parent=None, config_section=None, config_data=None):
        super().__init__(parent)
        self.setMouseTracking(True)
        self._is_dragging = False
        self._drag_offset = QtCore.QPoint()
        self.config_section = config_section
        self.config_data = config_data

        # Ajuste do conteúdo (imagem ou texto)
        if config_section == 'close_button':
            icon_path = self.config_data['close_button'].get('icon_path', '')
            if icon_path:
                pixmap = QtGui.QPixmap(icon_path)
                if not pixmap.isNull():
                    self.setPixmap(pixmap.scaled(
                        self.config_data['close_button']['width'],
                        self.config_data['close_button']['height'],
                        QtCore.Qt.KeepAspectRatio,
                        QtCore.Qt.SmoothTransformation
                    ))
                else:
                    self.setText(self.config_data['close_button'].get('text', 'X'))
            else:
                self.setText(self.config_data['close_button'].get('text', 'X'))
        elif config_section == 'background':
            image_path = self.config_data['background'].get('image_path', '')
            pixmap = QtGui.QPixmap(image_path)
            if not pixmap.isNull():
                self.setPixmap(pixmap.scaled(
                    self.config_data['window']['width'],
                    self.config_data['window']['height'],
                    QtCore.Qt.KeepAspectRatioByExpanding,
                    QtCore.Qt.SmoothTransformation
                ))
        else:
            # Exibe texto da seção, se for label ou etc.
            if 'text' in self.config_data.get(config_section, {}):
                self.setText(self.config_data[config_section]['text'])
            else:
                self.setText(config_section)

        self.update_position_from_config()

    def update_position_from_config(self):
        """ Ajusta a posição do label conforme x, y no config_data. """
        if self.config_section in self.config_data:
            x = self.config_data[self.config_section].get('x', 0)
            y = self.config_data[self.config_section].get('y', 0)
            self.move(x, y)

    def mousePressEvent(self, event):
        if event.button() == QtCore.Qt.LeftButton:
            self._is_dragging = True
            self._drag_offset = event.pos()
            # Emite sinal para notificar que foi clicado (selecionado)
            self.clicked.emit(self)
            event.accept()
        else:
            event.ignore()

    def mouseMoveEvent(self, event):
        if self._is_dragging:
            new_pos = self.mapToParent(event.pos() - self._drag_offset)
            self.config_data[self.config_section]['x'] = new_pos.x()
            self.config_data[self.config_section]['y'] = new_pos.y()
            self.move(new_pos)
            event.accept()
        else:
            event.ignore()

    def mouseReleaseEvent(self, event):
        if event.button() == QtCore.Qt.LeftButton:
            self._is_dragging = False
            event.accept()
        else:
            event.ignore()


class ImageEditor(QtWidgets.QMainWindow):
    def __init__(self, config_data):
        super().__init__()
        self.config_data = config_data

        # Ajusta janela inicial
        self.setFixedSize(1000, 600)
        self.setWindowTitle("Editor de Imagem - L2.EXE Updater")

        # Container central
        self.central_widget = QtWidgets.QWidget()
        self.setCentralWidget(self.central_widget)

        # Layout principal horizontal
        self.main_layout = QHBoxLayout(self.central_widget)

        # ============ PAINEL DE CONTROLE / PROPRIEDADES ============
        self.control_panel = QVBoxLayout()
        self.main_layout.addLayout(self.control_panel, stretch=0)

        #
        # 1) Grupo para propriedades de Window
        #
        self.window_group = QGroupBox("Propriedades da Window")
        self.window_form = QFormLayout()
        self.window_group.setLayout(self.window_form)

        self.input_win_title = QLineEdit(self.config_data['window'].get('title', ''))
        self.input_win_width = QLineEdit(str(self.config_data['window'].get('width', 640)))
        self.input_win_height = QLineEdit(str(self.config_data['window'].get('height', 480)))
        self.btn_apply_window = QPushButton("Aplicar Window")

        self.window_form.addRow("Title:", self.input_win_title)
        self.window_form.addRow("Width:", self.input_win_width)
        self.window_form.addRow("Height:", self.input_win_height)
        self.window_form.addRow(self.btn_apply_window)
        self.btn_apply_window.clicked.connect(self.apply_window_properties)

        self.control_panel.addWidget(self.window_group)

        #
        # 2) Grupo para propriedades do Elemento selecionado
        #
        self.element_group = QGroupBox("Propriedades do Elemento")
        self.element_form = QFormLayout()
        self.element_group.setLayout(self.element_form)

        self.input_x = QLineEdit("")
        self.input_y = QLineEdit("")
        self.input_width = QLineEdit("")
        self.input_height = QLineEdit("")
        self.input_text = QLineEdit("")  
        # Campo adicional para o icon_path do close_button
        self.input_icon_path = QLineEdit("")

        self.btn_apply_element = QPushButton("Aplicar Elemento")

        self.element_form.addRow("X:", self.input_x)
        self.element_form.addRow("Y:", self.input_y)
        self.element_form.addRow("Width:", self.input_width)
        self.element_form.addRow("Height:", self.input_height)
        self.element_form.addRow("Text:", self.input_text)
        self.element_form.addRow("Icon Path:", self.input_icon_path)
        self.element_form.addRow(self.btn_apply_element)

        self.btn_apply_element.clicked.connect(self.apply_element_properties)

        self.control_panel.addWidget(self.element_group)

        #
        # 3) Grupo para propriedades de Server (exemplo: update_json_url)
        #
        self.server_group = QGroupBox("Propriedades do Servidor")
        self.server_form = QFormLayout()
        self.server_group.setLayout(self.server_form)

        self.input_update_json_url = QLineEdit(self.config_data['server'].get('update_json_url', ''))
        self.btn_apply_server = QPushButton("Aplicar Server")

        self.server_form.addRow("update_json_url:", self.input_update_json_url)
        self.server_form.addRow(self.btn_apply_server)
        self.btn_apply_server.clicked.connect(self.apply_server_properties)

        self.control_panel.addWidget(self.server_group)

        #
        # Botões gerais de ação
        #
        self.btn_open_image = QPushButton("Abrir Imagem (Background)")
        self.btn_open_image.clicked.connect(self.abrir_imagem)
        self.control_panel.addWidget(self.btn_open_image)

        self.btn_color_picker = QPushButton("Escolher Cor (Close Button)")
        self.btn_color_picker.clicked.connect(self.escolher_cor)
        self.control_panel.addWidget(self.btn_color_picker)

        self.btn_finalizar = QPushButton("Finalizar (Gerar JSON)")
        self.btn_finalizar.clicked.connect(self.finalizar)
        self.control_panel.addWidget(self.btn_finalizar)

        self.control_panel.addStretch()

        # ============ ÁREA DE EDIÇÃO ============
        # Em vez de cor sólida, usar "none" ou "transparent" para ver o background atrás
        self.editor_area = QtWidgets.QWidget()
        self.editor_area.setStyleSheet("background-color: none;")
        self.editor_area.setFixedSize(640, 480)
        self.main_layout.addWidget(self.editor_area, stretch=0)

        self.editor_layout = QVBoxLayout(self.editor_area)
        self.editor_layout.setContentsMargins(0, 0, 0, 0)
        self.editor_layout.setSpacing(0)

        self.stack = QtWidgets.QStackedLayout()
        self.editor_layout.addLayout(self.stack)

        self.canvas = QtWidgets.QFrame()
        self.canvas.setStyleSheet("background-color: transparent;")
        self.stack.addWidget(self.canvas)

        self.selected_label = None

        # ============ CRIAÇÃO DOS ELEMENTOS ============
        # 1) Background
        self.lbl_background = DraggableLabel(self.canvas, 'background', self.config_data)
        self.lbl_background.clicked.connect(self.on_element_clicked)
        self.lbl_background.setGeometry(0, 0, 640, 480)
        self.lbl_background.lower()
        self.lbl_background.show()

        # 2) Close button
        self.lbl_close_button = DraggableLabel(self.canvas, 'close_button', self.config_data)
        self.lbl_close_button.setFixedSize(
            self.config_data['close_button']['width'],
            self.config_data['close_button']['height']
        )
        self.lbl_close_button.clicked.connect(self.on_element_clicked)
        self.lbl_close_button.move(
            self.config_data['close_button']['x'],
            self.config_data['close_button']['y']
        )
        self.lbl_close_button.show()

        # 3) Progress bar
        self.lbl_progress_bar = DraggableLabel(self.canvas, 'progress_bar', self.config_data)
        self.lbl_progress_bar.setStyleSheet("background-color: rgba(0, 255, 0, 0.3);")
        self.lbl_progress_bar.setFixedSize(
            self.config_data['progress_bar']['width'],
            self.config_data['progress_bar']['height']
        )
        self.lbl_progress_bar.clicked.connect(self.on_element_clicked)
        self.lbl_progress_bar.move(
            self.config_data['progress_bar']['x'],
            self.config_data['progress_bar']['y']
        )
        self.lbl_progress_bar.show()

        # 4) Progress label
        self.lbl_progress_label = DraggableLabel(self.canvas, 'progress_label', self.config_data)
        self.lbl_progress_label.setStyleSheet("background-color: rgba(255, 255, 255, 0.3);")
        self.lbl_progress_label.setFixedSize(
            self.config_data['progress_label']['width'],
            self.config_data['progress_label']['height']
        )
        self.lbl_progress_label.clicked.connect(self.on_element_clicked)
        self.lbl_progress_label.move(
            self.config_data['progress_label']['x'],
            self.config_data['progress_label']['y']
        )
        self.lbl_progress_label.show()

        # 5) Download button
        self.lbl_download_button = DraggableLabel(self.canvas, 'download_button', self.config_data)
        self.lbl_download_button.setStyleSheet("background-color: rgba(0, 0, 255, 0.3);")
        self.lbl_download_button.setFixedSize(
            self.config_data['download_button']['width'],
            self.config_data['download_button']['height']
        )
        self.lbl_download_button.clicked.connect(self.on_element_clicked)
        self.lbl_download_button.move(
            self.config_data['download_button']['x'],
            self.config_data['download_button']['y']
        )
        self.lbl_download_button.show()

    # ======================== FUNÇÕES DE PROPRIEDADES ========================
    def on_element_clicked(self, label):
        """
        Quando clicamos em algum DraggableLabel, salvamos como 'selecionado'
        e preenchemos os campos de propriedades.
        """
        self.selected_label = label
        section = label.config_section
        if section in self.config_data:
            elem_conf = self.config_data[section]
            self.input_x.setText(str(elem_conf.get('x', 0)))
            self.input_y.setText(str(elem_conf.get('y', 0)))
            self.input_width.setText(str(elem_conf.get('width', '')))
            self.input_height.setText(str(elem_conf.get('height', '')))
            if 'text' in elem_conf:
                self.input_text.setText(str(elem_conf.get('text', '')))
            else:
                self.input_text.setText("")

            # Se for close_button, mostramos o icon_path
            if section == 'close_button':
                self.input_icon_path.setText(elem_conf.get('icon_path', ''))
            else:
                # Para outros elementos, deixamos em branco ou desabilitamos
                self.input_icon_path.setText("")
        else:
            self.input_x.setText("")
            self.input_y.setText("")
            self.input_width.setText("")
            self.input_height.setText("")
            self.input_text.setText("")
            self.input_icon_path.setText("")

    def apply_element_properties(self):
        """
        Aplica as mudanças do painel de propriedades ao elemento selecionado.
        """
        if not self.selected_label:
            return
        section = self.selected_label.config_section

        try:
            x = int(self.input_x.text())
            y = int(self.input_y.text())
            w = int(self.input_width.text())
            h = int(self.input_height.text())
        except ValueError:
            QMessageBox.warning(self, "Erro", "X, Y, Width e Height devem ser números inteiros.")
            return

        text = self.input_text.text()
        new_icon_path = self.input_icon_path.text()  # Novo campo para close_button

        # Atualiza config
        self.config_data[section]['x'] = x
        self.config_data[section]['y'] = y
        self.config_data[section]['width'] = w
        self.config_data[section]['height'] = h

        if 'text' in self.config_data[section]:
            self.config_data[section]['text'] = text

        # Atualiza a posição e tamanho visualmente
        self.selected_label.move(x, y)
        self.selected_label.setFixedSize(w, h)

        # Se tiver texto
        if 'text' in self.config_data[section]:
            self.selected_label.setText(text)

        # Se for o close_button, atualiza icon_path (caso seja preenchido)
        if section == 'close_button':
            self.config_data['close_button']['icon_path'] = new_icon_path
            if new_icon_path:
                pixmap = QtGui.QPixmap(new_icon_path)
                if not pixmap.isNull():
                    self.selected_label.setPixmap(pixmap.scaled(
                        w, h, QtCore.Qt.KeepAspectRatio,
                        QtCore.Qt.SmoothTransformation
                    ))
                else:
                    # Se o novo caminho for inválido, deixa o texto
                    self.selected_label.setText(text)
            else:
                # Sem icon_path, deixamos o texto
                self.selected_label.setText(text)

    def apply_window_properties(self):
        """
        Aplica mudanças feitas nos campos de Window (título, width, height).
        """
        title = self.input_win_title.text()
        try:
            w = int(self.input_win_width.text())
            h = int(self.input_win_height.text())
        except ValueError:
            QMessageBox.warning(self, "Erro", "Window width/height devem ser números inteiros.")
            return

        self.config_data['window']['title'] = title
        self.config_data['window']['width'] = w
        self.config_data['window']['height'] = h

        # Atualiza a área de preview
        self.editor_area.setFixedSize(w, h)

        # Redimensiona o pixmap do background, se existir
        bg_path = self.config_data['background'].get('image_path', '')
        if bg_path:
            pixmap = QtGui.QPixmap(bg_path)
            if not pixmap.isNull():
                pixmap = pixmap.scaled(
                    w, h,
                    QtCore.Qt.KeepAspectRatioByExpanding,
                    QtCore.Qt.SmoothTransformation
                )
                self.lbl_background.setPixmap(pixmap)
                self.lbl_background.setGeometry(0, 0, w, h)

        # Atualiza o título da janela
        self.setWindowTitle(title)

    def apply_server_properties(self):
        """
        Aplica as mudanças para o server (update_json_url).
        """
        new_url = self.input_update_json_url.text()
        self.config_data['server']['update_json_url'] = new_url
        QMessageBox.information(self, "Servidor", f"update_json_url atualizado para:\n{new_url}")

    # ======================== AÇÕES DOS BOTÕES ========================
    def abrir_imagem(self):
        file_path, _ = QFileDialog.getOpenFileName(self, "Selecionar Imagem", "", "Images (*.png *.jpg *.bmp)")
        if file_path:
            print("Caminho da imagem:", file_path)
            self.config_data['background']['image_path'] = file_path

            pixmap = QtGui.QPixmap(file_path)
            if pixmap.isNull():
                QtWidgets.QMessageBox.warning(self, "Erro", "Não foi possível carregar a imagem.")
                return

            w = self.config_data['window']['width']
            h = self.config_data['window']['height']
            pixmap = pixmap.scaled(w, h, QtCore.Qt.KeepAspectRatioByExpanding, QtCore.Qt.SmoothTransformation)

            self.lbl_background.setPixmap(pixmap)
            self.lbl_background.setGeometry(0, 0, w, h)
            self.lbl_background.lower()

    def escolher_cor(self):
        """
        Escolhe uma cor e aplica ao estilo do close_button.
        """
        color = QColorDialog.getColor()
        if color.isValid():
            estilo_atual = self.config_data['close_button'].get('style', '')
            nova_cor = f"color: {color.name()};"
            novo_estilo = f"{estilo_atual} {nova_cor}"
            self.config_data['close_button']['style'] = novo_estilo
            self.lbl_close_button.setStyleSheet(novo_estilo)

    def finalizar(self):
        """
        Gera o arquivo JSON final com as configurações atualizadas.
        """
        with open("config_final.json", "w", encoding='utf-8') as f:
            json.dump(self.config_data, f, indent=2, ensure_ascii=False)
        QtWidgets.QMessageBox.information(self, "Finalizar", "Configurações salvas em config_final.json")


def main():
    app = QtWidgets.QApplication(sys.argv)
    editor = ImageEditor(config_data)
    editor.show()
    sys.exit(app.exec_())


if __name__ == "__main__":
    main()
