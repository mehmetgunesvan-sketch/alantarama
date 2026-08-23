# -*- coding: utf-8 -*-
# URARTU XX1 PRO - Kivy/Pydroid 3 tek dosya
import math
from kivy.app import App
from kivy.clock import Clock
from kivy.core.window import Window
from kivy.graphics import Color, Line, Ellipse, RoundedRectangle
from kivy.metrics import dp, sp
from kivy.properties import NumericProperty
from kivy.uix.button import Button
from kivy.uix.floatlayout import FloatLayout
from kivy.uix.label import Label
from kivy.uix.screenmanager import Screen, ScreenManager, FadeTransition
from kivy.uix.textinput import TextInput
from kivy.uix.widget import Widget

Window.clearcolor=(0,0,0,1)

BLUE=(.03,.42,1,1); CYAN=(.05,.75,1,1); WHITE=(.92,.95,1,1)
GREEN=(.1,.9,.3,1); RED=(1,.08,.04,1)

class NeonButton(Button):
    def __init__(self,**kw):
        kw.setdefault("background_normal",""); kw.setdefault("background_down","")
        kw.setdefault("background_color",(0,0,0,0)); kw.setdefault("color",WHITE)
        kw.setdefault("font_size",sp(12)); kw.setdefault("halign","center"); kw.setdefault("valign","middle")
        super().__init__(**kw); self.bind(pos=self.draw,size=self.draw,state=self.draw); self.text_size=self.size
    def draw(self,*_):
        self.canvas.before.clear()
        with self.canvas.before:
            Color(.008,.012,.02,1); RoundedRectangle(pos=self.pos,size=self.size,radius=[dp(12)])
            Color(*(BLUE if self.state=="down" else (.18,.22,.28,1)))
            Line(rounded_rectangle=(self.x,self.y,self.width,self.height,dp(12)),width=1.2)

def label(parent,text,pos,size,font=14,color=WHITE,bold=False):
    w=Label(text=text,pos_hint=pos,size_hint=(None,None),size=size,font_size=sp(font),
            color=color,bold=bold,halign="center",valign="middle")
    w.bind(size=lambda o,*a:setattr(o,"text_size",o.size)); parent.add_widget(w); return w

class Radar(Widget):
    angle=NumericProperty(45)
    def __init__(self,**kw):
        super().__init__(**kw); self.targets=[]
        self.bind(pos=self.draw,size=self.draw); Clock.schedule_interval(self.tick,1/30)
    def tick(self,dt): self.angle=(self.angle+1.8)%360; self.draw()
    def on_touch_down(self,t):
        if self.collide_point(*t.pos):
            cx,cy=self.center; dx=t.x-cx; dy=t.y-cy; r=min(self.width,self.height)*.46
            if dx*dx+dy*dy<=r*r:
                a=(math.degrees(math.atan2(dx,dy))+360)%360
                d=min(20,math.hypot(dx,dy)/r*20); self.targets.append((a,d))
                if len(self.targets)>9:self.targets.pop(0)
                self.draw(); return True
        return True
    def clear(self): self.targets=[]; self.draw()
    def draw(self,*_):
        self.canvas.clear(); cx,cy=self.center; r=min(self.width,self.height)*.46
        with self.canvas:
            Color(.02,.25,.8,.2); Line(circle=(cx,cy,r+dp(7)),width=4)
            Color(.1,.55,1,.95); Line(circle=(cx,cy,r),width=1.5)
            for i in range(1,9):
                Color(.02,.32,.78,.18); Line(circle=(cx,cy,r*i/8),width=.8)
            for deg in range(0,360,15):
                a=math.radians(deg); Color(.08,.35,.75,.24)
                Line(points=[cx,cy,cx+math.sin(a)*r,cy+math.cos(a)*r],width=.55)
            a=math.radians(self.angle)
            Color(.05,.55,1,.15); Line(points=[cx,cy,cx+math.sin(a)*r,cy+math.cos(a)*r],width=dp(14))
            Color(.2,.75,1,1); Line(points=[cx,cy,cx+math.sin(a)*r,cy+math.cos(a)*r],width=2.6)
            Color(.2,.75,1,1); Ellipse(pos=(cx-dp(4),cy-dp(4)),size=(dp(8),dp(8)))
            for deg,d in self.targets:
                q=math.radians(deg); rr=max(dp(22),r*d/20)
                tx=cx+math.sin(q)*rr; ty=cy+math.cos(q)*rr
                Color(*RED); Ellipse(pos=(tx-dp(5),ty-dp(5)),size=(dp(10),dp(10)))
                Color(1,.15,.05,.3); Ellipse(pos=(tx-dp(10),ty-dp(10)),size=(dp(20),dp(20)))

