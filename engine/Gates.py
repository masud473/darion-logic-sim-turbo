
from __future__ import annotations
from Const import *


# ─── Profile ──────────────────────────────────────────────────────
# C++ Profile struct
class Profile:
    __slots__ = ['target', 'index', 'output']

    def __init__(self, target: Gate, index: int, output: int):
        self.target: Gate = target
        self.index: int = index
        self.output: int = output
        

    def __repr__(self) -> str:
        return f"{self.target}"

    def __str__(self) -> str:
        return f"{self.target}"


def pop(hitlist: list[Profile], target: Gate, pin_index: int):
    """Linear scan, swap-with-last, pop."""
    for i, p in enumerate(hitlist):
        if p.target is target and p.index == pin_index:
            if target.id<BUFFER_ID:
                target.book[p.output]-=1
            hitlist[i] = hitlist[-1]
            hitlist.pop()
            return
    

class Gate:
    __slots__ = [
        'sources', 'hitlist', 'inputlimit', 'book',
        'output', 'scheduled', 'mark', 'id', 'code', 'codename', 'custom_name',
        'value', 'location','update', 'target_time'
    ]

    def __init__(self, id: int, name: str):
        self.id = id
        self.codename = name
        self.hitlist: list[Profile] = []
        if id >= BUFFER_ID:
            self.inputlimit = 1
            self.sources = [None]
        else:
            self.inputlimit = 2
            self.sources: list[Gate | None] = [None, None]
        self.book: list[int] = [0, 0, 0]  # [LOW, HIGH, UNKNOWN]
        self.output: int = UNKNOWN
        self.value = 0
        self.scheduled: bool = False
        self.mark: bool = False
        self.code: tuple = ()
        self.custom_name: str = ''
        self.location: int = -1   # flat index assigned by Circuit at registration
        self.update: bool = False
        
        # --- Independent Timing Variables ---
        self.target_time: float = -1.0      

    def __repr__(self) -> str:
        return self.codename if self.custom_name == '' else self.custom_name

    def __str__(self) -> str:
        name = self.codename if self.custom_name == '' else self.custom_name
        if self.output == LOW:     return f'\033[94m{name}\033[0m'
        elif self.output == HIGH:  return f'\033[92m{name}\033[0m'
        else:                      return f'\033[97m{name}\033[0m'

    def register(self):
        pass

    def process(self):
        """Calculate output from book counts."""
        if get_MODE() == DESIGN:
            self.output = UNKNOWN
        else:
            if self.id==VARIABLE_ID:
                self.output=self.value
            limit=self.inputlimit
            id=self.id
            if limit == 1:
                if id==VARIABLE_ID:
                    self.output=self.value
                else:
                    source=self.sources[0]
                    if source is None:
                        self.output=UNKNOWN
                    elif source.output==UNKNOWN:
                        self.output=UNKNOWN
                    else:
                        self.output=source.output^(id==NOT_ID)
            else:
                book = self.book
                high = book[HIGH]
                low = book[LOW]
                realsource = high + low
                if realsource == limit or (realsource and realsource + book[UNKNOWN]  == limit):
                    if id <= NAND_ID:
                        self.output = int(low == 0)
                    elif id <= NOR_ID:
                        self.output = int(high > 0)
                    else:
                        self.output = high & 1
                    self.output ^= (id & 1)
                else:
                    self.output = UNKNOWN

    def rename(self, name: str):
        self.custom_name = name



    def connect(self, source: Gate, index: int):
        """Connect source -> self at pin index."""
        if self.id==VARIABLE_ID or self.sources[index] is not None:
            return
        if source.output==UNKNOWN:
            source.process()
        source.hitlist.append(Profile(self, index, source.output))
        self.sources[index] = source
        self.book[source.output] += 1
        self.process()

    def disconnect(self, index: int):
        """Disconnect pin at index."""
        if self.id==VARIABLE_ID or self.sources[index] is None:
            return
        source: Gate = self.sources[index]
        pop(source.hitlist, self, index)
        self.sources[index] = None
        self.output=UNKNOWN

    def soft_disconnect(self, index: int):
        """Remove the wire at pin index and nothing else: the output stays as it is."""
        output = self.output
        self.disconnect(index)
        self.output = output

    def soft_connect(self, source: Gate, index: int):
        """Add the wire source -> self at pin index and nothing else. It counts as unknown until the source propagates."""
        source.hitlist.append(Profile(self, index, UNKNOWN))
        self.sources[index] = source
        self.book[UNKNOWN] += 1

    def reset(self):
        """Reset to UNKNOWN state."""
        if self.id<BUFFER_ID:
            book = self.book
            book[UNKNOWN] += book[LOW] + book[HIGH] 
            book[LOW] = book[HIGH] = 0
        self.output = UNKNOWN        
        for profile in self.hitlist:
            profile.output = UNKNOWN
        self.target_time = -1.0

    def setlimits(self, size: int) -> bool:
        if size < 2 or self.id>=BUFFER_ID:
            return False
        if size > self.inputlimit:
            for _ in range(size - self.inputlimit):
                self.sources.append(None)
            self.inputlimit = size
            self.process()
            return True
        elif size < self.inputlimit:
            for i in range(size, self.inputlimit):
                if self.sources[i]:
                    return False
            self.sources = self.sources[:size]
            self.inputlimit = size
            self.process()
            return True
        return False

    def retype(self, new_id: int) -> bool:
        """Change this gate's type; returns False if the current wiring doesn't fit. The caller updates objlist and propagates."""
        if new_id == self.id or not 0 <= new_id < IC_ID or not 0 <= self.id < IC_ID:
            return False
        pins = [(i, source) for i, source in enumerate(self.sources) if source is not None]
        if len(pins) > (0 if new_id == VARIABLE_ID else 1 if new_id >= BUFFER_ID else len(pins)):
            return False
        if new_id >= BUFFER_ID:
            slots = 1
        else:
            slots = len(self.sources) if self.id < BUFFER_ID else 2
        self.sources = [None] * slots
        self.inputlimit = slots
        self.book = [0, 0, 0]
        self.scheduled = False
        self.id = new_id
        for pin, source in pins:
            new_pin = pin if pin < slots else 0
            self.sources[new_pin] = source
            for profile in source.hitlist:
                if profile.target is self and profile.index == pin:
                    profile.index = new_pin
                    profile.output = source.output
                    self.book[source.output] += 1
                    break
        self.process()
        return True

    def getoutput(self) -> str:
        if self.output == UNKNOWN:
            return 'X'
        return 'T' if self.output == HIGH else 'F'

    def full_data(self) -> list:
        return [
            self.custom_name,
            self.id,
            self.location,
            self.inputlimit,
            self.value if self.id==VARIABLE_ID else [s.location if s else -1 for s in self.sources],
        ]


    def partial_data(self) -> list:
        return [
            self.custom_name,
            self.id,
            self.location,
            self.inputlimit,
            self.value if self.id==VARIABLE_ID else [s.location if s and s.mark else -1 for s in self.sources],
        ]


    def decode(self, code: list) -> tuple:
        if len(code) == 2:
            return tuple(code)
        return (code[0], code[1], self.decode(code[2]))

    def clone(self, dictionary: list, pseudo: dict):
        self.custom_name = dictionary[CUSTOM_NAME]
        if self.id==VARIABLE_ID:
            self.value = dictionary[VALUE]
        else:
            self.setlimits(dictionary[INPUTLIMIT])
            for index, source_loc in enumerate(dictionary[SOURCES]):
                if source_loc != -1:
                    self.connect(pseudo[source_loc], index)


    def load_to_cluster(self, cluster: list):
        cluster.append(self)
        self.mark=True

    def set_pulse(self,val:int,time_type:int):
        if self.id!=VARIABLE_ID or time_type<0 or time_type>65000:
            return False
        self.book[time_type]=val
        return True

    def clock(self, enable: bool = True):
        if self.id!=VARIABLE_ID:
            return False
        self.inputlimit=INFINITE
        return True

class Variable(Gate):
    pass


class Probe(Gate):
    pass


class NOT(Gate):
    """NOT gate — inverts the input."""
    pass

