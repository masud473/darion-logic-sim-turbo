from typing import TYPE_CHECKING, cast
from core.QtCore import *
from core.LogicCore import *
from core.Enums import EditorState, Prop
from .catalog import CompItem, WireItem, InputPin, OutputPin, GateComp

if TYPE_CHECKING:
    from .canvas import CircuitScene


# Note to self: redo() is called when a QUndoCommand is constructed


# hide()/reveal() do all the work inside the circuit. These two only update the canvas to match,
# so call them AFTER hide()/reveal().
def disappear(scene: "CircuitScene", comps: list[CompItem], wires: list[WireItem]):
    for comp in comps:
        scene.removeItem(comp)
        scene.comps.remove(comp)
        scene.unregister_comp(comp)
    for wire in wires:
        scene.removeItem(wire)
        scene.wires.remove(wire)
        wire.source.setWire(None)
        for pin in wire.supplies:
            pin.setWire(None)
            pin.parentComp.poll_update()    # A gate that stays lost an input

def appear(scene: "CircuitScene", comps: list[CompItem], wires: list[WireItem]):
    for comp in comps:
        scene.addItem(comp)
        scene.comps.append(comp)
        scene.register_comp(comp)
        comp.poll_update()
    for wire in wires:
        scene.addItem(wire)
        scene.wires.append(wire)
        wire.source.setWire(wire)
        for pin in wire.supplies:
            pin.returnToGate(scene)
            pin.setWire(wire)
            pin.parentComp.poll_update()
        wire.updateShape()


class AddCompCommand(QUndoCommand):
    """Command to add a new component"""
    def __init__(self, scene: "CircuitScene", pos: QPointF, comp_id: int):
        super().__init__()
        self.scene = scene
        self.x ,self.y = pos.toTuple()
        self.comp_id = comp_id
        self.comp = None

    def redo(self):
        if self.comp is None:
            # Create the CompItem and store it in memory
            self.comp = self.scene.addComp(self.x, self.y, self.comp_id)
        else:
            logic.reveal([self.comp._unit], self.cut)
            appear(self.scene, [self.comp], [])

    def undo(self):
        self.cut = logic.hide([self.comp._unit])
        disappear(self.scene, [self.comp], [])


class DeleteCommand(QUndoCommand):
    def __init__(self, scene: "CircuitScene", comps: list[CompItem], wires: list[WireItem],
                 branches: list[tuple[WireItem, list[InputPin]]] = []):
        """`branches`: wires that lose only some of their input pins"""
        super().__init__()
        self.scene = scene
        self.comps = comps
        self.units = [comp._unit for comp in comps]

        # The selected wires, and every wire attached to a deleted component
        attached = [pin.getWire() for comp in comps for pins in comp._pinslist.values() for pin in pins if pin.hasWire()]
        self.wires = list(dict.fromkeys(attached + wires))
        self.branches = [(wire, pins) for wire, pins in branches if wire not in self.wires]

    def redo(self):
        cut_pins = [pin for wire in self.wires for pin in wire.supplies]
        cut_pins += [pin for _, pins in self.branches for pin in pins]
        self.cut = logic.hide(self.units, [pin.logical for pin in cut_pins])
        disappear(self.scene, self.comps, self.wires)
        for wire, pins in self.branches:
            for pin in pins:
                wire._cutSupply(pin)
                pin.parentComp.poll_update()
            wire.setSelected(False)
            wire.updateShape()

    def undo(self):
        logic.reveal(self.units, self.cut)
        appear(self.scene, self.comps, self.wires)
        for wire, pins in self.branches:
            for pin in pins:
                wire._addSupply(pin)
                pin.parentComp.poll_update()
            wire.updateShape()

