"""The smart playlist rule editor (Spec 31 §4.6).

A name; "Match all/any of these rules"; one row per rule (field, operator,
value, remove); Add rule; order; an optional limit; a live count of matching
songs; OK and Cancel. The operator list and the value editor follow the field
(Spec 31 §4.2 table). Opening a playlist and pressing OK with no change gives
back an equal playlist, id included.
"""

from __future__ import annotations

import uuid
from collections.abc import Callable

from PyQt6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QSpinBox,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

from album_builder.domain.smart_playlist import (
    DATE_FIELDS,
    MAX_DAYS,
    MAX_LIMIT,
    MAX_NUMBER,
    NUMBER_FIELDS,
    TEXT_FIELDS,
    Field,
    Op,
    Order,
    Rule,
    SmartPlaylist,
    ops_for,
)
from album_builder.i18n import N_, tr

_FIELD_NAMES = {
    Field.TITLE: N_("Title"),
    Field.ARTIST: N_("Artist"),
    Field.ALBUM_ARTIST: N_("Album artist"),
    Field.ALBUM: N_("Album"),
    Field.COMPOSER: N_("Composer"),
    Field.GENRE: N_("Genre"),
    Field.YEAR: N_("Year"),
    Field.DURATION: N_("Length"),
    Field.PLAYS: N_("Plays"),
    Field.DATE_ADDED: N_("Date added"),
    Field.LAST_PLAYED: N_("Last played"),
    Field.FAVOURITE: N_("Favourite"),
}
_OP_NAMES = {
    Op.CONTAINS: N_("contains"),
    Op.NOT_CONTAINS: N_("does not contain"),
    Op.IS: N_("is"),
    Op.IS_NOT: N_("is not"),
    Op.STARTS_WITH: N_("starts with"),
    Op.GT: N_("is more than"),
    Op.LT: N_("is less than"),
    Op.IN_LAST_DAYS: N_("is in the last"),
    Op.NOT_IN_LAST_DAYS: N_("is not in the last"),
}

# Value editor kinds, which are also the stacked widget's page indexes:
# RuleRow adds its pages in this order, and reads a page index as a kind.
_TEXT, _NUMBER, _DAYS, _DURATION, _YES_NO = range(5)


def _kind(field: Field) -> int:
    if field is Field.DURATION:
        return _DURATION
    if field in TEXT_FIELDS:
        return _TEXT
    if field in NUMBER_FIELDS:
        return _NUMBER
    if field in DATE_FIELDS:
        return _DAYS
    return _YES_NO


def _spin(low: int, high: int, name: str, suffix: str = "") -> QSpinBox:
    box = QSpinBox()
    box.setRange(low, high)
    box.setAccessibleName(name)
    if suffix:
        box.setSuffix(suffix)
    return box


