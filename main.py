# TOY F1 - touch-only portrait racing game for android (Kivy).
# Tilt the phone left or right to steer (hold the left/right half of the screen if there is no sensor).
# Dodge the slow cars and go as far as you can.
import os, random
from kivy.app import App
from kivy.clock import Clock
from kivy.core.audio import SoundLoader
from kivy.graphics import Color, Rectangle, Ellipse, Triangle, PushMatrix, PopMatrix, Scale
from kivy.uix.label import Label 
from kivy.uix.widget import Widget 
from plyer import accelerometer

W, PY = 100.0, 24.0                         # logical width (height follows the screen), player y
D = os.path.dirname(os.path.abspath(__file__))
ENG = ('lo', 'mid', 'hi')                   # engine loops: idle, mid, high revs (crossfaded by speed)
TILT = -0.25                                # full steer at ~4 m/s2 of tilt; if it steers backwards, use +0.25
COLORS = [(.1, .4, .95), (1, .75, 0), (.1, .75, .35), (.7, .2, .9), (.95, .45, .1), (.1, .8, .85), (.9, .9, .9)]


class Game(Widget):
    def __init__(self, path, **kw):
        super().__init__(**kw)
        self.bp, self.s, self.H, self.hold = path, 1.0, 177.0, {}
        self.snd = {n: SoundLoader.load(os.path.join(D, 'sounds', n + '.wav'))
                    for n in ENG + ('beep', 'go', 'crash', 'ping')}
        try: self.best = int(open(path).read())
        except Exception: self.best = 0
        self.hud = Label(bold=True, halign='left', valign='middle')
        self.spd = Label(bold=True, halign='right', valign='middle')
        self.msg = Label(bold=True, halign='center', valign='middle')
        for l in (self.hud, self.spd, self.msg):
            l.size_hint = (None, None)
            self.add_widget(l)
        self.bind(size=self.resize)
        self.tx = 0.0
        self.sense(True)
        self.start()
        Clock.schedule_interval(self.update, 1 / 60.0)
        
    def resize(self, *a):
        s = self.s = max(self.width, 1) / W
        self.H = max(self.height, 1) / s
        for l, x, y, w, h, fs in ((self.hud, 3, self.H - 16, 55, 14, 5), (self.spd, 52, self.H - 16, 45, 14, 5),
                                  (self.msg, 5, self.H / 2 - 30, 90, 60, 6)):
            l.pos, l.size, l.font_size = (x * s, y * s), (w * s, h * s), fs * s
            l.text_size = l.size 
            
    def sense(self, on):                    # switch the tilt sensor on/off (off while the app is in the background)
        try:
            accelerometer.enable() if on else accelerometer.disable()
            self.sensor = on
        except Exception: self.sensor = False
        
    def steer(self, dt):                    # -1 (left) .. 1 (right)
        a = accelerometer.acceleration if self.sensor else None
        if a and a[0] is not None:
            self.tx += (TILT * a[0] - self.tx) * min(1.0, 12 * dt)
            return max(-1.0, min(1.0, self.tx)) if abs(self.tx) > .12 else 0.0
        k = sum(1 if x > self.width / 2 else -1 for x in self.hold.values())
        return (k > 0) - (k < 0)
        
    def play(self, name):
        s = self.snd[name]
        if s:
            s.stop()
            s.play()
            
    def engine(self, on):
        for n in ENG:
            s = self.snd[n]
            if s:
                s.loop, s.volume = True, 0
                s.play() if on else s.stop()
                
    def mix(self):                          # crossfade the three engine loops by speed
        t = min(self.v / 120.0, 1.0)
        for n, vol in zip(ENG, (1 - 2 * t, 1 - abs(2 * t - 1), 2 * t -1)):
            if self.snd[n]: self.snd[n].volume = .6 * max(0.0, vol)
            
    def start(self):
        self.px, self.v, self.pts, self.dist, self.cars, self.sp = 50.0, 0.0, 0.0, 0.0, [], 40.0
        self.state, self.t, self.wait, self.last = 'count', 0.0, 0.0, 4
        self.msg.text = ''
        self.engine(True)
        
    def crash(self):
        self.state, self.wait = 'over', .8
        self.engine(False)
        self.play('crash')
        self.best = max(self.best, int(self.pts))
        try: open(self.bp, 'w').write(str(self.best))
        except Exception: pass 
        self.msg.text = 'CRASH!\nScore %d     Best %d\n\ntap to race again' % (self.pts, self.best)
        
    def on_touch_down(self, t):
        if self.state == 'over' and self.wait <= 0: self.start()
        self.hold[t.uid] = t.x
        return True
        
    def on_touch_move(self, t): self.hold[t.uid] = t.x
    
    def on_touch_up(self, t): self.hold.pop(t.uid, None)
    
    def update(self, dt):
        dt = min(dt, .05)
        self.t += dt
        self.wait = max(0.0, self.wait - dt)
        if self.state == 'count':           # 3 - 2 - 1 - GO
            n = 3 - int(self.t)
            if n != self.last:
                self.last = n
                if n > 0:
                    self.msg.text = str(n)
                    self.play('beep')
                else:
                    self.msg.text, self.state = 'GO!', 'run'
                    self.play('go')
        if self.state == 'run':
            if self.msg.text == 'GO!' and self.t > 3.8: self.msg.text = ''
            self.v += (min(120.0, 55 + self.pts / 12) - self.v) * min(1.0, 1.2 * dt)
            self.px = min(79.0, max(21.0, self.px + 60 * dt * self.steer(dt)))
            self.dist += self.v * dt
            self.pts += self.v * dt / 10
            self.sp -= self.v * .6 * dt
            if self.sp <= 0:
                self.cars.append([random.uniform(21, 79), self.H + 12, random.choice(COLORS), False])
                self.sp = random.uniform(32, 52)
            for c in self.cars:
                c[1] -= self.v * .6 * dt
                if not c[3] and c[1] < PY - 12:
                    c[3] = True
                    self.pts += 25
                    self.play('ping')
                if abs(c[0] - self.px) < 10 and abs(c[1] - PY) < 16:
                    self.crash()
                    break 
            self.cars = [c for c in self.cars if c[1] > -20]
        if self.state != 'over': self.mix()
        self.hud.text = 'SCORE %d\nBEST %d' % (self.pts, max(self.best, self.pts))
        self.spd.text = '%d km/h' % (self.v * 2.5)
        self.draw()
        
    def car(self, x, y, c):                 # top-down F1 car, nose up, 12 wide x 19 long
        Color(.07, .07, .07)
        for dx, dy, w, h in ((-4.5, 5.5, 3, 4.6), (4.5, 5.5, 3, 4.6), (-4.4, -5.5, 3.4, 5.6), (4.4, -5.5, 3.4, 5.6)):
            Rectangle(pos=(x + dx - w / 2, y + dy - h / 2), size=(w, h))
        Rectangle(pos=(x - 4, y + 5.2), size=(8, .8))
        Rectangle(pos=(x - 4, y - 5.8), size=(8, 1))
        Color(c[0] * .75, c[1] * .75, c[2] * .75)
        Rectangle(pos=(x - 3.6, y - 5), size=(7.2, 6))
        Color(*c)
        Rectangle(pos=(x - 2.2, y - 7), size=(4.4, 11))
        Triangle(points=[x - 2.2, y + 4, x + 2.2, y + 4, x, y + 10])
        Rectangle(pos=(x - 5.5, y + 8.2), size=(11, 1.6))
        Rectangle(pos=(x - 4.5, y - 9.5), size=(9, 2.2))
        Color(1, 1, 1)
        Ellipse(pos=(x - 1.1, y - 1.2), size=(2.2, 2.6))
        
    def draw(self):
        cv, H = self.canvas.before, self.H
        cv.clear()
        with cv:
            PushMatrix()
            Scale(self.s, self.s, 1)
            Color(.12, .5, .16)
            Rectangle(size=(W, H))
            Color(.28, .28, .3)
            Rectangle(pos=(15, 0), size=(70, H))
            i0, off = int(self.dist // 8), self.dist % 8
            for k in range(int(H / 8) + 2):  # scrolling kerbs, grass stripes and centre dashes
                y, odd = k * 8 - off, (k + i0) % 2
                Color(*((.85, .1, .1) if odd else (.95, .95, .95)))
                Rectangle(pos=(10, y), size=(5, 8))
                Rectangle(pos=(85, y), size=(5, 8))
                if odd:
                    Color(.08, .42, .12)
                    Rectangle(pos=(0, y), size=(10, 8))
                    Rectangle(pos=(90, y), size=(10, 8))
                else:
                    Color(.9, .9, .9)
                    Rectangle(pos=(49, y + 1), size=(2, 6))
            for c in self.cars: self.car(c[0], c[1], c[2])
            self.car(self.px, PY, (.9, .08, .08))
            if self.state == 'over':
                Color(1, .55, 0, .9)
                Ellipse(pos=(self.px - 11, PY - 11), size=(22, 22))
                Color(1, 1, .3, .95)
                Ellipse(pos=(self.px - 6, PY - 6), size=(12, 12))
            if self.msg.text:
                Color(0, 0, .55)
                Rectangle(pos=(5, H / 2 - 30), size=(90, 60))
            PopMatrix()
            
            
class F1App(App):
    title = 'Toy F1'
    
    def build(self):
        self.g = Game(os.path.join(self.user_data_dir, 'best.txt'))
        return self.g
        
    def on_pause(self):
        self.g.engine(False)
        self.g.sense(False)
        return True
        
    def on_resume(self):
        self.g.sense(True)
        if self.g.state != 'over': self.g.engine(True)


if __name__ == '__main__':
    F1App().run()
    
    
