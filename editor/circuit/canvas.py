from __future__ import annotations
from typing import cast
from core.QtCore import *
from core.LogicCore import *
from core.Enums import CompEdge, Facing, EditorState
import core.grid as GRID
import asyncio
import time

import editor.theme as theme
from .catalog import (
    LOOKUP, CompItem, WireItem, PinItem, InputPin, OutputPin,
    InputComp, OutputComp,
    GateComp, IC_Comp
)
from .wirepath import LineMap
from .commands import AddCompCommand, DeleteCommand, ConnectCommand, PasteCommand, MoveCommand, SetInputCountCommand, SwapWireCommand, DisconnectWireCommand





class CircuitScene(QGraphicsScene):
    PIN_CLICK_RADIUS = 8    # This close to an output pin, a click starts a new wire

    def __init__(self):
        super().__init__()
        self.undo_stack = QUndoStack(self)

        self.comps: list[CompItem] = []
        self.wires: list[WireItem] = []
        self.wire_lines = LineMap()    # Lines taken by wires, so that signals don't lie on top of each other

        # Stores ic_data by indexing: helpful for serializing IC by just
        # passing the index instead of packaging the whole data
        self.iclist: list = []

        self._last_mouse_pos = QPointF()
        self._rmb_last_pos = QPointF()

        # Clipboard
        self.clipboard = { "comps": [], "wires": []}
        self._drag_start_positions = {}

        # Editor Stuffs
        self._state = EditorState.NORMAL
        self.defaultFacing = Facing.EAST
        self.defaultMirror = False
        self.peeking_disabled = False
        self.bg_style = 1
        self.simulationMode = Const.SIMULATE

        # Hover and Wiring logic
        self.hoveredComp: CompItem|None = None
        self.hoveredPin: PinItem|None = None
        self.hoverViaProxy = False
        self.ghostWire: WireItem|None = None
        self.ghostPin = InputPin(None, QPointF(), Facing.WEST)

        self.ghostPin.hide()    # These three lines does the same thing but still...
        self.ghostPin.setEnabled(False)    # You can never be too sure
        self.ghostPin.setAcceptedMouseButtons(MouseBtn.NoButton)

        self.addItem(self.ghostPin)

        # Wiring backwards: from an input pin to an output. `ghostOutput` stands in for the output
        self.backWire: WireItem|None = None
        self.ghostOutput = OutputPin(cast(CompItem, None), QPointF(), Facing.EAST)
        self.ghostOutput.hide()
        self.ghostOutput.setEnabled(False)
        self.ghostOutput.setAcceptedMouseButtons(MouseBtn.NoButton)
        self.addItem(self.ghostOutput)

        # A wire that was pressed. Dragging it starts a new branch
        self._pressed_wire: tuple[WireItem, QPointF]|None = None

        self.idle_frames = 0

        # Flat registry: indexed by gate.location; grows on demand.
        # Lets the async consumer do O(1) widget lookups instead of scanning all comps.
        self.comp_registry: list[CompItem | None] = []

        # Defer task creation until QtAsyncio has installed its event loop.
        # asyncio.create_task() requires a running loop; the loop only starts
        # after QtAsyncio.run() is called (after AppWindow.__init__ returns).
        # Replacement to the simpler listener system
        QTimer.singleShot(0, self._start_async_updater)



    def _start_async_updater(self):
        """Called on the first Qt event-loop tick, after QtAsyncio has installed
        its event loop, so create_task() is safe to call here."""
        self.ui_update_task = asyncio.create_task(self.async_ui_updater())

    def organize_components(self):
        """
        This is an optimization not a feature just faster switching between
        pause and start simulation
        """
        if not hasattr(logic,'gate_verse'):return
        logic.optimize()
        # The gates have moved, so build the registry again
        self.comp_registry = []
        for comp in self.comps:
            self.register_comp(comp)

    # ── Async UI consumer ─────────────────────────────────────────────
    async def async_ui_updater(self):
        """Drain the engine's visual_queue and refresh only the dirty widgets."""
        self._ui_wakeup_event = asyncio.Event()

        while True:
            if logic.visual_queue_empty():
                await asyncio.sleep(0.016)
            # a longer break just in case the queue is empty
            
            size=logic.visual_queue_size()
            while size:
                size-=1
                gate_id = logic.pop_visual_queue()
                if gate_id < 0:
                    print('Error Found while updating')
                if gate_id < len(self.comp_registry):
                    comp = self.comp_registry[gate_id]
                    if comp is not None:
                        comp.poll_update()

            # Yield to Qt event loop for the remainder of the frame
            await asyncio.sleep(0)# lower values don't mean anything 0 == 0.005

    # ── Registry helpers ──────────────────────────────────────────────
    def sync_registry(self, location: int):
        """Make comp_registry as long as the engine's gate list, one place per gate.
        Gates inside an IC have no widget, so their places stay None."""
        if hasattr(logic, 'gate_verse'): size = len(logic.gate_verse)
        else:                            size = location + 1    # The Python engine has no such list
        self.comp_registry.extend([None] * (size - len(self.comp_registry)))

    def register_comp(self, comp: CompItem):
        """Map a visual CompItem into comp_registry via its gate's location(s)."""
        unit = comp._unit
        if unit is None:
            return
        if unit.id == Const.IC_ID:
            # For ICs, each boundary pin's location maps to the IC's Pin widget
            places = list(zip(unit.inputs + unit.outputs, comp.input_pins + comp.output_pins))
        else:
            places = [(unit, comp)]
        
        for gate, widget in places:
            self.sync_registry(gate.location)
            self.comp_registry[gate.location] = widget

    def unregister_comp(self, comp: CompItem):
        """Remove a visual CompItem from comp_registry."""
        if comp._unit is None:
            return
        if comp._unit.id == Const.IC_ID:
            for logic_pin in comp._unit.inputs + comp._unit.outputs:
                if logic_pin.location < len(self.comp_registry):
                    self.comp_registry[logic_pin.location] = None
        else:
            loc = comp._unit.location
            if loc < len(self.comp_registry):
                self.comp_registry[loc] = None


    # Editor State Management
    def setSimulationMode(self, mode: str):
        if mode==self.simulationMode: return

        if mode == "simulate": 
            self.organize_components()
            logic.simulate(Const.COMPILE)
            self.simulationMode=Const.SIMULATE
            logic.set_mode(Const.SIMULATE)
        else:
            logic.reset()
            self.simulationMode=Const.DESIGN
        for comp in self.comp_registry:
            if comp is  not None:
                comp.poll_update()
            
    
    def checkState(self, st: EditorState): return self._state == st
    def getState(self):                    return self._state
    
    def setState(self, st: EditorState):
        self._state = st


    # Components Management
    # TODO: def selectionRect():

    def addComp(self, x: float, y:float, comp_id: int):
        comp_type = LOOKUP[comp_id]
        comp = comp_type(
            QPointF(x, y),
            facing = self.defaultFacing,
            mirror = self.defaultMirror,
        )
        
        self.addItem(comp)
        self.comps.append(comp)
        self.register_comp(comp)  # NEW: map gate location -> widget
        return comp

    def removeComp(self, comp: CompItem):
        if comp not in self.comps: return

        self.unregister_comp(comp)

        # IMPORTANT: logic.hide() MUST run before cutConnections().
        # Gate.hide() walks self.sources[] to pop stale Profiles from upstream
        # hitelists. cutConnections() → _disconnect() → logic.disconnect() nulls
        # those sources first, causing hide() to skip the cleanup and leave
        # dangling Profile pointers to the deleted gate → corruption.
        # if comp._unit is not None and comp._unit in logic.objlist[comp.LOGIC]:
        #     logic.hide([comp._unit])

        comp.cutConnections()

        self.comps.remove(comp)
        self.removeItem(comp)
    
    def addCompFromData(self, _data: dict) -> CompItem:
        data = _data.copy()
        comp_type = LOOKUP[data.pop("id")]
        if comp_type.LOGIC == Const.IC_ID:
            data["ic_data"] = self.iclist[int(data["ic_data_index"])]
        
        pos = QPointF(*data.pop("pos")) + QPoint(7, 5)*GRID.SIZE
        
        comp = comp_type(pos, **data)
        
        self.addItem(comp)
        self.comps.append(comp)
        self.register_comp(comp)  # NEW: map gate location -> widget
        return comp
    
    
    # IC Management
    def addIC(self, x: float, y:float, ic_data) -> tuple[IC_Comp, bool]:
        """Adds ic_data to iclist if it hasn't been yet"""
        name = ic_data[Const.CUSTOM_NAME]

        for i, ic_entry in enumerate(self.iclist):
            if ic_entry[Const.CUSTOM_NAME] == name:
                ic_data_index = i
                newCreated = False
                break
        else:
            self.iclist.append(ic_data)
            ic_data_index = len(self.iclist) - 1
            newCreated = True
        
        comp = IC_Comp(
            QPointF(x, y),
            ic_data_index,
            self.iclist[ic_data_index],
            facing = self.defaultFacing,
            mirror = self.defaultMirror,
        )
        
        self.addItem(comp)
        self.comps.append(comp)
        self.register_comp(comp)  # NEW: map IC pin locations -> widget
        return (comp, newCreated)
    
    def makeICfyable(self):
        inputs: list[InputComp] = []
        outputs: list[OutputComp] = []
        for comp in self.comps:
            if isinstance(comp, InputComp):    inputs.append(comp)
            elif isinstance(comp, OutputComp): outputs.append(comp)
        
        # Ordering input pins
        inputs.sort(key = lambda i: i.y())

        for i, input in enumerate(inputs):
            input._unit.custom_name = input.tag
            logic.reorder(input._unit, i)
        
        # Ordering output pins
        # Output items are not converted since they are already of class Out
        outputs.sort(key = lambda i: i.y())
        for i, output in enumerate(outputs):
            logic.reorder(output._unit, i)
        
        # Build pin_orientations dictionary (gate.location -> facing.value)
        pin_orientations = {}
        for comp in inputs + outputs:
            pin_orientations[comp._unit.location] = comp.facing.value
            
        return pin_orientations
        
    
    
    # Wires	Management
    def startWiring(self, source: OutputPin):
        """The normal way: from an output, or from a wire that is already there"""
        self.setState(EditorState.WIRING)
        w = source.getWire()
        if w is None:
            self.ghostWire = WireItem(source, self.ghostPin)
            self.addItem(self.ghostWire)
        else:
            self.ghostWire = w
            self.ghostWire.addSupply(self.ghostPin)

    def startBackWiring(self, target: InputPin):
        """From an empty input pin. The wire is only a picture until an output is found"""
        self.setState(EditorState.WIRING)
        self.ghostOutput.setPos(target.scenePos())
        self.backWire = WireItem(self.ghostOutput, target)
        self.addItem(self.backWire)

    def stopBackWiring(self) -> InputPin|None:
        """Removes the picture. Returns the input pin it started from"""
        wire = self.backWire
        if wire is None: return None
        self.backWire = None
        self.setState(EditorState.NORMAL)
        pin = wire.supplies[0]
        pin.setWire(None)
        self.ghostOutput.setWire(None)
        self.removeItem(wire)
        return pin

    def sourceAt(self, pos: QPointF, item: QGraphicsItem|None) -> OutputPin|None:
        """The output that a click means: a pin, a wire, or a component with a single output"""
        if isinstance(item, OutputPin): return item
        wire = self.wireAt(pos)
        if wire: return wire.source
        if isinstance(item, CompItem): return self.onlyOutput(item)
        return None

    @staticmethod
    def onlyOutput(comp: CompItem) -> OutputPin|None:
        outputs = [pin for pins in comp._pinslist.values() for pin in pins if isinstance(pin, OutputPin)]
        return outputs[0] if len(outputs) == 1 else None

    def finishBackWiring(self, source: OutputPin|None):
        if source is None or self.backWire is None: return
        # From here on it's a normal wire, so undo, redo and saving need nothing extra
        target = self.stopBackWiring()
        self.startWiring(source)
        self.finishWiring(target, False)

    def finishWiring(self, target: QGraphicsItem|None, multiWireMode: bool) -> bool:
        g_wire = self.ghostWire
        if g_wire is None: return False

        g_pin = self.ghostPin
        source = g_wire.source

        # Wiring: Finish!
        if isinstance(target, CompItem):
            # Proxying: Wire is connected to the gate's *favorite* pin (proxy pin)
            target = target.proxyPin()
            if target is None: return False
        
        
        if isinstance(target, InputPin):
            t_wire = target.getWire()

            if t_wire:  # Swap Connections
                cmd = SwapWireCommand(self, g_wire, t_wire, target, g_pin)
                self.undo_stack.push(cmd)
                
            else:
                # Connecting wire to an empty pin
                if not multiWireMode:
                    # End WIRING phase if not multi-wiring
                    g_wire.supplies.remove(g_pin);  g_pin.setWire(None)
                    self.setState(EditorState.NORMAL)
                    self.ghostWire = None
                
                # Solo select the finished wire
                self.clearSelection()
                g_wire.pickBranches([target])
                g_wire.setSelected(True)
                
                # Attach wire to pin using undo command
                cmd = ConnectCommand(self, source, target, g_wire, multiWireMode)
                self.undo_stack.push(cmd)

            parent = target.parentComp
            # Update hovered pin and comps that state changed
            self.updateHoverStatus(None, parent, True)
            return True
        
        return False
    
    def skipWiring(self):
        if self.backWire:
            self.stopBackWiring()
            self.updateHoverStatus(self.hoveredPin, None, True)
        elif self.checkState(EditorState.WIRING):
            self.setState(EditorState.NORMAL)
            gwire = self.ghostWire
            self.ghostWire = None
            if gwire:
                if len(gwire.supplies) == 1:
                    gwire._disconnect()
                    self.removeItem(gwire)
                else:
                    gwire.supplies.remove(self.ghostPin)
                    self.ghostPin.setWire(None)
                    gwire.updateShape()
            
            # Update hovered pin and comps that state changed
            # TODO: Make it generalized for all state changes
            self.updateHoverStatus(self.hoveredPin, None, True)

    def removeWire(self, wire: WireItem):
        # Works for both ghost wires and regular wires
        if (wire not in self.wires) and wire is self.ghostWire:
            return
        
        wire._disconnect()

        if not (wire is self.ghostWire): self.wires.remove(wire)
        self.removeItem(wire)

    ###======= NEW HOVER SYSTEM =======###
    def updateHoverStatus(self, pin: PinItem|None, comp: CompItem|None = None, forced: bool = False):
        """
        Use `forced = True` to make sure already hovered pin/comp is dehovered then rehovered \\
        `(PIN, COMP, ....)` : Kindly DON'T USE this \\
        `(NONE, COMP, ...)` : Updates the comp's proxy pin \\
        `(PIN, NONE, ....)` : Updates the pin's parent \\
        `(NONE, NONE, ...)` : Unhighlights the previous \\
        """
        
        hcomp = self.hoveredComp
        hpin = self.hoveredPin
        proxying = bool(comp and (pin is None))

        # ---------- DEBUG ----------
        # _pstat = "ACT" if pin else "---"
        # _cstat = "ACT" if comp else "---"
        # _hpstat = "ACT" if hpin else "---"
        # _hcstat = "ACT" if hcomp else "---"
        # if (pin and comp is None): _cstat = "INH"
        # if proxying: _pstat = "PXY"
        # print(f"pin: {_pstat}, comp: {_cstat}, hpin: {_hpstat}, hcomp: {_hcstat}")

        # Exit function if pin doesn't belong to component
        if pin and comp and (comp is not pin.parentComp): return

        # Find the pin's component
        if pin and comp is None:
            comp = pin.parentComp
        
        ### Check hovering for components
        if (hcomp is not comp) or forced:
            # Unhighlight previously highlighted pin
            if hcomp:
                if forced: hcomp.betterHoverLeave()
                else:      hcomp.hoverLeaveTimer.start()
            self.hoveredComp = comp

            # Highlight Comp
            if comp:
                if not comp.hoverLeaveTimer.isActive() or forced:
                    comp.betterHoverEnter()
                comp.hoverLeaveTimer.stop()

        ### Find proxy pin if needed, since pin is now peeking
        if proxying:
            pin = self.onlyOutput(comp) if self.backWire else comp.proxyPin()    # pyright: ignore
        
        ### Check hovering for pins
        if (hpin is not pin) or (self.hoverViaProxy != proxying) or forced:
            # Unhighlight previously highlighted pin
            if hpin:
                hpin.highlight(False)
            self.hoveredPin = pin

            # Highlight Pin
            if pin:
                S = self.checkState(EditorState.WIRING)
                I = isinstance(pin, InputPin)
                if self.backWire: highlightCondition = not I
                elif S or proxying: highlightCondition = ((I == S) and not(pin.hasWire() and I))
                else:             highlightCondition = not(pin.hasWire() and I)    # A wire can start at both

                pin.highlight(highlightCondition, proxying)
                self.ghostPin.setPos(pin.scenePos())
                self.ghostOutput.setPos(pin.scenePos())
        
        self.hoverViaProxy = proxying

    ###======= MOUSE/KEY EVENTS =======###
    def mouseMoveEvent(self, event: QGraphicsSceneMouseEvent):
        mousepos = event.scenePos()
        if (mousepos - self._last_mouse_pos).manhattanLength() < 2:
            return
        
        items = self.items(mousepos)

        # Find pin hovered by cursor
        pin = comp = None
        for item in items:
            if isinstance(item, PinItem):  pin = item;  break
            if isinstance(item, CompItem): comp = item; break

        self.updateHoverStatus(pin, comp)

        # Positioning the ghost pin
        if self.ghostPin is None:
            self.ghostPin = InputPin(None, QPointF(), Facing.WEST)
        
        if self.hoveredPin is None:
            self.ghostPin.setPos(GRID.snapF(mousepos))
            self.ghostOutput.setPos(GRID.snapF(mousepos))

        # Dragging a wire: start a new branch
        if self._pressed_wire and event.buttons() & MouseBtn.LeftButton:
            wire, start = self._pressed_wire
            if (mousepos - start).manhattanLength() >= GRID.SIZE:
                self._pressed_wire = None
                if wire.scene() is self and self.checkState(EditorState.NORMAL): self.startWiring(wire.source)
        
        self._last_mouse_pos = mousepos
        return super().mouseMoveEvent(event)



    def gateRects(self) -> list[tuple[float, float, float, float]]:
        """left, top, right, bottom of every component"""
        rects = [comp.mapRectToScene(comp.getRect()) for comp in self.comps]
        return [(rect.left(), rect.top(), rect.right(), rect.bottom()) for rect in rects]

    def wireAt(self, pos: QPointF) -> WireItem|None:
        """The wire a click should go to. The click zone of a gate reaches one grid step past its body,
        and lies on top of the wires. A wire wins there, except close to an output pin"""
        wires: list[WireItem] = []
        for item in self.items(pos):
            if isinstance(item, WireItem):
                if item is not self.backWire: wires.append(item)
            elif isinstance(item, CompItem):
                if item.mapRectToScene(item.getRect()).contains(pos): return None
            elif isinstance(item, OutputPin):
                if QLineF(item.scenePos(), pos).length() <= self.PIN_CLICK_RADIUS: return None
        return min(wires, key=lambda wire: wire.distanceTo(pos), default=None)

    def mouseDoubleClickEvent(self, event: QGraphicsSceneMouseEvent):
        if self.checkState(EditorState.NORMAL) and event.button() == MouseBtn.LeftButton:
            wire = self.wireAt(event.scenePos())
            if wire: wire.mouseDoubleClickEvent(event); return
        super().mouseDoubleClickEvent(event)

    def mousePressEvent(self, event: QGraphicsSceneMouseEvent):
        item = self.itemAt(event.scenePos(), QTransform())
        btn = event.button()
        LMB_normal = self.checkState(EditorState.NORMAL) and btn == MouseBtn.LeftButton

        if LMB_normal:
            wire = self.wireAt(event.scenePos())
            if wire:
                self._drag_start_positions = {}
                wire.mousePressEvent(event)
                if not event.modifiers() & KeyMod.ControlModifier: self._pressed_wire = (wire, event.scenePos())
                return

        # Start Wire Connection
        if LMB_normal and isinstance(item, OutputPin): self.startWiring(item)
        if LMB_normal and isinstance(item, InputPin) and not item.hasWire(): self.startBackWiring(item)
        
        super().mousePressEvent(event)

        if LMB_normal:
            # Tracking start of components dragging. Place after super().mousePressEvent
            self._drag_start_positions = {
                comp: comp.pos() for comp in self.selectedItems() if isinstance(comp, CompItem)
            }



    def mouseReleaseEvent(self, event: QGraphicsSceneMouseEvent):
        # This event only takes place after the CircuitView handles its!
        # RMB drag has been handled
        scenepos = event.scenePos()
        btn = event.button()
        item = self.itemAt(scenepos, QTransform())
        if btn == MouseBtn.LeftButton: self._pressed_wire = None

        if self.checkState(EditorState.WIRING):
            # Wiring: Finish?
            if btn == MouseBtn.LeftButton and self.backWire:
                self.finishBackWiring(self.sourceAt(scenepos, item))
            elif btn == MouseBtn.LeftButton:
                self.finishWiring(
                    item,
                    bool(event.modifiers() & KeyMod.ShiftModifier)
                )

            # Wiring: Skip!
            if btn == MouseBtn.RightButton:   # RMB click
                self.skipWiring()
                event.accept()
                return
        
        elif self.checkState(EditorState.NORMAL):
            # Cut wire supply
            if btn == MouseBtn.RightButton and isinstance(item, InputPin) and item.hasWire():
                # RMB click; Dragging RMB doesn't trigger it
                delta = scenepos - event.buttonDownScenePos(MouseBtn.RightButton)
                if delta.manhattanLength() > QGuiApplication.styleHints().startDragDistance():
                    cmd = DisconnectWireCommand(self, item)
                    self.undo_stack.push(cmd)
        
        super().mouseReleaseEvent(event)

        if btn == MouseBtn.LeftButton and self._drag_start_positions:
            moved_items: list[tuple[CompItem, QPointF, QPointF]] = []

            for comp, old_pos in self._drag_start_positions.items():
                if comp.pos() != old_pos:
                    moved_items.append((comp, old_pos, comp.pos()))
            
            if moved_items:
                cmd = MoveCommand(self, moved_items)
                self.undo_stack.push(cmd)

            self._drag_start_positions.clear()



    def keyPressEvent(self, event: QKeyEvent):
        key = event.key()
        mod = event.modifiers()

        # DEBUG: Ctrl+Shift+D → print circuit diagnosis
        if key == Key.Key_D and mod == (KeyMod.ControlModifier | KeyMod.ShiftModifier):
            logic.diagnose()

        super().keyPressEvent(event)
    
    ###======= BACKGROUND GRID =======###
    def setGridStyle(self, style: str):
        if style == "lines":  self.bg_style = 1
        elif style == "dots": self.bg_style = 2
        else:                 self.bg_style = 0
        self.update()

    def drawBackground(self, painter: QPainter, rect: QRectF | QRect, /) -> None:
        if self.bg_style == 0:    # Grid Hidden
            return
        Color = theme.get_theme()
        bg_color = Color.primary_bg
        grid_color = Color.bg_grid
        painter.fillRect(rect, bg_color)


        rect_left = int(rect.left())
        rect_top =  int(rect.top())
        rect_right =  int(rect.right())
        rect_bottom =  int(rect.bottom())


        if self.bg_style == 1:    # Lines Background
            smol_lines: list[QLineF] = []
            beeg_lines: list[QLineF] = []
            unit_size = GRID.SIZE
            left = rect_left - (rect_left % unit_size)
            top = rect_top - (rect_top % unit_size)

            # Vertical Lines
            for x in range(left, rect_right, unit_size):
                line = QLineF(x, rect_top, x, rect_bottom)
                if x%(5*unit_size) == 0: beeg_lines.append(line)
                else:                    smol_lines.append(line)
                
            # Horizontal lines
            for y in range(top, rect_bottom, unit_size):
                line = QLineF(rect_left, y, rect_right, y)
                if y%(5*unit_size) == 0: beeg_lines.append(line)
                else:                    smol_lines.append(line)
            
            painter.setPen(QPen(grid_color, 1))
            painter.drawLines(smol_lines)
            painter.setPen(QPen(grid_color, 2))
            painter.drawLines(beeg_lines)
        
        elif self.bg_style == 2:    # Dots Background
            points = []
            unit_size = 2*GRID.SIZE
            left = rect_left - (rect_left % unit_size)
            top = rect_top - (rect_top % unit_size)

            for x in range(left, rect_right, unit_size):
                for y in range(top, rect_bottom, unit_size):
                    points.append(QPointF(x, y))
            
            painter.setPen(QPen(grid_color.lighter(140), 3))
            painter.drawPoints(points)



    def clearCanvas(self):
        for wire in self.wires.copy():
            self.removeWire(wire)
        for comp in self.comps.copy():
            self.removeComp(comp)        
        self.wires  = []
        self.comps  = []
        self.iclist = []
        self.comp_registry=[]
        logic.clearcircuit()
        self.undo_stack.clear()
    
    def serialize(self) -> dict:
        """Doesn't include the iclist"""
        return {
            "comps": [comp.getData() for comp in self.comps],
            "wires": []
        }
    
    def deserialize(self, data: dict, addToSelected: bool = False) -> tuple[list[CompItem], list[WireItem]]:
        sources: dict[int, OutputPin] = {}
        supplies: dict[int, list[InputPin]] = {}
        varlist = []
        new_comps = []
        new_wires = []
        # Creating Components from data
        for comp_data in data.get("comps", []):
            comp = self.addCompFromData(comp_data)
            new_comps.append(comp)
            if addToSelected: comp.setSelected(True)
            # unless you set inputs to unknown they will might cause complex bugs
            # sometimes incomplete parts of circuit oscillate, it wouldn't if it were complete
            # so build the circuit first then simulate from the inputpins.

            # Getting all pins reference to wire them later
            for _edge, pin_data_list in comp_data["pinslist"].items():
                edge = CompEdge(int(_edge))
                for i, pin_data in enumerate(pin_data_list):
                    w = pin_data["wire"]
                    if w == 0: continue

                    if pin_data["isInput"]:
                        p = cast(InputPin, comp._pinslist[edge][i])
                        if w in supplies: supplies[w].append(p)
                        else:             supplies[w] = [p]
                    else:
                        p = cast(OutputPin, comp._pinslist[edge][i])
                        sources[w] = p

        # Wiring
        for id, outpin in sources.items():
            if id not in supplies: continue

            inpins = supplies[id]
            w = WireItem(outpin, inpins.pop(0))
            
            for inpin in inpins:
                w.addSupply(inpin)
            
            self.wires.append(w)
            self.addItem(w)
            new_wires.append(w)

        # Full circuit is now built — simulate from scratch
        # if self.simulationMode != Const.DESIGN:
        #     for comp in new_comps:
        #         comp.poll_update()
        return new_comps, new_wires
    
    def selectionBoundingRect(self, comps: list[CompItem]) -> QRectF:
        """Generates"""
        if len(comps) == 0: return QRectF()
        first = comps[0].sceneBoundingRect()
        x1 = first.left()
        x2 = first.right()
        y1 = first.top()
        y2 = first.bottom()

        for comp in comps[1:]:
            rect = comp.sceneBoundingRect()
            
            l, r, t, b = rect.left(), rect.right(), rect.top(), rect.bottom()
            x1 = x1 if l > x1 else l
            x2 = x2 if r < x2 else r
            y1 = y1 if t > y1 else t
            y2 = y2 if b < y2 else b
        
        return QRectF(x1, y1, x2-x1, y2-y1)



    ###======= ACTIONS =======###
    def undo(self):
        self.skipWiring()    # A half-drawn wire isn't part of the circuit yet
        self.undo_stack.undo()
    
    def redo(self):
        self.skipWiring()
        self.undo_stack.redo()
    
    def removeFromSelection(self):
        self.skipWiring()
        comps_to_delete = []
        wires_to_delete = []
        branches_to_delete = []
        for item in self.selectedItems():
            if item.scene() is None:
                continue

            if isinstance(item, WireItem):
                if item not in self.wires: continue
                pins = item.selectedBranches()
                if len(pins) == len(item.supplies): wires_to_delete.append(item)
                elif pins:                          branches_to_delete.append((item, pins))
            elif isinstance(item, CompItem):
                if item in self.comps: comps_to_delete.append(item)
        
        if comps_to_delete or wires_to_delete or branches_to_delete:
            cmd = DeleteCommand(self, comps_to_delete, wires_to_delete, branches_to_delete)
            self.undo_stack.push(cmd)
    
    def selectNone(self):
        for item in self.selectedItems():
            item.setSelected(False)
        self.clearSelection()

    def selectAllComps(self):
        self.clearSelection()
        for item in self.comps:
            item.setSelected(True)
    
    def copyFromSelection(self):
        comps = [item.getData() for item in self.selectedItems() if isinstance(item, CompItem)]
        self.clipboard = {
            "comps": comps,
            "wires": []
        }
    def pasteComps(self):
        if not self.clipboard.get("comps"): return
        self.clearSelection()
        cmd = PasteCommand(self, self.clipboard)
        self.undo_stack.push(cmd)
    def cutComps(self):
        self.copyFromSelection()
        self.removeFromSelection()
    
    # Orientation
    def rotateSelectionCW(self):
        for item in self.selectedItems():
            if isinstance(item, CompItem): item.rotateCW()
    def rotateSelectionCCW(self):
        for item in self.selectedItems():
            if isinstance(item, CompItem): item.rotateCCW()
    def flipSelectionHorizontal(self):
        for item in self.selectedItems():
            if isinstance(item, CompItem): item.flipHorizontal()
    def flipSelectionVertical(self):
        for item in self.selectedItems():
            if isinstance(item, CompItem): item.flipVertical()
    def setFacingForSelected(self, facing: Facing):
        for item in self.selectedItems():
            if isinstance(item, CompItem): item.setFacing(facing)
    
    # Gate Input
    def increaseInputsForSelected(self):
        changes: list[tuple[GateComp, int, int]] = []

        for item in self.selectedItems():
            if isinstance(item, GateComp):
                n = len(item.inputPins)
                if item.setInputCount(n + 1):
                    changes.append((item, n, n + 1))
        
        if changes:
            cmd = SetInputCountCommand(changes)
            self.undo_stack.push(cmd)

    def decreaseInputsForSelected(self):
        changes: list[tuple[GateComp, int, int]] = []

        for item in self.selectedItems():
            if isinstance(item, GateComp):
                n = len(item.inputPins)
                if item.setInputCount(n - 1):
                    changes.append((item, n, n - 1))
        
        if changes:
            cmd = SetInputCountCommand(changes)
            self.undo_stack.push(cmd)