#TODO: clean-up
class ConnectCommand(QUndoCommand):
    def __init__(self, scene: "CircuitScene", source_pin: OutputPin, target_pin: InputPin, ghost_wire: WireItem, multi_wire_mode: bool = False):
        super().__init__()
        self.scene = scene
        self.source_pin = source_pin
        self.target_pin = target_pin
        self.ghost_wire = ghost_wire  # The WireItem created during dragging
        self.multi_wire_mode = multi_wire_mode
        
        self.added_to_scene = False
        self.old_limit = -1
        self.gate_size_changed = False

    def redo(self):
        scene = self.scene
        g_wire = self.ghost_wire
        t_pin = self.target_pin
        source = self.source_pin

        # Visual (UI) Connection
        source.setWire(g_wire)    # undo() took it away
        g_wire._addSupply(t_pin)
        
        if g_wire not in scene.wires:
            scene.wires.append(g_wire)
            if g_wire.scene() is not scene:
                scene.addItem(g_wire)
            self.added_to_scene = True
            
        g_wire.updateShape()

        # Logical Connection
        if t_pin.logical and source.logical:
            unit, idx = t_pin.logical
            
            # Connecting at a peeking pin
            if isinstance(unit, Gate) and idx >= unit.inputlimit:
                self.old_limit = unit.inputlimit
                
                if unit.setlimits(idx + 1):
                    # Making sure undo remembers gate resize
                    self.gate_size_changed = True
            
            logic.connect(unit, source.logical, idx)

    def undo(self):
        scene = self.scene
        g_wire = self.ghost_wire
        t_pin = self.target_pin

        # 1. Undo logical connection
        if t_pin.logical: logic.disconnect(*t_pin.logical)
            
        # 2. Undo UI connection
        g_wire._cutSupply(t_pin)
        
        if self.added_to_scene:
            if g_wire in scene.wires:
                scene.wires.remove(g_wire)
            self.added_to_scene = False
            
        if len(g_wire.supplies) == 0:
            g_wire.source.setWire(None)
            if g_wire.scene() is scene:
                scene.removeItem(g_wire)
        else:
            g_wire.updateShape()
        
        if self.gate_size_changed:
            gate_comp = cast(GateComp, t_pin.parentComp)
            if gate_comp is not None:
                gate_comp.setInputCount(self.old_limit)
                # ^ This automatically calls unit.setlimits(self.old_limit)


class PasteCommand(QUndoCommand):
    def __init__(self, scene: "CircuitScene", data):
        super().__init__()
        self.scene = scene
        self.data = data
        self.comps = None

    def redo(self):
        if self.comps is None:
            self.comps, self.wires = self.scene.deserialize(self.data, addToSelected=True)
            self.units = [comp._unit for comp in self.comps]
        else:
            logic.reveal(self.units, self.cut)
            appear(self.scene, self.comps, self.wires)

    def undo(self):
        self.cut = logic.hide(self.units)
        disappear(self.scene, self.comps, self.wires)


class MoveCommand(QUndoCommand):
    def __init__(self, scene: "CircuitScene", moved_items: list[tuple[CompItem, QPointF, QPointF]], execute_redo: bool = False):
        super().__init__()
        self.scene = scene
        self.moved_items = moved_items   # list of (comp, old_pos, new_pos)

        # If the items are already moved, redo() should not be called after pushing to undo stack
        self.first_time = not execute_redo

    def redo(self):
        if self.first_time:
            self.first_time = False
            return
        
        for comp, old_pos, new_pos in self.moved_items:
            comp.setPos(new_pos)

    def undo(self):
        for comp, old_pos, new_pos in self.moved_items:
            comp.setPos(old_pos)


class SetInputCountCommand(QUndoCommand):
    def __init__(self, changes: list[tuple[GateComp, int, int]]):
        super().__init__()
        self.changes = changes  # list of (item, old_size, new_size)
        self.first_time = False

    def redo(self):
        if self.first_time:
            self.first_time = False
            return
        
        for item, old_size, new_size in self.changes:
            item.setInputCount(new_size)

    def undo(self):
        for item, old_size, new_size in self.changes:
            item.setInputCount(old_size)


