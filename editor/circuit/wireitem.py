from __future__ import annotations
import math
from typing import cast, TYPE_CHECKING
from core.QtCore import *
from core.LogicCore import *
from core.Enums import EditorState

from editor.styles import Val
import editor.theme as theme
from . import wirepath

if TYPE_CHECKING:
    from .canvas import CircuitScene
    from .pins import PinItem, InputPin, OutputPin





class WireItem(QGraphicsPathItem):
    _COUNT = 1    # NO CONNECTION = ZERO (0)
    MINWALK = 2
    WIDTH = 3
    CLICK_WIDTH = 12    # How close a click must be, in scene units (full width)
    MARK_WIDTH = 9      # The highlight behind a selected branch
    DOT_RADIUS = 5      # Where branches split
    
    def __init__(self, beg: OutputPin, end: InputPin):
        super().__init__()

        # Behavior
        self.setFlags(GraphicsItemFlag.ItemIsSelectable)
        self.setZValue(-1)
        self._dirty = False
        # One wire item holds every branch of an output. These are the selected ones, None = all
        self._picked: set[InputPin] | None = None
        self._branches: dict[InputPin, QPainterPath] = {}
        self._routes: dict[InputPin, tuple[tuple, list[wirepath.Point]]] = {}    # pin -> (ends, path)
        self._dots: list[QPointF] = []
        self._lines: wirepath.LineMap | None = None    # The canvas's map, while this wire is in it
        self._click_area: QPainterPath | None = None

        beg.setWire(self)
        end.setWire(self)

        # Properties
        self._id = WireItem._COUNT
        self.source = beg
        self.supplies: list[InputPin] = [end]

        # Color animation – prevents strobe on fast oscillators
        self.current_color: QColor = theme.get_theme().signal_unknown
        self.color_anim = QVariantAnimation()
        self.color_anim.setDuration(Val.AnimSpeedWire)
        self.color_anim.valueChanged.connect(self._on_color_change)

        self.logicalConnect(beg, end)

        self._updateShape()

        WireItem._COUNT += 1
        theme.theme_changed.connect(self.updateState)
    
    @property
    def cscene(self): return cast('CircuitScene', self.scene())
    def getID(self):
        return self._id

    
    ## Properties Data
    def getData(self):
        return {}


    # Connection configuration
    @classmethod
    def logicalConnect(cls, outpin: OutputPin, inpin: InputPin):
        if inpin.logical and outpin.logical:
            u, i = inpin.logical
            logic.connect(u, outpin.logical, i)
    
    def _addSupply(self, pin: InputPin):
        """Doesn't update shape or connect logicals. Equivalent to:
        ```
        wire.supplies.append(pin); pin.setWire(wire)
        ```
        """
        pin.returnToGate(self.source.scene())
        self.supplies.append(pin)
        pin.setWire(self)
    
    def _cutSupply(self, pin: InputPin):
        """Doesn't update shape, disconnect logicals or remove wire when no supply is attached. Equivalent to:
        ```
        wire.supplies.remove(pin); pin.setWire(None)
        ```
        """
        self.supplies.remove(pin)
        pin.setWire(None)
    

    def addSupply(self, pin: InputPin):
        """Updates the wire's shape"""
        if pin in self.supplies: return
        self.supplies.append(pin)
        pin.setWire(self)

        self.logicalConnect(self.source, pin)
        self.updateShape()
    
    def cutSupply(self, pin: InputPin):
        """Updates the wire's shape"""
        if not pin in self.supplies: return

        if pin.logical: logic.disconnect(*pin.logical)
        pin.setWire(None)
        self.supplies.remove(pin)

        # Check if wire has any supply left
        if len(self.supplies) == 0:
            self.cscene.removeWire(self)
        else:
            self.updateShape()
    
    def _disconnect(self):
        """Don't forget to use `scene.removeItem` afterwards"""

        self.source.setWire(None)
        for supply in self.supplies:
            if supply.logical: logic.disconnect(*supply.logical)
            supply.setWire(None)
    
    # Animation callback
    def _on_color_change(self, color: QColor):
        self.current_color = color
        self.setPen(self._makePen(color, self.WIDTH))

    @staticmethod
    def _makePen(color: QColor, width: float) -> QPen:
        return QPen(color, width, Qt.PenStyle.SolidLine, Qt.PenCapStyle.SquareCap, Qt.PenJoinStyle.MiterJoin)

    # Selection
    def selectedBranches(self) -> list[InputPin]:
        if not self.isSelected(): return []
        if self._picked is None: return self.supplies.copy()
        return [pin for pin in self.supplies if pin in self._picked]

    def pickBranches(self, pins: list[InputPin] | None):
        """Sets which branches count while the wire is selected. Doesn't select the wire"""
        self._picked = None if pins is None else set(pins)
        self.update()

    def _distances(self, pos: QPointF) -> dict[InputPin, float]:
        """How far each branch is from a point"""
        x, y = pos.toTuple()
        def distance(pin: InputPin) -> float:
            path = self._routes[pin][1]
            return min((
                math.hypot(max(min(x1, x2) - x, 0, x - max(x1, x2)), max(min(y1, y2) - y, 0, y - max(y1, y2)))
                for (x1, y1), (x2, y2) in zip(path, path[1:])
            ), default=math.inf)
        return {pin: distance(pin) for pin in self.supplies if pin in self._routes}

    def distanceTo(self, pos: QPointF) -> float:
        return min(self._distances(pos).values(), default=math.inf)

    def branchesAt(self, pos: QPointF) -> list[InputPin]:
        """The branch closest to a point, or all of them where branches share a line"""
        distances = self._distances(pos)
        best = min(distances.values(), default=math.inf)
        return [pin for pin, d in distances.items() if d <= best + 0.01]

    def branchesIn(self, rect: QRectF) -> list[InputPin]:
        if not self.sceneBoundingRect().intersects(rect): return []
        return [
            pin for pin in self.supplies
            if pin in self._branches and self._clickArea(self._branches[pin]).intersects(rect)
        ]

    @classmethod
    def _clickArea(cls, path: QPainterPath) -> QPainterPath:
        stroker = QPainterPathStroker()
        stroker.setWidth(cls.CLICK_WIDTH)
        area = stroker.createStroke(path)
        area.setFillRule(Qt.FillRule.WindingFill)
        return area

    def shape(self) -> QPainterPath:
        # Qt's default also counts the space enclosed by the curves
        if self._click_area is None: self._click_area = self._clickArea(self.path())
        return self._click_area

    def boundingRect(self) -> QRectF:
        m = self.CLICK_WIDTH / 2
        return super().boundingRect().adjusted(-m, -m, m, m)

    def itemChange(self, change, value):
        if change == QGraphicsItem.GraphicsItemChange.ItemSelectedHasChanged and not value:
            self._picked = None
        elif change == QGraphicsItem.GraphicsItemChange.ItemSceneHasChanged and self.scene() is None:
            self._freeLines()
        return super().itemChange(change, value)

    # Events
    def mousePressEvent(self, event: QGraphicsSceneMouseEvent):
        event.accept()
        if self.cscene.checkState(EditorState.WIRING): return
        self.click(event.scenePos(), event.modifiers())

    def click(self, pos: QPointF, modifiers: KeyMod):
        """Click: only the branches here. Ctrl+click: add or remove them"""
        pins = set(self.branchesAt(pos))
        if not pins: return

        if modifiers & KeyMod.ControlModifier:
            picked = set(self.selectedBranches())
            picked = picked - pins if pins <= picked else picked | pins
        else:
            self.cscene.clearSelection()
            picked = pins
        self.pickBranches(list(picked))
        self.setSelected(bool(picked))

    def mouseReleaseEvent(self, event: QGraphicsSceneMouseEvent):
        event.accept()    # Qt's default would toggle the selection again on Ctrl+click

    def mouseDoubleClickEvent(self, event: QGraphicsSceneMouseEvent):
        """Every branch of this output"""
        event.accept()
        if self.cscene.checkState(EditorState.WIRING): return
        self.pickBranches(None)
        self.setSelected(True)

    def updateState(self):
        Color = theme.get_theme()
        match self.source.state:
            case Const.HIGH:  target_color = Color.signal_high
            case Const.LOW:   target_color = Color.signal_low
            case _:           target_color = Color.signal_unknown

        if self.color_anim.endValue() != target_color:
            self.color_anim.stop()
            self.color_anim.setStartValue(self.current_color)
            self.color_anim.setEndValue(target_color)
            self.color_anim.start()
    
    def _freeLines(self):
        if self._lines is not None: self._lines.discard(self)
        self._lines = None

    def pinMoved(self, pin: PinItem):
        """Gives up its lines right away, so wires that move together don't avoid each other's old place"""
        end = self._endOf(pin)
        if pin is self.source: moved = any(ends[:3] != end for ends, _ in self._routes.values())
        else:                  moved = pin not in self._routes or self._routes[pin][0][3:] != end
        if moved: self._freeLines()
        self.updateShape()

    def updateShape(self):
        if not self._dirty: self.prepareGeometryChange(); self.update(); self._dirty = True
    def paint(self, painter, option, widget):
        if self._dirty: self._updateShape(); self._dirty = False

        # Qt's default marks a selected item with a dashed box, so draw the wire here instead
        painter.setBrush(Qt.BrushStyle.NoBrush)
        picked = self.selectedBranches()
        if picked:
            mark = QColor(theme.get_theme().gate_sel_outline)
            mark.setAlpha(150)
            marked = QPainterPath()    # Drawn in one go, or shared lines would look brighter
            for pin in picked:
                if pin in self._branches: marked.addPath(self._branches[pin])
            painter.setPen(self._makePen(mark, self.MARK_WIDTH))
            painter.drawPath(marked)
        # Smoothing would make lines that branches share look thicker
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, False)
        painter.setPen(self.pen())
        painter.drawPath(self.path())
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)

        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(self.current_color)
        for dot in self._dots: painter.drawEllipse(dot, self.DOT_RADIUS, self.DOT_RADIUS)

    def _updateShape(self):
        """DO NOT set _dirty to False before call this"""
        self.updateState()
        old = self._routes
        self._routes = {}
        p1, d1, rect1 = self._endOf(self.source)

        new_ends = {}
        for pin in self.supplies:
            ends = (p1, d1, rect1, *self._endOf(pin))
            if pin in old and old[pin][0] == ends: self._routes[pin] = old[pin]
            else:                                  new_ends[pin] = ends

        scene = cast('CircuitScene', self.source.scene())
        lines = scene.wire_lines
        for pin, ends in new_ends.items():
            _, _, _, p2, d2, rect2 = ends
            rects = [rect for rect in (rect1, rect2) if rect]
            path = wirepath.shifted(*old[pin], ends) if pin in old else None    # Both gates moved together
            if path is None: path = wirepath.route(p1, d1, p2, d2, rects)
            if wirepath.overlaps(path, lines, self):
                siblings = [points for _, points in self._routes.values()]
                path = wirepath.route_beside(p1, d1, p2, d2, rects, lines, self, siblings, scene.gateRects())
            self._routes[pin] = (ends, path)

        if new_ends or self._lines is None or len(self._routes) != len(old):
            lines.put(self, [points for _, points in self._routes.values()])
            self._lines = lines
        if self._routes == old: return    # A new signal value alone doesn't move the wire

        path = QPainterPath()
        self._branches = {}
        for pin, (_, points) in self._routes.items():
            branch = QPainterPath(QPointF(*points[0]))
            for point in points[1:]: branch.lineTo(*point)
            if len(points) == 1:
                # A wire that was only just started. Never leave the path empty: Qt then puts the wire
                # at (0, 0), and cancelling the wire crashes the app
                branch.lineTo(points[0][0] + 0.1, points[0][1])
            self._branches[pin] = branch
            path.addPath(branch)
        self._dots = [QPointF(*p) for p in wirepath.junctions([points for _, points in self._routes.values()])]
        # A wire that was only just started has no length yet. Its pin is hidden, so show a dot there
        if any(len(points) == 1 for _, points in self._routes.values()): self._dots.append(QPointF(*p1))
        self._click_area = None
        self.setPath(path)

    @staticmethod
    def _endOf(pin: PinItem) -> tuple[wirepath.Point, wirepath.Point, wirepath.Rect | None]:
        """Position, direction and gate of a pin. The mouse end of an unfinished wire has no gate"""
        pos = pin.scenePos().toTuple()
        comp = pin.parentComp
        if comp is None:
            # Over a pin it can connect to, already draw the wire the way it will look when connected
            target = pin.cscene.hoveredPin if pin.scene() else None
            if type(target) is not type(pin) or target.scenePos() != pin.scenePos():
                return pos, (0, 0), None
            pin, comp = target, target.parentComp
        rect = comp.mapRectToScene(comp.getRect())
        return pos, pin.facing.toTuple(), (rect.left(), rect.top(), rect.right(), rect.bottom())
