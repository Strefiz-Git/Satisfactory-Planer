"""Janela para criar, alterar e apagar temas, com pré-visualização."""
from PySide6.QtCore import Qt, QUrl
from PySide6.QtGui import QColor, QDesktopServices
from PySide6.QtWidgets import (QColorDialog, QComboBox, QDialog, QFormLayout, QFrame,
                               QHBoxLayout, QLabel, QLineEdit, QMessageBox, QPushButton,
                               QScrollArea, QVBoxLayout, QWidget)

from .. import custom_themes, paths
from ..i18n import tr
from . import theme
from .widgets import label


def title_of(key: str) -> str:
    """Os temas da aplicação traduzem-se; o nome dado pelo utilizador não."""
    name = theme.NAMES[key]
    return name if key.startswith(custom_themes.PREFIX) else tr(name)


class ThemeEditor(QDialog):
    """Ao fechar, `chosen` é a chave do tema a usar (None: não mudar)."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle(tr("Criar tema"))
        self.chosen, self.colours, self.buttons = None, {}, {}
        custom_themes.load_all()                 # ficheiros copiados entretanto para a pasta
        self.base = QComboBox()
        for key in theme.NAMES:
            self.base.addItem(title_of(key), key)
        self.name = QLineEdit(placeholderText=tr("Nome do teu tema"))
        form = QFormLayout()
        form.addRow(tr("Começar a partir de"), self.base)
        form.addRow(tr("Nome"), self.name)
        for key, title in custom_themes.FIELDS.items():
            button = self.buttons[key] = QPushButton()
            button.clicked.connect(lambda _=False, k=key: self._pick(k))
            form.addRow(tr(title), button)
        self.warning = QLabel(objectName="warning", wordWrap=True)
        self.delete_button = QPushButton(tr("Apagar tema"))
        self.delete_button.clicked.connect(self._delete)
        folder = QPushButton(tr("Abrir pasta de temas"))
        folder.clicked.connect(self._open_folder)
        save = QPushButton(tr("Guardar e usar"), objectName="primary")
        save.clicked.connect(self._save)
        cancel = QPushButton(tr("Cancelar"))
        cancel.clicked.connect(self.reject)
        actions = QHBoxLayout()
        for button in (self.delete_button, folder, cancel, save):
            button.setAutoDefault(False)
            actions.addWidget(button)
        body = QWidget()
        content = QVBoxLayout(body)
        content.addLayout(form)
        content.addWidget(self._preview())
        area = QScrollArea(widgetResizable=True)         # com texto grande, desloca-se
        area.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        area.setWidget(body)
        layout = QVBoxLayout(self)
        layout.addWidget(area)
        layout.addWidget(self.warning)
        layout.addLayout(actions)
        screen = self.screen().availableGeometry()
        self.resize(min(theme.px(560), screen.width() - 32),
                    min(theme.px(620), screen.height() - 48))
        self.base.setCurrentIndex(self.base.findData(theme.current))
        self.base.currentIndexChanged.connect(self._start_from)
        self._start_from()

    def _preview(self) -> QFrame:
        self.preview = QFrame()
        self.name.setAccessibleName(tr("Nome do teu tema"))
        layout = QVBoxLayout(self.preview)
        layout.addWidget(label(tr("Pré-visualização"), "heading"))
        layout.addWidget(QLabel(tr("Texto normal")))
        layout.addWidget(label(tr("Texto secundário"), "muted"))
        layout.addWidget(QLineEdit(tr("Campo de texto")))
        layout.addWidget(QPushButton(tr("Calcular"), objectName="primary"))
        return self.preview

    def _start_from(self, *_):
        key = self.base.currentData()
        self.colours = {field: theme.PALETTES[key][field] for field in custom_themes.FIELDS}
        own = key.startswith(custom_themes.PREFIX)
        self.name.setText(theme.NAMES[key] if own else "")
        self.delete_button.setEnabled(own)
        self._refresh()

    def _pick(self, key: str):
        found = QColorDialog.getColor(QColor(self.colours[key]), self,
                                      tr(custom_themes.FIELDS[key]))
        if found.isValid():
            self.colours[key] = found.name()
            self._refresh()

    def _refresh(self):
        for key, button in self.buttons.items():
            colour = self.colours[key]
            ink = "#000000" if custom_themes.luminance(colour) > 0.18 else "#ffffff"
            button.setText(colour)
            button.setAccessibleName(f"{tr(custom_themes.FIELDS[key])}: {colour}")
            button.setStyleSheet(f"background: {colour}; color: {ink};")
        # a folha de estilos do tema em edição, só dentro da pré-visualização
        previous = theme.current
        theme.PALETTES["_preview"] = custom_themes.palette(self.colours)
        theme.apply("_preview")
        self.preview.setStyleSheet(theme.style())
        theme.apply(previous)
        del theme.PALETTES["_preview"]
        self.warning.setText(tr("O texto pode ler-se mal sobre estes fundos.")
                             if custom_themes.worst_contrast(self.colours) < 4.5 else "")

    def _confirm(self, question: str) -> bool:
        return QMessageBox.question(self, self.windowTitle(), question) == QMessageBox.Yes

    def _fail(self, message: str):
        QMessageBox.warning(self, self.windowTitle(), message)

    def _save(self):
        name = self.name.text().strip()
        problem = custom_themes.name_problem(name)
        if not problem and custom_themes.worst_contrast(self.colours) < 3:
            problem = tr("Assim o texto não se lê: afasta a cor do texto das cores de fundo.")
        if problem:
            return self._fail(problem)
        path = custom_themes.file_for(name)
        if path.exists() and not self._confirm(tr("Já existe «{name}». Substituir?",
                                                  name=path.name)):
            return
        try:
            self.chosen = custom_themes.save(name, self.colours)
        except OSError as error:
            return self._fail(tr("Não foi possível guardar o tema: {error}", error=error))
        self.accept()

    def _delete(self):
        key = self.base.currentData()
        if not self._confirm(tr("Apagar o tema «{name}»?", name=theme.NAMES[key])):
            return
        try:
            custom_themes.delete(key)
        except OSError as error:
            return self._fail(tr("Não foi possível apagar o tema: {error}", error=error))
        self.chosen = theme.DEFAULT if key == theme.current else theme.current
        self.accept()

    def _open_folder(self):
        try:
            folder = paths.resolve("themes_dir")
            folder.mkdir(parents=True, exist_ok=True)
        except OSError as error:
            return self._fail(tr("Não foi possível abrir a pasta: {error}", error=error))
        QDesktopServices.openUrl(QUrl.fromLocalFile(str(folder)))