#TODO: clean-up
class SwapWireCommand(QUndoCommand):
    def __init__(self, scene: "CircuitScene", g_wire: WireItem, t_wire: WireItem, target: InputPin, g_pin: InputPin):
        super().__init__()
        self.scene = scene
        self.g_wire = g_wire
        self.t_wire = t_wire
        self.target = target
        self.g_pin = g_pin
        self.added_to_scene = False
        # True when g_wire only held ghostPin before the swap (brand-new wire).
        # False when g_wire is an existing wire with other real supplies.
        self.g_wire_is_new = (len(g_wire.supplies) == 1 and g_pin in g_wire.supplies)

    def redo(self):
        g_wire = self.g_wire
        g_pin = self.g_pin
        target = self.target
        t_wire = self.t_wire
        scene = self.scene

        ### Swapping Wires
        # Disconnect g_wire from g_pin
        if g_pin in g_wire.supplies:
            g_wire._cutSupply(g_pin)
            
        # Disconnect t_wire from target
        if target in t_wire.supplies:
            t_wire._cutSupply(target)
        
        # Connect g_wire to target
        g_wire.source.setWire(g_wire)    # undo() took it away
        g_wire._addSupply(target)
        
        # Logically connect/disconnect
        if target.logical: logic.disconnect(*target.logical)
        g_wire.logicalConnect(g_wire.source, target)

        # UI cleanup for old wire
        if len(t_wire.supplies) == 0:
            t_wire.source.setWire(None)
            if t_wire in scene.wires:
                scene.wires.remove(t_wire)
            if t_wire.scene() is scene:
                scene.removeItem(t_wire)
        else:
            t_wire.updateShape()

        # Update new wire's shape
        g_wire.updateShape()
        
        scene.ghostWire = None       # Wire vanishes, does not become ghost wire
        scene.setState(EditorState.NORMAL)
        
        if g_wire not in scene.wires:
            scene.wires.append(g_wire)
            if g_wire.scene() is not scene:
                scene.addItem(g_wire)
            self.added_to_scene = True

    def undo(self):
        g_wire = self.g_wire
        target = self.target
        t_wire = self.t_wire
        scene = self.scene

        # Always cut target from g_wire
        if target in g_wire.supplies:
            g_wire._cutSupply(target)

        if self.g_wire_is_new:
            # g_wire was a brand-new wire — strip any remaining supplies and
            # remove it from the scene entirely.
            for pin in list(g_wire.supplies):
                g_wire._cutSupply(pin)
            if g_wire in scene.wires:
                scene.wires.remove(g_wire)
            if g_wire.scene() is scene:
                scene.removeItem(g_wire)
            g_wire.source.setWire(None)
            self.added_to_scene = False
        else:
            # g_wire is an existing wire — leave it in the scene with its
            # remaining supplies intact; just refresh its shape.
            g_wire.updateShape()

        # Logically disconnect target before restoring t_wire
        if target.logical: logic.disconnect(*target.logical)

        # Restore t_wire to target
        t_wire._addSupply(target)
        t_wire.logicalConnect(t_wire.source, target)

        # Restore t_wire to scene if it was removed during redo
        if len(t_wire.supplies) == 1:
            t_wire.source.setWire(t_wire)
            if t_wire not in scene.wires:
                scene.wires.append(t_wire)
            if t_wire.scene() is not scene:
                scene.addItem(t_wire)

        t_wire.updateShape()

        # Stay in NORMAL — ghostPin holds nothing, no wire follows the mouse
        scene.ghostWire = None
        scene.setState(EditorState.NORMAL)

class DisconnectWireCommand(QUndoCommand):
    def __init__(self, scene: "CircuitScene", target: InputPin):
        super().__init__()
        self.scene = scene
        self.target = target
        self.t_wire = cast(WireItem, target.getWire())

    def redo(self):
        t_wire = self.t_wire
        target = self.target
        scene = self.scene
        
        # UI Disconnect
        t_wire._cutSupply(target)
        
        # Logical Disconnect
        if target.logical: logic.disconnect(*target.logical)
        
        if len(t_wire.supplies) == 0:
            t_wire.source.setWire(None)
            if t_wire in scene.wires:
                scene.wires.remove(t_wire)
            scene.removeItem(t_wire)
        else:
            t_wire.updateShape()

    def undo(self):
        t_wire = self.t_wire
        target = self.target
        scene = self.scene
        
        # UI Reconnect
        t_wire._addSupply(target)
        
        # Logical Reconnect
        if target.logical:
            t_wire.logicalConnect(t_wire.source, target)
            
        if len(t_wire.supplies) == 1:
            t_wire.source.setWire(t_wire)
            if t_wire not in scene.wires:
                scene.wires.append(t_wire)
            if t_wire.scene() is not scene:
                scene.addItem(t_wire)
                
        t_wire.updateShape()


class PropertyChangeCommand(QUndoCommand):
    def __init__(self, item: CompItem, prop: Prop, old_value, new_value, execute_redo: bool = False):
        super().__init__()
        self.item = item
        self.prop = prop
        self.old_value = old_value
        self.new_value = new_value

        self.first_time = not execute_redo

    def redo(self):
        if self.first_time:
            self.first_time = False
            return
        
        self.item.setProperty(self.prop, self.new_value)

    def undo(self):
        self.item.setProperty(self.prop, self.old_value)