class UndergroundView(Widget):
    mode="VOXLER"
    def __init__(self,**kw):
        super().__init__(**kw); self.bind(pos=self.draw,size=self.draw); Clock.schedule_interval(self.draw,1/20)
    def draw(self,*_):
        self.canvas.clear(); x,y,w,h=self.x,self.y,self.width,self.height
        with self.canvas:
            Color(.015,.045,.075,1); RoundedRectangle(pos=(x,y),size=(w,h),radius=[dp(10)])
            Color(.18,.28,.38,1); Line(rounded_rectangle=(x,y,w,h,dp(10)),width=1)
            cx=x+w*.52; cy=y+h*.54
            for i in range(8):
                Color(.04,.12+.07*i,.8-.08*i,.22)
                Line(circle=(cx,cy,min(w,h)*(.08+.055*i)),width=1)
            for s,c in [(0.38,(.03,.1,.85,.7)),(.30,(.05,.7,.9,.8)),(.23,(.05,.95,.2,.9)),(.16,(.95,.95,.02,1)),(.10,(1,.4,.02,1)),(.055,(1,.03,.02,1))]:
                Color(*c); Ellipse(pos=(cx-w*s/2,cy-h*s*.25),size=(w*s,h*s*.5))
            Color(.7,.8,.9,.4)
            for i in range(6):
                xx=x+w*.12+w*.66*i/5; yy=y+h*.15+h*.7*i/5
                Line(points=[xx,y+h*.15,xx,y+h*.85],width=.5)
                Line(points=[x+w*.12,yy,x+w*.78,yy],width=.5)

class Login(Screen):
    def __init__(self,**kw):
        super().__init__(**kw); r=FloatLayout(); self.add_widget(r)
        label(r,"URARTU XX1 PRO",{"center_x":.5,"top":.82},(dp(420),dp(50)),28,WHITE,True)
        label(r,"GÜVENLİ GİRİŞ",{"center_x":.5,"top":.74},(dp(300),dp(35)),17,BLUE,True)
        self.inp=TextInput(password=True,multiline=False,hint_text="Şifre",size_hint=(None,None),
                           size=(dp(240),dp(50)),pos_hint={"center_x":.5,"center_y":.53},
                           font_size=sp(20),halign="center")
        r.add_widget(self.inp)
        b=NeonButton(text="GİRİŞ",size_hint=(None,None),size=(dp(240),dp(52)),
                     pos_hint={"center_x":.5,"center_y":.42}); b.bind(on_release=self.go); r.add_widget(b)
        self.msg=label(r,"",{"center_x":.5,"center_y":.32},(dp(300),dp(35)),13,RED)
    def go(self,*_):
        if self.inp.text=="2540":
            self.inp.text=""; self.msg.text=""; App.get_running_app().sm.current="alan"
        else:self.msg.text="HATALI ŞİFRE"

