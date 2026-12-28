"""Pure pointer and click reference, no host/guest MMIO or app launch."""
from dataclasses import dataclass
from atlas_desktop_layout import HIT_REGIONS
def hit_region(x,y):
    if type(x) is not int or type(y) is not int or not (0<=x<854 and 0<=y<480):return None
    return next((name for name,rx,ry,w,h in HIT_REGIONS if rx<=x<rx+w and ry<=y<ry+h),None)
def relative_move(x,y,dx,dy,*,native=True):
    w,h=(854,480) if native else (512,256)
    if any(type(v) is not int for v in (x,y,dx,dy)):raise ValueError('integer pointer coordinates required')
    return max(0,min(w-1,x+dx)),max(0,min(h-1,y+dy))
@dataclass
class Pointer:
    x:int=427;y:int=240
    connected:bool=False
    down:bool=False
    armed:bool=False
    pressed:str|None=None
    def sample(self,x,y,buttons):
        if (type(x) is not int or type(y) is not int or type(buttons) is not int or
            not 0<=x<854 or not 0<=y<480 or not 0<=buttons<=65535 or
            buttons&~0x800f or not buttons&0x8000):
            self.connected=False;self.down=False;self.armed=False;self.pressed=None
            return None
        self.x,self.y=x,y
        left=bool(buttons&1);region=hit_region(x,y)
        if not self.connected:
            self.connected=True;self.down=left;self.armed=not left;self.pressed=None
            return None
        if not self.armed:
            self.down=left
            if not left:self.armed=True
            return None
        result=None
        if left and not self.down:self.pressed=region
        elif left and self.pressed!=region:self.pressed=None # drag-out cancels
        elif not left and self.down:
            if self.pressed==region:result=self.pressed
            self.pressed=None
        self.down=left
        return result