class RuleRow(QWidget):
    """One rule: field, operator, a value editor that follows the field, remove."""

    def __init__(self, rule: Rule, on_change: Callable[[], None],
                 on_remove: Callable[[RuleRow], None]) -> None:
        super().__init__()
        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)

        self.field_combo = QComboBox()
        self.field_combo.setAccessibleName(tr("Rule field"))
        for field, name in _FIELD_NAMES.items():
            self.field_combo.addItem(tr(name), field)
        self.op_combo = QComboBox()
        self.op_combo.setAccessibleName(tr("Rule operator"))

        self._text = QLineEdit()
        self._text.setAccessibleName(tr("Rule text"))
        self._number = _spin(0, MAX_NUMBER, tr("Rule number"))
        self._days = _spin(1, MAX_DAYS, tr("Rule days"), tr(" days"))
        self._minutes = _spin(0, MAX_NUMBER // 60, tr("Rule minutes"), tr(" min"))
        self._seconds = _spin(0, 59, tr("Rule seconds"), tr(" s"))
        duration = QWidget()
        d_layout = QHBoxLayout(duration)
        d_layout.setContentsMargins(0, 0, 0, 0)
        d_layout.addWidget(self._minutes)
        d_layout.addWidget(self._seconds)
        self._yes_no = QComboBox()
        self._yes_no.setAccessibleName(tr("Rule yes or no"))
        self._yes_no.addItem(tr("Yes"), True)
        self._yes_no.addItem(tr("No"), False)

        self._values = QStackedWidget()
        for page in (self._text, self._number, self._days, duration, self._yes_no):
            self._values.addWidget(page)

        remove = QPushButton(tr("Remove"))
        remove.setAccessibleName(tr("Remove rule"))
        remove.clicked.connect(lambda: on_remove(self))

        for w in (self.field_combo, self.op_combo):
            layout.addWidget(w)
        layout.addWidget(self._values, 1)
        layout.addWidget(remove)

        self._load(rule)
        # Connected before on_change, so the count is taken after the
        # operator list and value editor have followed the new field.
        self.field_combo.currentIndexChanged.connect(self._on_field_changed)
        for signal in (self.field_combo.currentIndexChanged, self.op_combo.currentIndexChanged,
                       self._text.textChanged, self._number.valueChanged,
                       self._days.valueChanged, self._minutes.valueChanged,
                       self._seconds.valueChanged, self._yes_no.currentIndexChanged):
            signal.connect(on_change)

    def field(self) -> Field:
        return self.field_combo.currentData()

    def value_widget(self, field: Field) -> QWidget:
        """The editor a field's value is typed into (tests, and focus)."""
        return self._values.widget(_kind(field))

    def rule(self) -> Rule:
        field = self.field()
        kind = _kind(field)
        if kind == _TEXT:
            value: str | int | bool = self._text.text()
        elif kind == _NUMBER:
            value = self._number.value()
        elif kind == _DAYS:
            value = self._days.value()
        elif kind == _DURATION:
            value = self._minutes.value() * 60 + self._seconds.value()
        else:
            value = bool(self._yes_no.currentData())
        return Rule(field, self.op_combo.currentData(), value)

    def _load(self, rule: Rule) -> None:
        self.field_combo.setCurrentIndex(self.field_combo.findData(rule.field))
        self._fill_ops(rule.field, rule.op)
        kind = _kind(rule.field)
        self._values.setCurrentIndex(kind)
        if kind == _TEXT:
            self._text.setText(str(rule.value))
        elif kind == _NUMBER:
            self._number.setValue(int(rule.value))
        elif kind == _DAYS:
            self._days.setValue(int(rule.value))
        elif kind == _DURATION:
            self._minutes.setValue(int(rule.value) // 60)
            self._seconds.setValue(int(rule.value) % 60)
        else:
            self._yes_no.setCurrentIndex(self._yes_no.findData(bool(rule.value)))

    def _fill_ops(self, field: Field, keep: Op | None) -> None:
        """List the operators that fit `field`; keep `keep` if it still fits."""
        self.op_combo.blockSignals(True)
        self.op_combo.clear()
        for op in ops_for(field):
            self.op_combo.addItem(tr(_OP_NAMES[op]), op)
        index = self.op_combo.findData(keep)
        self.op_combo.setCurrentIndex(max(index, 0))
        self.op_combo.blockSignals(False)

    def _on_field_changed(self) -> None:
        field = self.field()
        old_kind = self._values.currentIndex()
        self._fill_ops(field, self.op_combo.currentData())
        if _kind(field) != old_kind:
            # The old value does not fit the new field: start from a default.
            self._load(Rule(field, self.op_combo.currentData(), _default_value(field)))


def _default_value(field: Field) -> str | int | bool:
    kind = _kind(field)
    if kind == _TEXT:
        return ""
    if kind == _DAYS:
        return 30
    if kind == _YES_NO:
        return True
    return 0


class SmartPlaylistDialog(QDialog):
    def __init__(self, existing: SmartPlaylist | None,
                 count: Callable[[SmartPlaylist], int], parent=None) -> None:
        super().__init__(parent)
        self._existing = existing
        self._count = count
        self._id = existing.id if existing is not None else uuid.uuid4().hex
        self._ready = False  # rows built before the count line exist skip _refresh
        self.setWindowTitle(tr("Edit smart playlist") if existing else tr("New smart playlist"))
        layout = QVBoxLayout(self)

        name_row = QHBoxLayout()
        name_row.addWidget(QLabel(tr("Name:")))
        self.name_edit = QLineEdit(existing.name if existing else "")
        self.name_edit.setAccessibleName(tr("Smart playlist name"))
        name_row.addWidget(self.name_edit, 1)
        layout.addLayout(name_row)

        # Whole sentences, not "Match [all] of these rules" in pieces: word
        # order differs between languages.
        self.match_combo = QComboBox()
        self.match_combo.setAccessibleName(tr("Match all or any rules"))
        self.match_combo.addItem(tr("Match all of these rules"), True)
        self.match_combo.addItem(tr("Match any of these rules"), False)
        if existing is not None and not existing.match_all:
            self.match_combo.setCurrentIndex(1)
        layout.addWidget(self.match_combo)

        self.rule_rows: list[RuleRow] = []
        self._rules_box = QVBoxLayout()
        layout.addLayout(self._rules_box)
        rules = existing.rules if existing is not None else (Rule(Field.TITLE, Op.CONTAINS, ""),)
        for rule in rules:
            self._add_row(rule)
        self.btn_add_rule = QPushButton(tr("Add rule"))
        self.btn_add_rule.setAccessibleName(tr("Add rule"))
        self.btn_add_rule.clicked.connect(
            lambda: self._add_row(Rule(Field.TITLE, Op.CONTAINS, "")))
        layout.addWidget(self.btn_add_rule)

        order_row = QHBoxLayout()
        order_row.addWidget(QLabel(tr("Order by")))
        self.order_combo = QComboBox()
        self.order_combo.setAccessibleName(tr("Order by"))
        for field, name in _FIELD_NAMES.items():
            if field is not Field.FAVOURITE:
                self.order_combo.addItem(tr(name), field)
        order = existing.order if existing is not None else Order(Field.TITLE)
        self.order_combo.setCurrentIndex(self.order_combo.findData(order.by))
        self.descending_check = QCheckBox(tr("Descending"))
        self.descending_check.setChecked(order.descending)
        order_row.addWidget(self.order_combo)
        order_row.addWidget(self.descending_check)
        order_row.addStretch(1)
        layout.addLayout(order_row)

        limit_row = QHBoxLayout()
        self.limit_check = QCheckBox(tr("Limit to"))
        self.limit_spin = _spin(1, MAX_LIMIT, tr("Song limit"), tr(" songs"))
        limit = existing.limit if existing is not None else None
        self.limit_check.setChecked(limit is not None)
        self.limit_spin.setValue(limit if limit is not None else 25)
        self.limit_spin.setEnabled(limit is not None)
        self.limit_check.toggled.connect(self.limit_spin.setEnabled)
        limit_row.addWidget(self.limit_check)
        limit_row.addWidget(self.limit_spin)
        limit_row.addStretch(1)
        layout.addLayout(limit_row)

        self.count_label = QLabel()
        layout.addWidget(self.count_label)

        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        self.ok_button = buttons.button(QDialogButtonBox.StandardButton.Ok)
        layout.addWidget(buttons)

        for signal in (self.name_edit.textChanged, self.match_combo.currentIndexChanged,
                       self.order_combo.currentIndexChanged, self.descending_check.toggled,
                       self.limit_check.toggled, self.limit_spin.valueChanged):
            signal.connect(self._refresh)
        self._ready = True
        self._refresh()

    def result_playlist(self) -> SmartPlaylist:
        name = self.name_edit.text()
        # An untouched name comes back byte for byte, so OK with no change
        # returns an equal playlist even for a hand-edited " name ".
        if self._existing is None or name != self._existing.name:
            name = name.strip()
        return SmartPlaylist(
            id=self._id,
            name=name,
            match_all=bool(self.match_combo.currentData()),
            rules=tuple(row.rule() for row in self.rule_rows),
            order=Order(self.order_combo.currentData(), self.descending_check.isChecked()),
            limit=self.limit_spin.value() if self.limit_check.isChecked() else None,
        )

    def _add_row(self, rule: Rule) -> None:
        row = RuleRow(rule, self._refresh, self._remove_row)
        self.rule_rows.append(row)
        self._rules_box.addWidget(row)
        self._refresh()

    def _remove_row(self, row: RuleRow) -> None:
        self.rule_rows.remove(row)
        row.deleteLater()
        self._refresh()

    def _refresh(self) -> None:
        if not self._ready:
            return
        self.ok_button.setEnabled(bool(self.name_edit.text().strip()))
        n = self._count(self.result_playlist())
        self.count_label.setText(tr("{count} songs match", count=n))
