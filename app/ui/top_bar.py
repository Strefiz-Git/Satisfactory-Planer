"""Topo numa só linha: modo, projeto, «Exportar», «Definições», nome e «Atalhos»."""
from PySide6.QtCore import QPoint, Qt
from PySide6.QtGui import QAction, QActionGroup, QKeySequence
from PySide6.QtWidgets import QComboBox, QLineEdit, QMenu, QSizePolicy, QToolButton

from .. import appearance
from ..i18n import tr
from .access import PROJECT_KEYS


class _Menu(QMenu):
    """Quando tem botão, abre sempre encostado a ele, sem depender do sistema."""

    button = None

    def showEvent(self, event):
        super().showEvent(event)
        if self.button:
            at = self.button.mapToGlobal(QPoint(0, self.button.height()))
            right = self.button.screen().availableGeometry().right()
            self.move(min(at.x(), right - self.width()), at.y())


def _menu(parent, title: str = "") -> QMenu:
    menu = _Menu(title, parent)
    menu.setObjectName("topMenu")
    return menu


class TopBar:
    def _toolbar(self):
        bar = self.top_bar = self.addToolBar(tr("Projeto"))
        bar.setMovable(False)
        bar.setContextMenuPolicy(Qt.PreventContextMenu)     # não se pode esconder o topo
        self.project_actions = []
        for title, slot in (("Novo", self.new_project), ("Abrir", self.open_project),
                            ("Guardar", self.save_project), ("Imagem PNG", self.export_png),
                            ("Texto", self.export_text),
                            ("Predefinições", self.edit_defaults)):
            action = QAction(tr(title), self)
            action.triggered.connect(slot)
            if title in PROJECT_KEYS:
                action.setShortcut(QKeySequence(PROJECT_KEYS[title]))
                action.setToolTip(f"{tr(title)} ({PROJECT_KEYS[title]})")
            self.project_actions.append(action)
        new, open_, save, png, text, defaults = self.project_actions
        self._hidden_choices()

        self.mode = QComboBox()
        for code, title in zip(appearance.MODES, (tr("Produtos"), tr("Energia"))):
            self.mode.addItem(title, code)
        self.mode.setCurrentIndex(self.mode.findData(appearance.load_mode()))
        self.mode.currentIndexChanged.connect(self._change_mode)
        self.mode.setAccessibleName(tr("Modo"))
        self.mode.setToolTip(tr("Modo"))
        bar.addWidget(self.mode)
        bar.addSeparator()
        bar.addActions([new, open_, save])
        export = _menu(self)
        export.addActions([png, text])
        self.export_button = self._menu_button(tr("Exportar"), export)
        # à esquerda do nome: junto à margem direita, os submenus abriam para a esquerda
        self.settings_menu = _menu(self)
        self.theme_menu = _menu(self, tr("Tema"))
        self.language_menu = _menu(self, tr("Língua"))
        self.scale_menu = _menu(self, tr("Tamanho do texto"))
        create = QAction(tr("Criar tema..."), self)
        create.triggered.connect(self.edit_themes)
        for menu in (self.theme_menu, create, None, self.language_menu, self.scale_menu, None,
                     defaults):
            if menu is None:
                self.settings_menu.addSeparator()
            elif isinstance(menu, QMenu):
                self.settings_menu.addMenu(menu)
            else:
                self.settings_menu.addAction(menu)
        self.settings_menu.aboutToShow.connect(self._fill_settings)
        self.settings_button = self._menu_button(tr("Definições"), self.settings_menu)
        bar.addSeparator()
        self.name = QLineEdit(self.project.name)
        self.name.setAccessibleName(tr("Nome do projeto"))
        self.name.setPlaceholderText(tr("Nome do projeto"))
        self.name.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        bar.addWidget(self.name)
        bar.addAction(self._help_action())
    def _menu_button(self, title: str, menu: QMenu) -> QToolButton:
        button = QToolButton(text=title)
        button.setObjectName("topMenuButton")
        button.setAccessibleName(title)
        button.setMenu(menu)
        menu.button = button
        button.setPopupMode(QToolButton.InstantPopup)
        self.top_bar.addWidget(button)
        return button

    def _hidden_choices(self):
        """As listas continuam a guardar e aplicar as escolhas; os menus só as acionam."""
        self._theme_box()
        self.theme_box.setAccessibleName(tr("Tema"))
        self.language_box = self._language_box()
        self.language_box.setAccessibleName(tr("Língua"))
        self._scale_box()
        for box in (self.theme_box, self.language_box, self.scale_box):
            box.setParent(self)
            box.hide()

    def _fill_settings(self):
        """Refeito a cada abertura: há temas novos e o valor atual aparece à direita."""
        for menu, box, title in ((self.theme_menu, self.theme_box, tr("Tema")),
                                 (self.language_menu, self.language_box, tr("Língua")),
                                 (self.scale_menu, self.scale_box, tr("Tamanho do texto"))):
            menu.setTitle(f"{title}: {box.currentText()}")
            menu.clear()
            group = QActionGroup(menu)
            for index in range(box.count()):
                action = menu.addAction(box.itemText(index))
                action.setCheckable(True)
                action.setChecked(index == box.currentIndex())
                group.addAction(action)
                action.triggered.connect(lambda _=False, b=box, i=index: b.setCurrentIndex(i))
