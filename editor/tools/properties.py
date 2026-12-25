from __future__ import annotations
from functools import partial
from typing import cast
from core.QtCore import *
from core.Enums import Prop, Facing, MIN_PULSE

import editor.theme as theme
from editor.circuit.catalog import CompItem, GateComp
from editor.circuit.commands import PropertyChangeCommand


def format_frequency(cycle_ps: int) -> str:
    """The frequency of a clock whose full cycle takes `cycle_ps` picoseconds"""
    hz = 1e12 / cycle_ps
    for unit, name in ((1e9, "GHz"), (1e6, "MHz"), (1e3, "kHz")):
        if hz >= unit:
            return f"{hz / unit:.4g} {name}"
    return f"{hz:.4g} Hz"


class PropertiesPanel(QWidget):
    MARGIN = 15    # Gap between the panel and the canvas corner

    def __init__(self, parent: QWidget, view: QWidget):
        """Floats inside `parent`, at the top-right corner of `view`"""
        super().__init__(parent)
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground)
        self.view = view
        view.installEventFilter(self)
        self.comp: CompItem|None = None
        self.labels: dict[Prop, QLabel] = {}
        self.widgets: dict[Prop, QWidget] = {}

        self.closetimer = QTimer()
        self.closetimer.setSingleShot(True)
        self.closetimer.timeout.connect(self.closeTab)
        self.closetimer.setInterval(30)

        # Opening waits a little, so that a click or a drag doesn't flash the panel
        self.opentimer = QTimer()
        self.opentimer.setSingleShot(True)
        self.opentimer.timeout.connect(self.openTab)
        self.opentimer.setInterval(150)

        self.slide = QPropertyAnimation(self, b"pos", self)
        self.slide.setDuration(120)
        self.slide.setEasingCurve(QEasingCurve.Type.OutCubic)

        self.buildUI()
        theme.theme_changed.connect(self.apply_theme)
        self.apply_theme()
        self.hide()

    def buildUI(self):
        self.setFixedWidth(200)    # Narrower than this hides the delay labels

        outer = QVBoxLayout(self)
        outer.setContentsMargins(12, 12, 12, 12)
        outer.setSpacing(10)

        # Title
        self.title = QLabel("Properties")
        self.title.setObjectName("title")
        outer.addWidget(self.title)

        # Divider
        line = QFrame()
        line.setFrameShape(QFrame.Shape.HLine)
        line.setStyleSheet("color: #555;")
        outer.addWidget(line)

        # Form
        form = QFormLayout()
        form.setSpacing(8)
        form.setLabelAlignment(Qt.AlignmentFlag.AlignLeft)

        # Properties
        # All compItems have "tag/label", "facing"

        # Tag Property
        self.labels[Prop.TAG] = QLabel("Tag:")
        tagUnEdit = QLineEdit("-")
        tagUnEdit.setReadOnly(True)
        self.widgets[Prop.TAG] = tagUnEdit

        self.labels[Prop.LABEL] = QLabel("Tag:")
        labelEdit = QLineEdit("-")
        labelEdit.returnPressed.connect(lambda: self.changeProperty(Prop.LABEL, labelEdit.text()))
        
        self.widgets[Prop.LABEL] = labelEdit

        # Facing Property
        self.labels[Prop.FACING] = QLabel("Facing:")
        facingCombo = QComboBox()
        facing_map = {
            Facing.EAST:  "East",
            Facing.SOUTH: "South",
            Facing.WEST:  "West",
            Facing.NORTH: "North",
        }
        for i, label in facing_map.items():
            facingCombo.addItem(label, i)

        facingCombo.currentIndexChanged.connect(partial(self.changeProperty, Prop.FACING))
        self.widgets[Prop.FACING] = facingCombo

        # Input Size Property
        self.labels[Prop.INPUTSIZE] = QLabel("No of Inputs:")
        inputSpinbox = QSpinBox()
        inputSpinbox.valueChanged.connect(partial(self.changeProperty, Prop.INPUTSIZE))
        self.widgets[Prop.INPUTSIZE] = inputSpinbox


        # Assembling Property Widgets
        for prop in self.widgets.keys():
            form.addRow(self.labels[prop], self.widgets[prop])

        outer.addLayout(form)

        # ── Timing & Clock section (visible only for INPUT/IN) ──────────
        self._clock_divider = QFrame()
        self._clock_divider.setFrameShape(QFrame.Shape.HLine)
        self._clock_divider.setStyleSheet("color: #555;")
        outer.addWidget(self._clock_divider)

        self._clock_section_label = QLabel("Timing & Clock")
        self._clock_section_label.setObjectName("sectionLabel")
        outer.addWidget(self._clock_section_label)

        clock_form = QFormLayout()
        clock_form.setSpacing(8)
        clock_form.setLabelAlignment(Qt.AlignmentFlag.AlignLeft)

        # Delays: shown in nanoseconds, stored in picoseconds
        pulse_tip = f", at least {MIN_PULSE / 1000} ns"
        for prop, name, minimum, tip in (
            (Prop.DELAY_PRIMARY, "Start Delay:", 1,         "Time before the clock's first flip"),
            (Prop.DELAY_HIGH,    "HIGH Delay:",  MIN_PULSE, "How long the signal stays HIGH" + pulse_tip),
            (Prop.DELAY_LOW,     "LOW Delay:",   MIN_PULSE, "How long the signal stays LOW" + pulse_tip),
        ):
            spin = QDoubleSpinBox()
            spin.setDecimals(3)
            spin.setSuffix(" ns")
            spin.setRange(minimum / 1000, 2_147_483.647)
            spin.setMinimumWidth(90)    # the long range would widen the box and squeeze the labels
            spin.setToolTip(tip)
            spin.valueChanged.connect(lambda ns, prop=prop: self.changeProperty(prop, round(ns * 1000)))
            self.labels[prop]  = QLabel(name)
            self.widgets[prop] = spin
            clock_form.addRow(self.labels[prop], spin)

        # The clock's own speed, worked out from HIGH and LOW (not the watch speed in the toolbar)
        self._clock_speed_label = QLabel("Clock speed:")
        self._clock_speed = QLabel("")
        self._clock_speed.setToolTip("1 / (HIGH + LOW): how fast this clock would run in real hardware")
        clock_form.addRow(self._clock_speed_label, self._clock_speed)

        outer.addLayout(clock_form)

        # Clock toggle
        self.labels[Prop.IS_CLOCK] = QLabel("")
        clockCheck = QCheckBox("Enable Clock Mode")
        clockCheck.setToolTip("Auto-toggles this input (sets gate.inputlimit = 0)")
        clockCheck.stateChanged.connect(
            lambda state: self.changeProperty(Prop.IS_CLOCK, state == Qt.CheckState.Checked.value)
        )
        self.widgets[Prop.IS_CLOCK] = clockCheck
        outer.addWidget(clockCheck)

        outer.addStretch()

    def apply_theme(self):
        colors = theme.get_theme()
        self.setStyleSheet(f"""
            PropertiesPanel {{
                background: {colors.secondary_bg.name()};
                border-radius: 8px;
            }}
            QLabel#title {{
                font-size: 13px;
                font-weight: bold;
                color: {colors.text.name()};
                padding-bottom: 4px;
            }}
            QLabel#sectionLabel {{
                font-size: 11px;
                font-weight: bold;
                color: {colors.text.name()};
                padding-top: 4px;
            }}
            QLabel {{
                color: {colors.text.name()};
                font-size: 11px;
            }}
            QSpinBox, QDoubleSpinBox {{
                background: {colors.primary_bg.name()};
                color: {colors.text.name()};
                border: 1px solid #555;
                border-radius: 4px;
                padding: 2px 4px;
            }}
            QSpinBox::up-button, QSpinBox::down-button,
            QDoubleSpinBox::up-button, QDoubleSpinBox::down-button {{
                width: 16px;
            }}
            QCheckBox {{
                color: {colors.text.name()};
                font-size: 11px;
                spacing: 6px;
            }}
        """)

    def on_theme_changed(self):
        self.apply_theme()
        self.update()

    def selectionChanged(self, selectedItems: list[QGraphicsItem]):
        """This function is called everytime the selectedItems list changes in the canvas/scene"""
        n = len(selectedItems)

        if n > 1 or n == 0:
            # None or multiple items selected
            if self.comp:
                self.closetimer.start()
        
        elif isinstance(selectedItems[0], CompItem):
            # Single CompItem selected
            da_comp = selectedItems[0]
            self.closetimer.stop()

            if self.comp:
                if self.comp is da_comp:
                    return
                self.comp.removePropertyChangedListener(self.updateTab)
            self.comp = da_comp
            self.comp.addPropertyChangedListener(self.updateTab)
            self.updateTab()
            if self.isHidden():
                self.opentimer.start()
    
    
    def openTab(self):
        if self.comp is None: return
        if QGuiApplication.mouseButtons() != Qt.MouseButton.NoButton:
            self.opentimer.start()    # Still dragging or box selecting, ask again later
            return
        
        corner = self.cornerPos()
        self.move(corner + QPoint(self.width() + self.MARGIN, 0))
        self.show()
        self.adjustSize()
        self.raise_()
        self.slide.setStartValue(self.pos())
        self.slide.setEndValue(corner)
        self.slide.start()

    def closeTab(self):
        self.opentimer.stop()
        if self.comp:
            self.comp.removePropertyChangedListener(self.updateTab)
        self.comp = None
        if self.isAncestorOf(QApplication.focusWidget()):
            self.view.setFocus()    # Give the keyboard back to the canvas
        self.hide()

    def cornerPos(self) -> QPoint:
        x = self.view.width() - self.width() - self.MARGIN
        return self.view.mapTo(self.parentWidget(), QPoint(x, self.MARGIN))

    def event(self, event):
        result = super().event(event)
        if event.type() == QEvent.Type.LayoutRequest:
            self.adjustSize()    # Different components have different numbers of rows
        return result

    def eventFilter(self, obj, event):
        if obj is self.view and event.type() == QEvent.Type.Resize:
            self.slide.stop()
            self.move(self.cornerPos())
        return super().eventFilter(obj, event)

    def updateTab(self):
        if self.comp is None: return

        # Setting and unhiding properties
        compProps = self.comp.getProperties()
        tag = compProps.get(Prop.TAG, None)
        if tag is None:
            tag = compProps.get(Prop.LABEL, None)
        
        self.title.setText(f"Properties: {tag}")

        # Show/hide the timing section divider and label together
        timing_props = {Prop.DELAY_PRIMARY, Prop.DELAY_HIGH, Prop.DELAY_LOW, Prop.IS_CLOCK}
        any_timing = any(p in compProps for p in timing_props)
        self._clock_divider.setVisible(any_timing)
        self._clock_section_label.setVisible(any_timing)

        is_clock = compProps.get(Prop.IS_CLOCK, False)
        self._clock_speed_label.setVisible(is_clock)
        self._clock_speed.setVisible(is_clock)
        if is_clock:
            self._clock_speed.setText(format_frequency(compProps[Prop.DELAY_HIGH] + compProps[Prop.DELAY_LOW]))

        for prop in self.widgets.keys():
            isVisible = (prop in compProps)
            self.widgets[prop].setVisible(isVisible)
            # Only show labels that are in the form (clock checkbox has an empty label)
            if prop in self.labels:
                self.labels[prop].setVisible(isVisible and bool(self.labels[prop].text()))

            if not isVisible:
                continue
            self.widgets[prop].blockSignals(True)
            match prop:
                case Prop.LABEL:
                    cprop = cast(str, compProps[prop])
                    widget = cast(QLineEdit, self.widgets[prop])
                    widget.setText(cprop)
                
                case Prop.INPUTSIZE:
                    cprop = cast(int, compProps[prop])
                    widget = cast(QSpinBox, self.widgets[prop])
                    widget.setValue(cprop)

                case Prop.FACING:
                    cprop = cast(Facing, compProps[prop])
                    widget = cast(QComboBox, self.widgets[prop])
                    widget.setCurrentIndex(cprop.value)

                case Prop.STATE:
                    cprop = compProps[prop]
                    widget = cast(QLabel, self.widgets[prop])
                    widget.setText("ON" if cprop else "OFF")

                case Prop.DELAY_PRIMARY | Prop.DELAY_HIGH | Prop.DELAY_LOW:
                    cprop = cast(int, compProps[prop])
                    widget = cast(QDoubleSpinBox, self.widgets[prop])
                    widget.setValue(cprop / 1000)

                case Prop.IS_CLOCK:
                    cprop = cast(bool, compProps[prop])
                    widget = cast(QCheckBox, self.widgets[prop])
                    widget.setChecked(cprop)

                case _:
                    cprop = compProps[prop]
                    widget = cast(QLabel, self.widgets[prop])
                    widget.setText(str(cprop))
            
            self.widgets[prop].blockSignals(False)


    def changeProperty(self, prop: Prop, value):
        if not self.comp: return
        
        cmd = PropertyChangeCommand(self.comp, prop, self.comp.getProperties()[prop], value)
        self.comp.cscene.undo_stack.push(cmd)
        
        # setProperty() automatically calls updateTab() using listener IF the property actually changed
        if not self.comp.setProperty(prop, value):
            self.updateTab()