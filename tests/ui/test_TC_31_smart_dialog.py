"""The smart playlist rule editor - Spec 31 §4.6 (TC-31-12)."""

from __future__ import annotations

from PyQt6.QtWidgets import (
    QAbstractButton,
    QAbstractSpinBox,
    QComboBox,
    QLineEdit,
    QWidget,
)

from album_builder.domain.smart_playlist import (
    DATE_OPS,
    TEXT_OPS,
    Field,
    Op,
    Order,
    Rule,
    SmartPlaylist,
)
from album_builder.ui.smart_playlist_dialog import SmartPlaylistDialog

EVERY_KIND = SmartPlaylist(
    id="abc123", name="Mixed", match_all=False,
    rules=(
        Rule(Field.GENRE, Op.IS_NOT, "Jazz"),
        Rule(Field.YEAR, Op.LT, 1990),
        Rule(Field.DURATION, Op.GT, 200),
        Rule(Field.LAST_PLAYED, Op.NOT_IN_LAST_DAYS, 45),
        Rule(Field.FAVOURITE, Op.IS, False),
    ),
    order=Order(Field.PLAYS, descending=True), limit=25,
)


def _ops(row) -> list[Op]:
    return [row.op_combo.itemData(i) for i in range(row.op_combo.count())]


def _pick(combo, value) -> None:
    combo.setCurrentIndex(combo.findData(value))


# Spec: TC-31-12
def test_operators_follow_the_field(qtbot) -> None:
    dlg = SmartPlaylistDialog(None, count=lambda pl: 0)
    qtbot.addWidget(dlg)
    dlg.btn_add_rule.click()
    row = dlg.rule_rows[-1]
    for field in (Field.TITLE, Field.GENRE):
        _pick(row.field_combo, field)
        assert _ops(row) == list(TEXT_OPS)
    _pick(row.field_combo, Field.DATE_ADDED)
    assert _ops(row) == list(DATE_OPS)
    _pick(row.field_combo, Field.FAVOURITE)
    assert _ops(row) == [Op.IS]


# Spec: TC-31-12
def test_ok_needs_a_name(qtbot) -> None:
    dlg = SmartPlaylistDialog(None, count=lambda pl: 0)
    qtbot.addWidget(dlg)
    assert not dlg.ok_button.isEnabled()
    dlg.name_edit.setText("   ")
    assert not dlg.ok_button.isEnabled()
    dlg.name_edit.setText("Mine")
    assert dlg.ok_button.isEnabled()


# Spec: TC-31-12
def test_unchanged_comes_back_equal(qtbot) -> None:
    seen: list[SmartPlaylist] = []
    dlg = SmartPlaylistDialog(EVERY_KIND, count=lambda pl: seen.append(pl) or 7)
    qtbot.addWidget(dlg)
    assert dlg.result_playlist() == EVERY_KIND
    assert "7" in dlg.count_label.text()
    assert seen[-1] == EVERY_KIND


# Spec: TC-31-12
def test_new_playlist_from_controls(qtbot) -> None:
    dlg = SmartPlaylistDialog(None, count=lambda pl: 0)
    qtbot.addWidget(dlg)
    dlg.name_edit.setText("  Old jazz ")
    row = dlg.rule_rows[0]
    _pick(row.field_combo, Field.GENRE)
    _pick(row.op_combo, Op.IS)
    row.value_widget(Field.GENRE).setText("Jazz")
    dlg.limit_check.setChecked(True)
    dlg.limit_spin.setValue(10)
    pl = dlg.result_playlist()
    assert pl.name == "Old jazz"
    assert pl.rules == (Rule(Field.GENRE, Op.IS, "Jazz"),)
    assert pl.limit == 10
    assert pl.match_all
    assert len(pl.id) == 32


# Spec: TC-31-12
def test_every_control_has_an_accessible_name(qtbot) -> None:
    dlg = SmartPlaylistDialog(EVERY_KIND, count=lambda pl: 0)
    qtbot.addWidget(dlg)
    controls = [w for w in dlg.findChildren(QWidget)
                if isinstance(w, QAbstractButton | QAbstractSpinBox | QComboBox | QLineEdit)
                and not isinstance(w.parent(), QAbstractSpinBox | QComboBox)]
    unnamed = [type(w).__name__ for w in controls if not w.accessibleName() and not
               (isinstance(w, QAbstractButton) and w.text())]
    assert unnamed == []