class Alan(Screen):
    def __init__(self,**kw):
        super().__init__(**kw); r=FloatLayout(); self.add_widget(r)
        label(r,"URARTU XX1 PRO",{"center_x":.5,"top":.975},(dp(420),dp(40)),22,WHITE,True)
        label(r,"ALAN TARAMA",{"center_x":.5,"top":.935},(dp(300),dp(30)),17,BLUE,True)
        q=NeonButton(text="◉ BLUETOOTH\nHC-06",size_hint=(None,None),size=(dp(125),dp(56)),pos_hint={"x":.012,"top":.965}); r.add_widget(q)
        q=NeonButton(text="◉ SESLİ ASİSTAN ●",size_hint=(None,None),size=(dp(145),dp(56)),pos_hint={"right":.988,"top":.965}); r.add_widget(q)
        self.radar=Radar(size_hint=(None,None),size=(dp(440),dp(440)),pos_hint={"center_x":.5,"top":.80}); r.add_widget(self.radar)
        left=[("◉\nSERBEST MOD",self.free),("◎\nHEDEFLER",self.targets),("▥\nTEMİZLE",self.clear),("⚙\nAYARLAR",self.info)]
        right=[("〽\nNANO SANİYE\nVERİ ANALİZİ",self.info),("◇\nYER ALTI\nGÖRÜNTÜLEME",self.ug),("▣\nKAYIT",self.info),("?\nYARDIM",self.info)]
        for i,(t,f) in enumerate(left):
            q=NeonButton(text=t,size_hint=(None,None),size=(dp(115),dp(70)),pos_hint={"x":.012,"top":.77-i*.125}); q.bind(on_release=f); r.add_widget(q)
        for i,(t,f) in enumerate(right):
            q=NeonButton(text=t,size_hint=(None,None),size=(dp(132),dp(70)),pos_hint={"right":.988,"top":.77-i*.125}); q.bind(on_release=f); r.add_widget(q)
        self.status=label(r,"SİSTEM: AKTİF   |   TARAMA MODU: SERBEST MOD   |   BATARYA: 87%",{"center_x":.5,"top":.19},(dp(720),dp(32)),11,GREEN,True)
        label(r,"YÖN 45° Kuzey Doğu     |     SİNYAL GÜCÜ 78%     |     DERİNLİK 12.4 m",{"center_x":.5,"top":.235},(dp(720),dp(55)),14,WHITE,True)
        self.cap=label(r,"• Radar ekranına dokunarak hedef işaretleyin.",{"center_x":.5,"top":.145},(dp(700),dp(28)),11,BLUE)
        label(r,"YER ALTI GÖRÜNTÜLEME",{"center_x":.5,"top":.095},(dp(420),dp(30)),17,BLUE,True)
    def free(self,*_): self.status.text="SİSTEM: AKTİF   |   TARAMA MODU: SERBEST MOD   |   BATARYA: 87%"
    def targets(self,*_): self.status.text="SİSTEM: AKTİF   |   TARAMA MODU: HEDEFLER   |   BATARYA: 87%"
    def clear(self,*_): self.radar.clear(); self.cap.text="• Hedef listesi temizlendi."
    def info(self,*_): self.cap.text="• İşlev arayüzü hazır; gerçek sensör verisi bekleniyor."
    def ug(self,*_): App.get_running_app().sm.current="underground"

class Underground(Screen):
    def __init__(self,**kw):
        super().__init__(**kw); r=FloatLayout(); self.add_widget(r)
        label(r,"YER ALTI GÖRÜNTÜLEME",{"center_x":.5,"top":.975},(dp(450),dp(40)),20,BLUE,True)
        modes=[("2D GÖRÜNÜM","2D"),("3D GÖRÜNÜM","3D"),("4D GÖRÜNÜM","4D"),("VOXLER GÖRÜNÜMÜ","VOXLER")]
        for i,(t,m) in enumerate(modes):
            q=NeonButton(text=t,size_hint=(.23,None),height=dp(48),pos_hint={"x":.01+i*.245,"top":.925})
            q.bind(on_release=lambda b,*_:self.setmode(m)); r.add_widget(q)
        self.view=UndergroundView(size_hint=(.97,.60),pos_hint={"x":.015,"top":.86}); r.add_widget(self.view)
        tools=["⊕ YAKINLAŞTIR","⊖ UZAKLAŞTIR","↻ DÖNDÜR","◇ KESİT AL","● RENK HARİTASI","⌗ ÖLÇÜM","▣ EKRAN GÖRÜNTÜSÜ"]
        for i,t in enumerate(tools):
            r.add_widget(NeonButton(text=t,size_hint=(.135,None),height=dp(58),pos_hint={"x":.01+i*.14,"top":.24},font_size=sp(10)))
        q=NeonButton(text="← ALAN TARAMAYA DÖN",size_hint=(None,None),size=(dp(220),dp(48)),pos_hint={"center_x":.5,"y":.035}); q.bind(on_release=lambda *_:setattr(App.get_running_app().sm,"current","alan")); r.add_widget(q)
    def setmode(self,m): self.view.mode=m; self.view.draw()

class Main(App):
    def build(self):
        self.sm=ScreenManager(transition=FadeTransition(duration=.1))
        self.sm.add_widget(Login(name="login")); self.sm.add_widget(Alan(name="alan")); self.sm.add_widget(Underground(name="underground"))
        return self.sm

if __name__=="__main__": Main().run()
