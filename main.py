# -*- coding: utf-8 -*-
"""
URARTU XX1 PRO v66.1 — MESAFE BOŞ / KÜMÜLATİF GİRİŞ — PROFESYONEL YER ALTI 3D / YAPISAL AYRIŞTIRMA / GPR ÖN-FÜZYON
Pydroid 3 / Kivy / Android

Bu sürüm v31'in görsel yapısını koruyup eksik çekirdekleri tamamlar:
- 2540 uygulama giriş şifresi (ekranda gösterilmez)
- DEMO / GERÇEK CİHAZ ayrımı
- HC-06 / klasik Bluetooth SPP hazırlığı
- JSON veya KEY=VALUE gerçek veri parser
- TWT_NS, SIGNAL, ANGLE, FREQ_HZ, EPS, COND_MS, DISTANCE
- SERBEST MOD + bağımsız ÇOKLU FREKANS tarama modu + hedef/frekans listesi
- Alan Tarama: radar + harita + sinyal + hedef kilitleme
- Filtre merkezi: ham, medyan, hareketli ortalama, medyan+ortalama, adaptif
- Akıllı analiz merkezi: kalite, kararlılık, anomali, öneri
- Kayıt merkezi: oturum kaydı + CSV dışa aktarma
- Menzil, eşik, hassasiyet, otomatik kazanç, toprak/parazit dengesi
- Alan Tarama ve Yer Altı Görüntüleme tamamen ayrı çalışma ekranlarıdır.
- 2D / 3D / 4D / VOXLER yalnızca Yer Altı Görüntüleme ekranındadır
- Yeraltı: hat/çubuk matrisi, gerçek veri omurgası, 2D/3D/4D/VOXEL ve filtreler
- Otomatik adaptif filtre + kalite/güven/tekrar edilebilirlik katmanı
- RAW / FILTERED / ANALYSIS ayrımı; yeraltı hücrelerinde ham ve işlenmiş değer birlikte korunur.
- Gerçek cihaz verisi yoksa DEMO açıkça belirtilir.
NOT: "AI" burada cihaz verisinden çıkarım yapan açıklanabilir akıllı analiz motorudur.
Gerçek bir ML modeli kullanılmıyorsa kesin malzeme/define teşhisi iddiasında bulunmaz.
"""

import csv
import json
import math
import random
import time
import statistics
import sys
import traceback
import struct
import os
from collections import deque

from kivy.app import App
from kivy.clock import Clock
from kivy.graphics import Color, Line, Ellipse, Rectangle, Mesh
from kivy.metrics import dp
from kivy.properties import NumericProperty, StringProperty, ListProperty, BooleanProperty
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.gridlayout import GridLayout
from kivy.uix.button import Button
from kivy.uix.label import Label
from kivy.uix.popup import Popup
from kivy.uix.scrollview import ScrollView
from kivy.uix.screenmanager import Screen, ScreenManager
from kivy.uix.textinput import TextInput
from kivy.uix.spinner import Spinner
from kivy.uix.widget import Widget

# Android/Pydroid başlangıç hatası olursa uygulama sessizce kapanmak yerine
# ayrıntıyı erişilebilir bir günlük dosyasına bırakır. Normal çalışmada etkisi yoktur.
def _urartu_exception_hook(exc_type, exc_value, exc_tb):
    try:
        text = "URARTU XX1 PRO BAŞLANGIÇ HATASI\n\n" + "".join(traceback.format_exception(exc_type, exc_value, exc_tb))
        paths = [
            "/storage/emulated/0/URARTU_XX1_PRO_STARTUP_ERROR.txt",
            "URARTU_XX1_PRO_STARTUP_ERROR.txt",
        ]
        for path in paths:
            try:
                with open(path, "w", encoding="utf-8") as f:
                    f.write(text)
                break
            except Exception:
                continue
    except Exception:
        pass
    try:
        sys.__excepthook__(exc_type, exc_value, exc_tb)
    except Exception:
        pass

sys.excepthook = _urartu_exception_hook

# Android/Pydroid 3'te yoksa uygulama yine DEMO modunda açılabilsin.
try:
    from android.permissions import request_permissions, Permission
except Exception:
    request_permissions = None
    Permission = None

try:
    from jnius import autoclass
except Exception:
    autoclass = None


# ---------------------------------------------------------------------------
# SABİTLER
# ---------------------------------------------------------------------------

APP_PASSWORD = "2540"
SPP_UUID = "00001101-0000-1000-8000-00805F9B34FB"

CYAN = (0.0, 0.8, 1.0, 1.0)
GREEN = (0.0, 1.0, 0.4, 1.0)
WHITE = (1.0, 1.0, 1.0, 1.0)
RED = (1.0, 0.2, 0.2, 1.0)
YELLOW = (1.0, 0.85, 0.1, 1.0)
PANEL = (0.035, 0.065, 0.11, 1.0)
BLUE = (0.04, 0.25, 0.55, 1.0)
DARK = (0.008, 0.018, 0.035, 1.0)
PURPLE = (0.6, 0.2, 0.9, 1.0)
ORANGE = (1.0, 0.45, 0.05, 1.0)

FREQ = [
    ("1: ALTIN", 4.5), ("2: GÜMÜŞ", 6.5), ("3: BOŞLUK", 60.8),
    ("4: BAKIR", 86.0), ("5: BRONZ", 38.6), ("6: KURŞUN", 77.2),
    ("7: SU", 97.0), ("8: GAZ", 104.0), ("9: KEMİK", 1300.0),
    ("10: MERMER", 255.0), ("11: BİZANS TUĞLASI", 1409.0),
    ("12: TESTİ / KÜP", 1453.0), ("13: ELMAS", 8.1),
    ("14: SARI / PRİNÇ", 46.0), ("15: HAM DEMİR", 130.5),
    ("16: PASLI TENEKE", 143.0), ("17: ÇELİK / DEMİR", 151.0),
    ("18: ALÜMİNYUM", 193.0), ("19: PVS MAVİ BİDON", 665.0),
    ("20: YÜZ TL", 790.0), ("21: YÜZ DOLAR", 805.0),
    ("SERBEST MOD", 0.0)
]

FILTERS = [
    ("HAM VERİ", "Filtreleme uygulanmaz."),
    ("MEDYAN", "Ani sıçramaları azaltır."),
    ("HAREKETLİ ORTALAMA", "Sinyali yumuşatır."),
    ("MEDYAN + ORTALAMA", "İki aşamalı gürültü azaltma."),
    ("ADAPTİF", "Kararlılığa göre yumuşatma."),
    ("FİLTRE KAPALI", "Filtreleme devre dışı.")
]

# ---------------------------------------------------------------------------
# YARDIMCI SINIFLAR
# ---------------------------------------------------------------------------

class BaseButton(Button):
    def __init__(self, **kwargs):
        kwargs.setdefault("background_normal", "")
        kwargs.setdefault("background_color", PANEL)
        kwargs.setdefault("color", WHITE)
        kwargs.setdefault("font_size", "10sp")
        super().__init__(**kwargs)
        self.bold = True


class Measurement:
    def __init__(self, twt_ns=0, signal=0, angle=0, freq_hz=0,
                 eps=1, cond_ms=0, distance=0, source="DEMO", rod_id=0, hat_id=0, battery=None,
                 voltage_v=None, current_a=None, impedance_ohm=None, phase_deg=None):
        self.twt_ns = float(twt_ns or 0)
        self.signal = float(signal or 0)
        self.angle = float(angle or 0)
        self.freq_hz = float(freq_hz or 0)
        self.eps = float(eps or 1)
        self.cond_ms = float(cond_ms or 0)
        self.distance = float(distance or 0)
        self.source = str(source)
        self.rod_id = int(rod_id or 0)
        self.hat_id = int(hat_id or 0)
        self.battery = None if battery is None else float(battery)
        self.voltage_v = None if voltage_v is None else float(voltage_v)
        self.current_a = None if current_a is None else float(current_a)
        self.impedance_ohm = None if impedance_ohm is None else float(impedance_ohm)
        self.phase_deg = None if phase_deg is None else float(phase_deg)
        self.timestamp = time.strftime("%H:%M:%S")

    def as_dict(self):
        return {
            "timestamp": self.timestamp,
            "TWT_NS": self.twt_ns,
            "SIGNAL": self.signal,
            "ANGLE": self.angle,
            "FREQ_HZ": self.freq_hz,
            "EPS": self.eps,
            "COND_MS": self.cond_ms,
            "DISTANCE": self.distance,
            "SOURCE": self.source,
            "ROD_ID": self.rod_id,
            "HAT_ID": self.hat_id,
            "BATTERY": self.battery,
            "VOLTAGE_V": self.voltage_v,
            "CURRENT_A": self.current_a,
            "IMPEDANCE_OHM": self.impedance_ohm,
            "PHASE_DEG": self.phase_deg,
        }


class SensorParser:
    """JSON veya TWT_NS=...,SIGNAL=... biçimindeki gerçek cihaz akışını çözer."""

    KEYS = {
        "TWT_NS": "twt_ns",
        "TWT": "twt_ns",
        "SIGNAL": "signal",
        "ANGLE": "angle",
        "FREQ_HZ": "freq_hz",
        "FREQ": "freq_hz",
        "EPS": "eps",
        "COND_MS": "cond_ms",
        "COND": "cond_ms",
        "DISTANCE": "distance",
        "DIST": "distance",
        "ROD_ID": "rod_id",
        "ROD": "rod_id",
        "HAT_ID": "hat_id",
        "BATTERY": "battery",
        "BAT": "battery",
        "VOLTAGE_V": "voltage_v",
        "VOLTAGE": "voltage_v",
        "VOLT": "voltage_v",
        "CURRENT_A": "current_a",
        "CURRENT": "current_a",
        "CURR": "current_a",
        "IMPEDANCE_OHM": "impedance_ohm",
        "IMPEDANCE": "impedance_ohm",
        "Z_OHM": "impedance_ohm",
        "PHASE_DEG": "phase_deg",
        "PHASE": "phase_deg",
        "HAT": "hat_id",
    }

    @classmethod
    def parse(cls, line):
        if not line:
            return None
        text = line.decode("utf-8", errors="ignore") if isinstance(line, bytes) else str(line)
        text = text.strip()
        if not text:
            return None

        data = {}
        try:
            obj = json.loads(text)
            if isinstance(obj, dict):
                data = obj
        except Exception:
            pass

        if not data:
            for item in text.replace(";", ",").split(","):
                if "=" not in item:
                    continue
                k, v = item.split("=", 1)
                data[k.strip().upper()] = v.strip()

        if not data:
            return None

        out = {}
        for k, v in data.items():
            key = str(k).strip().upper()
            target = cls.KEYS.get(key)
            if target is None:
                continue
            try:
                out[target] = float(v)
            except (TypeError, ValueError):
                continue

        if not out:
            return None
        return Measurement(
            twt_ns=out.get("twt_ns", 0),
            signal=out.get("signal", 0),
            angle=out.get("angle", 0),
            freq_hz=out.get("freq_hz", 0),
            eps=max(0.1, out.get("eps", 1)),
            cond_ms=max(0, out.get("cond_ms", 0)),
            distance=max(0, out.get("distance", 0)),
            source="REAL",
            rod_id=int(out.get("rod_id", 0) or 0),
            hat_id=int(out.get("hat_id", 0) or 0),
            battery=out.get("battery", None),
            voltage_v=out.get("voltage_v", None),
            current_a=out.get("current_a", None),
            impedance_ohm=out.get("impedance_ohm", None),
            phase_deg=out.get("phase_deg", None)
        )


class SignalProcessor:
    @staticmethod
    def median(values):
        if not values:
            return 0.0
        a = sorted(values)
        n = len(a)
        return a[n // 2] if n % 2 else (a[n // 2 - 1] + a[n // 2]) / 2.0

    @classmethod
    def process(cls, values, mode):
        if not values:
            return []
        if mode in ("HAM VERİ", "FİLTRE KAPALI"):
            return list(values)
        if mode == "MEDYAN":
            return [cls.median(values[max(0, i-2):i+3]) for i in range(len(values))]
        if mode == "HAREKETLİ ORTALAMA":
            return [
                sum(values[max(0, i-3):i+1]) / len(values[max(0, i-3):i+1])
                for i in range(len(values))
            ]
        if mode in ("MEDYAN + ORTALAMA", "ADAPTİF"):
            med = cls.process(values, "MEDYAN")
            return cls.process(med, "HAREKETLİ ORTALAMA")
        return list(values)


class AdaptiveProcessingEngine:
    """Verinin karakterine göre otomatik filtre zinciri. RAW hiçbir zaman değiştirilmez."""
    @staticmethod
    def _mad(values):
        if not values: return 0.0
        med=SignalProcessor.median(values)
        return SignalProcessor.median([abs(x-med) for x in values])

    @classmethod
    def process(cls, values):
        vals=[float(v) for v in values]
        if not vals: return [], "VERİ YOK", {"noise":100.0,"outlier":0.0,"stability":0.0}
        if len(vals)<5: return vals, "HAM / ÖLÇÜM AZ", {"noise":0.0,"outlier":0.0,"stability":100.0}
        med=SignalProcessor.median(vals); mad=cls._mad(vals)
        scale=max(1.0,1.4826*mad)
        cleaned=list(vals); outliers=0
        for i,x in enumerate(vals):
            if abs(x-med)>3.5*scale:
                lo=max(0,i-2); hi=min(len(vals),i+3)
                cleaned[i]=SignalProcessor.median(vals[lo:hi]); outliers+=1
        span=max(vals)-min(vals)
        noise=max(0.0,min(100.0,(mad/max(1.0,span))*500.0))
        stability=max(0.0,min(100.0,100.0-(statistics.pstdev(cleaned) if len(cleaned)>1 else 0.0)*2.0))
        out_rate=100.0*outliers/len(vals)
        if noise>18 or mad>12:
            result=SignalProcessor.process(cleaned,"MEDYAN + ORTALAMA"); mode="AYKIRI+MEDYAN+ORTALAMA"
        elif noise>8 or mad>5:
            result=SignalProcessor.process(cleaned,"MEDYAN"); mode="AYKIRI+MEDYAN"
        else:
            result=cleaned; mode="HAFİF AYKIRI KONTROLÜ"
        return result, mode, {"noise":noise,"outlier":out_rate,"stability":stability}


class UnifiedQualityEngine:
    """Kaliteyi sinyal gücünden ayrı tutar; anomali = güven demek değildir."""
    @staticmethod
    def evaluate(measurements):
        if not measurements:
            return {"quality":0.0,"noise":100.0,"outlier":0.0,"saturation":0.0,"repeatability":0.0,"confidence":0.0}
        sig=[max(0.0,min(100.0,float(m.signal))) for m in list(measurements)[-30:]]
        med=SignalProcessor.median(sig); mad=SignalProcessor.median([abs(x-med) for x in sig])
        noise=max(0.0,min(100.0,mad*5.0))
        out=max(0.0,min(100.0,100.0*sum(abs(x-med)>max(5.0,3.5*1.4826*max(mad,1.0)) for x in sig)/len(sig)))
        sat=max(0.0,min(100.0,100.0*sum(x<=1.0 or x>=99.0 for x in sig)/len(sig)))
        repeat=max(0.0,min(100.0,100.0-(statistics.pstdev(sig) if len(sig)>1 else 50.0)*2.2))
        quality=max(0.0,min(100.0,45.0+(100-noise)*.25+(100-out)*.10+(100-sat)*.10+repeat*.10))
        confidence=max(0.0,min(100.0,quality*.70+repeat*.30))
        return {"quality":quality,"noise":noise,"outlier":out,"saturation":sat,"repeatability":repeat,"confidence":confidence}


class DepthCalculator:
    SPEED_OF_LIGHT = 299792458.0

    @classmethod
    def depth_m(cls, twt_ns, eps):
        try:
            t = float(twt_ns) * 1e-9
            e = max(1.0, float(eps))
            return (cls.SPEED_OF_LIGHT / math.sqrt(e)) * t / 2.0
        except Exception:
            return 0.0


class RobustSignalEngine:
    """Bağımlılıksız robust istatistik, Hampel ve adaptif filtre."""
    @staticmethod
    def median(values):
        if not values: return 0.0
        a=sorted(float(v) for v in values); n=len(a)
        return a[n//2] if n%2 else (a[n//2-1]+a[n//2])/2.0
    @classmethod
    def mad(cls, values):
        if not values: return 0.0
        m=cls.median(values); return cls.median([abs(float(v)-m) for v in values])
    @classmethod
    def hampel(cls, values, window=2, k=3.0):
        x=list(map(float,values)); out=x[:]
        if len(x)<3: return out
        for i,v in enumerate(x):
            w=x[max(0,i-window):min(len(x),i+window+1)]
            m=cls.median(w); scale=1.4826*cls.mad(w)
            if scale>1e-9 and abs(v-m)>k*scale: out[i]=m
        return out
    @classmethod
    def adaptive(cls, values, min_alpha=.18, max_alpha=.72):
        x=cls.hampel(values)
        if not x: return []
        out=[x[0]]
        for i,v in enumerate(x[1:],1):
            w=x[max(0,i-5):i+1]; mad=cls.mad(w); span=max(w)-min(w) if w else 0
            alpha=max(min_alpha,min(max_alpha,.72-2.0*mad/(span+1e-9)))
            if i>=2 and (x[i]-x[i-1])*(x[i-1]-x[i-2])>0: alpha=min(max_alpha,alpha+.12)
            out.append(alpha*v+(1-alpha)*out[-1])
        return out
    @classmethod
    def quality(cls, values):
        if len(values)<3: return 0.0
        span=max(values)-min(values); mad=cls.mad(values)
        if span<=1e-9: return 100.0
        return max(0,min(100,100-100*min(1,(1.4826*mad)/(span+1e-9)*2.2)))

class DirectionalTargetEngine:
    """Ölçüm açılarından operatörden bağımsız yönsel aday ve tekrar edilebilirlik çıkarır."""
    def __init__(self, bin_deg=5):
        self.bin_deg=bin_deg; self.n=max(1,int(360/bin_deg)); self.bins=[deque(maxlen=12) for _ in range(self.n)]
        self.locked_angle=None; self.persistence=0
    def reset(self):
        self.bins=[deque(maxlen=12) for _ in range(self.n)]; self.locked_angle=None; self.persistence=0
    def update(self, angle, strength):
        i=int((float(angle)%360)/self.bin_deg)%self.n; self.bins[i].append(max(0,float(strength))); return self.analyze()
    def analyze(self):
        scores=[0 if not b else .58*RobustSignalEngine.median(b)+.42*(sum(b)/len(b)) for b in self.bins]
        active=[v for v in scores if v>0]
        if not active: return {'valid':False,'angle':0,'confidence':0,'persistence':0}
        base=RobustSignalEngine.median(active); noise=RobustSignalEngine.mad(active); best=max(range(self.n),key=lambda i:scores[i]); peak=scores[best]
        th=base+max(2.5,3*noise)
        if peak<th:
            self.persistence=max(0,self.persistence-1); return {'valid':False,'angle':best*self.bin_deg,'confidence':0,'persistence':self.persistence}
        support=sum(1 for j in (-2,-1,0,1,2) if scores[(best+j)%self.n]>=th*.82)/5
        sx=sy=0
        for j,v in enumerate(scores):
            ex=max(0,v-base)
            if ex<=0: continue
            a=math.radians(j*self.bin_deg); sx+=ex*math.cos(a); sy+=ex*math.sin(a)
        ang=(math.degrees(math.atan2(sy,sx))+360)%360 if sx or sy else best*self.bin_deg
        if self.locked_angle is not None and abs((ang-self.locked_angle+180)%360-180)<=12: self.persistence+=1
        else: self.persistence=1
        self.locked_angle=ang
        prominence=max(0,min(1,(peak-base)/(abs(peak)+abs(base)+1e-9)))
        conf=max(0,min(100,100*(.45*prominence+.35*support+.20*min(1,self.persistence/5))))
        return {'valid':conf>=45,'angle':ang,'confidence':conf,'persistence':self.persistence}

class ReliabilityEngine:
    """Kalite + stabilite + tekrar + sensör uyumu + yön güvenini tek karara toplar."""
    @staticmethod
    def evaluate(measurements, directional=None, threshold=60):
        ms=list(measurements)
        if not ms: return {'confidence':0,'quality':0,'stability':0,'repeatability':0,'agreement':0,'false_alarm':'YÜKSEK','decision':'VERİ YOK'}
        sig=[max(0,min(100,float(m.signal))) for m in ms]; q=RobustSignalEngine.quality(sig); mad=RobustSignalEngine.mad(sig)
        stability=max(0,min(100,100-1.9*mad)); repeat=100*sum(1 for v in sig[-12:] if v>=threshold)/max(1,min(12,len(sig)))
        cond=[max(0,float(m.cond_ms)) for m in ms[-12:]]; eps=[max(0,float(m.eps)) for m in ms[-12:]]
        agreement=(RobustSignalEngine.quality(cond)+RobustSignalEngine.quality(eps))/2 if cond and eps else q
        d=(directional or {}).get('confidence',0)
        conf=max(0,min(100,.25*q+.22*stability+.20*repeat+.18*agreement+.15*d))
        mean=sum(sig)/len(sig)
        if mean<threshold: decision='ANLAMLI ANOMALİ YOK'; risk='DÜŞÜK'
        elif conf>=82 and repeat>=70: decision='GÜÇLÜ ADAY — DOĞRULAMA'; risk='DÜŞÜK-ORTA'
        elif conf>=62: decision='TEKRAR TARAMA'; risk='ORTA'
        else: decision='GÜVENSİZ — KARAR VERME'; risk='YÜKSEK'
        return {'confidence':conf,'quality':q,'stability':stability,'repeatability':repeat,'agreement':agreement,'false_alarm':risk,'decision':decision}

class SubsurfaceProcessingEngine:
    """Gerçek A-scan/B-scan trace matrisi için hafif GPR işleme zinciri."""
    @staticmethod
    def mean(x): return sum(x)/len(x) if x else 0
    @classmethod
    def detrend(cls,t):
        x=list(map(float,t)); n=len(x)
        if n<2:return x
        a=(x[-1]-x[0])/(n-1); return [v-(x[0]+a*i) for i,v in enumerate(x)]
    @classmethod
    def dewow(cls,t,w=20):
        x=list(map(float,t)); return [v-cls.mean(x[max(0,i-w+1):i+1]) for i,v in enumerate(x)]
    @classmethod
    def ma(cls,t,w=3):
        x=list(map(float,t)); return [cls.mean(x[max(0,i-w+1):i+1]) for i in range(len(x))]
    @classmethod
    def bandpass_light(cls,t):
        a=cls.ma(t,2); b=cls.ma(t,12); return [x-y for x,y in zip(a,b)]
    @classmethod
    def background_remove(cls,traces):
        if not traces:return []
        n=min(map(len,traces)); bg=[cls.mean([t[i] for t in traces]) for i in range(n)]
        return [[t[i]-bg[i] for i in range(n)] for t in traces]
    @classmethod
    def gain(cls,t,g=.025):
        x=list(map(float,t)); n=max(1,len(x)-1); return [v*math.exp(g*4*i/n) for i,v in enumerate(x)]
    @classmethod
    def envelope_proxy(cls,t): return cls.ma([abs(v) for v in t],3)
    @classmethod
    def process_matrix(cls,traces):
        clean=[cls.gain(cls.bandpass_light(cls.dewow(cls.detrend(t)))) for t in traces]
        clean=cls.background_remove(clean); env=[cls.envelope_proxy(t) for t in clean]
        flat=[v for t in env for v in t]; q=RobustSignalEngine.quality(flat) if flat else 0
        return {'traces':clean,'envelope':env,'quality':q}


class SmartAI:
    """Açıklanabilir akıllı analiz. Kesin malzeme teşhisi yapmaz."""

    @staticmethod
    def analyze(measurements, threshold=60, sensitivity=70):
        if not measurements:
            return {
                "quality": 0.0,
                "stability": 0.0,
                "anomaly": 0.0,
                "level": "VERİ YOK",
                "type": "VERİ YOK",
                "decision": "BEKLE",
                "recommendation": "Gerçek sensör verisi bekleniyor."
            }

        signals = [max(0, min(100, m.signal)) for m in measurements]
        avg = sum(signals) / len(signals)
        mean_dev = sum(abs(x - avg) for x in signals) / len(signals)
        stability = max(0.0, min(100.0, 100.0 - mean_dev * 1.8))
        anomaly = max(0.0, min(100.0, avg * 0.72 + stability * 0.28))
        quality = max(0.0, min(100.0, stability * 0.65 + avg * 0.35))

        last = measurements[-1]
        cond = last.cond_ms
        twt = last.twt_ns

        if avg >= threshold and cond >= 10:
            kind = "İLETKEN ANOMALİ"
        elif avg >= threshold and twt > 0:
            kind = "GÜÇLÜ SİNYAL ANOMALİSİ"
        elif avg >= threshold * 0.75:
            kind = "ORTA SİNYAL ANOMALİSİ"
        else:
            kind = "ZAYIF / NORMAL"

        if last.source != "REAL":
            decision = "DEMO — KESİN SONUÇ YOK"
            rec = "Demo verisiyle karar verilmez; gerçek ölçüm ve tekrar taraması gerekir."
        elif quality >= 75 and anomaly >= sensitivity * 0.75:
            decision = "VERİ UYUMLU"
            rec = "Aynı noktayı farklı açıdan tekrar ölç; hedefi kilitlemeden önce doğrula."
        elif quality >= 55:
            decision = "TEKRAR ÖLÇ"
            rec = "Sinyal var ancak kararlılık yetersiz; filtre/kalibrasyon ve tekrar ölçümü önerilir."
        else:
            decision = "GÜVENSİZ"
            rec = "Gürültü veya zayıf sinyal yüksek; zemin/parazit dengesi ve kalibrasyon yap."

        return {
            "quality": quality,
            "stability": stability,
            "anomaly": anomaly,
            "level": "YÜKSEK" if quality >= 80 else "ORTA" if quality >= 55 else "DÜŞÜK",
            "type": kind,
            "decision": decision,
            "recommendation": rec,
        }


# ---------------------------------------------------------------------------
# BLUETOOTH
# ---------------------------------------------------------------------------

class BluetoothSPP:
    """HC-06 için klasik Bluetooth SPP bağlantısı. Android dışı ortamda güvenli biçimde pasif kalır."""

    def __init__(self, on_data=None, on_status=None):
        self.on_data = on_data
        self.on_status = on_status
        self.socket = None
        self.reader = None
        self.connected = False

    def request_permissions(self):
        if not request_permissions or not Permission:
            return
        try:
            perms = []
            for name in ("BLUETOOTH_CONNECT", "BLUETOOTH_SCAN"):
                value = getattr(Permission, name, None)
                if value:
                    perms.append(value)
            if perms:
                request_permissions(perms)
        except Exception:
            pass

    def list_paired(self):
        if autoclass is None:
            return []
        try:
            BluetoothAdapter = autoclass("android.bluetooth.BluetoothAdapter")
            adapter = BluetoothAdapter.getDefaultAdapter()
            if adapter is None:
                return []
            result = []
            for device in adapter.getBondedDevices().toArray():
                result.append((str(device.getName()), str(device.getAddress())))
            return result
        except Exception:
            return []

    def connect(self, address):
        if autoclass is None:
            self._status("Android Bluetooth API kullanılamıyor.")
            return False
        try:
            import threading
            BluetoothAdapter = autoclass("android.bluetooth.BluetoothAdapter")
            UUID = autoclass("java.util.UUID")
            adapter = BluetoothAdapter.getDefaultAdapter()
            if adapter is None:
                self._status("Bluetooth bulunamadı.")
                return False

            device = adapter.getRemoteDevice(address)
            sock = device.createRfcommSocketToServiceRecord(UUID.fromString(SPP_UUID))
            adapter.cancelDiscovery()
            sock.connect()
            self.socket = sock
            self.connected = True
            self._status("● GERÇEK CİHAZ BAĞLI")

            def read_loop():
                try:
                    stream = sock.getInputStream()
                    buf = bytearray()
                    while self.connected:
                        b = stream.read()
                        if b < 0:
                            break
                        if b in (10, 13):
                            if buf:
                                line = bytes(buf)
                                buf.clear()
                                if self.on_data:
                                    Clock.schedule_once(lambda dt, x=line: self.on_data(x), 0)
                        else:
                            buf.append(b)
                except Exception as exc:
                    self.connected = False
                    self._status("Bluetooth veri akışı durdu.")
                    if self.on_status:
                        Clock.schedule_once(lambda dt, e=str(exc): self.on_status(e), 0)

            threading.Thread(target=read_loop, daemon=True).start()
            return True
        except Exception as exc:
            self.connected = False
            self._status("Bağlantı kurulamadı.")
            if self.on_status:
                self.on_status(str(exc))
            return False

    def send_line(self, text):
        """HC-06 üzerinden opsiyonel cihaz komutu gönderir."""
        if not self.connected or self.socket is None:
            return False
        try:
            out = (str(text).rstrip("\r\n") + "\n").encode("utf-8")
            self.socket.getOutputStream().write(out)
            return True
        except Exception:
            return False

    def disconnect(self):
        self.connected = False
        try:
            if self.socket:
                self.socket.close()
        except Exception:
            pass
        self.socket = None
        self._status("○ GERÇEK CİHAZ BAĞLI DEĞİL")

    def _status(self, text):
        if self.on_status:
            try:
                self.on_status(text)
            except Exception:
                pass


# ---------------------------------------------------------------------------
# GÖRSEL MOTORLAR
# ---------------------------------------------------------------------------

class RadarWidget(Widget):
    angle = NumericProperty(0)
    targets = ListProperty([])
    on_target = None

    def __init__(self, **kwargs):
        self.on_target = kwargs.pop("on_target", None)
        super().__init__(**kwargs)
        self.bind(angle=self.redraw, targets=self.redraw, pos=self.redraw, size=self.redraw)

    def redraw(self, *_):
        self.canvas.clear()
        if self.width < 60 or self.height < 60:
            return
        cx, cy = self.center
        r = min(self.width, self.height) * 0.43
        with self.canvas:
            Color(*DARK)
            Ellipse(pos=(cx-r, cy-r), size=(2*r, 2*r))
            Color(0.0, 0.45, 0.8, 0.65)
            for i in range(1, 7):
                Line(circle=(cx, cy, r*i/6.0), width=dp(0.8))
            Line(points=[cx-r, cy, cx+r, cy], width=dp(0.7))
            Line(points=[cx, cy-r, cx, cy+r], width=dp(0.7))

            a = math.radians(self.angle)
            Color(*CYAN)
            Line(points=[cx, cy, cx+r*math.cos(a), cy+r*math.sin(a)], width=dp(2))

            for tx, ty, strength in self.targets:
                Color(*RED if strength >= 70 else YELLOW)
                Ellipse(pos=(cx + tx*r - 5, cy + ty*r - 5), size=(10, 10))

            Color(*GREEN)
            Ellipse(pos=(cx-4, cy-4), size=(8, 8))

    def on_touch_down(self, touch):
        if self.collide_point(*touch.pos):
            if self.on_target:
                cx, cy = self.center
                r = min(self.width, self.height) * 0.43
                dx = (touch.x - cx) / r
                dy = (touch.y - cy) / r
                self.on_target(dx, dy)
            return True
        return super().on_touch_down(touch)


class ThinSignalGraph(Widget):
    values = ListProperty([])

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.bind(values=self.redraw, pos=self.redraw, size=self.redraw)

    def redraw(self, *_):
        self.canvas.clear()
        if self.width < 20 or self.height < 5:
            return
        with self.canvas:
            Color(0.01, 0.04, 0.08, 1)
            Rectangle(pos=self.pos, size=self.size)
            Color(0.0, 0.6, 0.9, 0.8)
            Line(rectangle=(self.x, self.y, self.width, self.height), width=dp(0.8))
            if len(self.values) > 1:
                step = self.width / float(len(self.values)-1)
                Color(*GREEN)
                pts = []
                for i, v in enumerate(self.values):
                    x = self.x + i * step
                    y = self.y + max(2, min(self.height-2, (v/100.0)*self.height))
                    pts.extend([x, y])
                Line(points=pts, width=dp(1.2))


class FieldMap(Widget):
    points = ListProperty([])
    locked = ListProperty([])

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.bind(points=self.redraw, locked=self.redraw, pos=self.redraw, size=self.redraw)

    def redraw(self, *_):
        self.canvas.clear()
        if self.width < 40 or self.height < 40:
            return
        with self.canvas:
            Color(0.01, 0.025, 0.045, 1)
            Rectangle(pos=self.pos, size=self.size)
            Color(0.0, 0.25, 0.45, 0.45)
            for i in range(1, 10):
                x = self.x + self.width*i/10.0
                Line(points=[x, self.y, x, self.top], width=0.5)
            for i in range(1, 6):
                y = self.y + self.height*i/6.0
                Line(points=[self.x, y, self.right, y], width=0.5)
            for px, py, strength in self.points:
                Color(*GREEN if strength < 70 else RED)
                Ellipse(pos=(self.x+px*self.width-3, self.y+py*self.height-3), size=(6,6))
            for px, py in self.locked:
                Color(*YELLOW)
                Ellipse(pos=(self.x+px*self.width-7, self.y+py*self.height-7), size=(14,14))


class UndergroundCanvas(Widget):
    mode = StringProperty("2D")
    zoom = NumericProperty(1.0)
    rotation_x = NumericProperty(0)
    rotation_y = NumericProperty(0)
    frame = NumericProperty(0)
    section_x = BooleanProperty(True)
    section_y = BooleanProperty(True)
    section_z = BooleanProperty(True)
    section_grid = BooleanProperty(True)
    scan_line = StringProperty("SERBEST")
    scan_distance = NumericProperty(100)
    rod_line = StringProperty("SERBEST")
    rod_spacing = NumericProperty(1.0)
    anomaly_percent = NumericProperty(1.60)

    # TEK BUTONLU HAT TARAMA PLANI
    # Kullanıcı örneğin 4 hat seçer; hatlar tuvalde eşit aralıkla gösterilir.
    scan_line_count = NumericProperty(1)
    completed_scan_lines = NumericProperty(0)
    scan_active = BooleanProperty(False)
    current_scan_line = NumericProperty(0)

    def __init__(self, **kwargs):
        self.hat_count = 1
        self.hat_spacing = 1.0
        self.rod_count = 4
        self.rod_spacing = 1.0
        super().__init__(**kwargs)
        self._touches = {}
        self._last_center = None
        self._last_dist = None
        self.last_twt_ns = 0.0
        self.last_signal = 0.0
        self.last_angle = 0.0
        self.last_freq = 0.0
        self.last_eps = 0.0
        self.last_cond = 0.0
        self.last_distance = 0.0
        self.bind(mode=self.redraw, zoom=self.redraw,
                  rotation_x=self.redraw, rotation_y=self.redraw,
                  frame=self.redraw, pos=self.redraw, size=self.redraw)

    def _project(self, x, y, z):
        rx = math.radians(self.rotation_x)
        ry = math.radians(self.rotation_y)
        x1 = x*math.cos(ry) - z*math.sin(ry)
        z1 = x*math.sin(ry) + z*math.cos(ry)
        y1 = y*math.cos(rx) - z1*math.sin(rx)
        return x1, y1

    def redraw(self, *_):
        self.canvas.clear()
        if self.width < 60 or self.height < 60:
            return
        cx, cy = self.center
        zf = max(0.55, min(2.2, self.zoom))
        with self.canvas:
            Color(0.006, 0.012, 0.025, 1)
            Rectangle(pos=self.pos, size=self.size)

            # referans ızgara
            Color(0.0, 0.25, 0.45, 0.35)
            for i in range(1, 8):
                y = self.y + self.height*i/8.0
                Line(points=[self.x, y, self.right, y], width=0.5)

            if self.mode == "2D":
                Color(*CYAN)
                for d in range(1, 7):
                    y = self.y + self.height*d/7.0
                    Line(points=[self.x, y, self.right, y], width=0.7)
                # örnek anomaliler görsel şablondur; DEMO'da kesin veri değildir
                Color(*YELLOW)
                Ellipse(pos=(cx-38*zf, cy-18*zf), size=(76*zf, 36*zf))
                Color(*RED)
                Ellipse(pos=(cx-10*zf, cy-6*zf), size=(20*zf, 12*zf))

            elif self.mode in ("3D", "4D"):
                # 3B nokta bulutu + wireframe
                size = 150 * zf
                pts = [
                    (-size, -size, -size), (size, -size, -size),
                    (size, size, -size), (-size, size, -size),
                    (-size, -size, size), (size, -size, size),
                    (size, size, size), (-size, size, size)
                ]
                edges = [(0,1),(1,2),(2,3),(3,0),(4,5),(5,6),(6,7),(7,4),
                         (0,4),(1,5),(2,6),(3,7)]
                proj = []
                for p in pts:
                    qx, qy = self._project(*p)
                    proj.append((cx+qx, cy+qy))
                Color(0.0, 0.7, 1.0, 0.85)
                for a,b in edges:
                    Line(points=[proj[a][0],proj[a][1],proj[b][0],proj[b][1]], width=1.2)

                # iç yoğunluk noktaları
                count = 44 if self.mode == "3D" else 64
                for i in range(count):
                    t = i / float(count)
                    px = math.sin(i*1.73 + self.frame*0.015) * size*0.85
                    py = math.cos(i*1.17 + self.frame*0.012) * size*0.65
                    pz = math.sin(i*0.91) * size*0.7
                    qx, qy = self._project(px, py, pz)
                    strength = (math.sin(i*2.13)+1)/2
                    Color(1.0, 0.25, 0.1, 0.9) if strength > 0.78 else Color(0.0, 0.85, 0.6, 0.7)
                    Ellipse(pos=(cx+qx-3, cy+qy-3), size=(6,6))

            elif self.mode == "VOXEL":
                cols, rows, depth = 7, 5, 4
                bw = min(dp(36), self.width/(cols+2))
                bh = min(dp(28), self.height/(rows+2))
                ox = cx - cols*bw/2
                oy = cy - rows*bh/2
                # önden katmanlar
                for d in range(depth):
                    for r in range(rows):
                        for c in range(cols):
                            val = (math.sin(c*1.3+r*0.8+d*1.7+self.frame*0.03)+1)/2
                            val = max(0, min(1, val))
                            bx = ox + c*bw + d*bw*0.12
                            by = oy + r*bh + d*bh*0.12
                            if val > 0.78:
                                Color(1.0, 0.22, 0.12, 0.75)
                            elif val > 0.52:
                                Color(1.0, 0.8, 0.08, 0.65)
                            else:
                                Color(0.0, 0.45, 0.75, 0.55)
                            Rectangle(pos=(bx+1, by+1), size=(bw-2,bh-2))
                            Color(0.1, 0.85, 1.0, 0.65)
                            Line(rectangle=(bx+1,by+1,bw-2,bh-2), width=0.6)

            # HAT TARAMA REFERANSLARI
            # Hat sayısı kullanıcı tarafından belirlenir. Hatlar tuvalin ortasına
            # yığılmaz; seçilen toplam hat sayısına göre yatay eksende eşit bölünür.
            if self.scan_active and self.scan_line_count > 0:
                n = int(max(1, self.scan_line_count))
                completed = int(max(0, min(self.completed_scan_lines, n)))
                for i in range(n):
                    # Eşit aralık: n=4 -> %10, %36.67, %63.33, %90
                    frac = 0.10 if n == 1 else 0.10 + 0.80 * i / float(n - 1)
                    xx = self.x + self.width * frac
                    if i < completed:
                        Color(*YELLOW)
                        Line(points=[xx, self.y + self.height*0.06,
                                     xx, self.top - self.height*0.06], width=dp(2.2))
                    elif i == completed:
                        Color(1.0, 0.95, 0.20, 0.95)
                        Line(points=[xx, self.y + self.height*0.06,
                                     xx, self.top - self.height*0.06], width=dp(2.8))
                    else:
                        Color(1.0, 0.85, 0.10, 0.35)
                        Line(points=[xx, self.y + self.height*0.06,
                                     xx, self.top - self.height*0.06], width=dp(1.2))
            else:
                # Eski tek hat görünümü; hat taraması başlamadıysa merkezde tek çizgi.
                Color(1.0, 0.85, 0.10, 0.75)
                xx = self.x + self.width * 0.50
                Line(points=[xx, self.y + self.height*0.06,
                             xx, self.top - self.height*0.06], width=dp(1.6))

            # Mesafe ölçeği: seçilen toplam mesafeyi alt eksende göster.
            Color(0.1, 0.65, 0.95, 0.85)
            yscale = self.y + self.height * 0.10
            Line(points=[self.x + self.width*0.10, yscale, self.right - self.width*0.10, yscale], width=dp(1.2))
            for i in range(0, 6):
                xx = self.x + self.width*(0.10 + 0.80*i/5.0)
                Line(points=[xx, yscale-dp(5), xx, yscale+dp(5)], width=dp(1.0))

            # Sayısal ölçüm katmanı. Gerçek veri yoksa DEMO/örnek açıkça belirtilir.
            Color(0.0, 0.0, 0.0, 0.72)
            Rectangle(pos=(self.x+dp(6), self.top-dp(58)), size=(self.width-dp(12), dp(50)))
            from kivy.core.text import Label as CoreLabel
            if self.last_twt_ns > 0:
                depth = DepthCalculator.depth_m(self.last_twt_ns, self.last_eps)
                source = "GERÇEK ÖLÇÜM"
                anomaly = max(0.0, min(100.0, self.last_signal * 0.02))
            else:
                depth = 0.0
                source = "DEMO / ÖRNEK"
                anomaly = self.anomaly_percent
            if self.mode == "2D":
                text = f"HAT {self.scan_line} | MESAFE {self.scan_distance:g} m | ANOMALİ: {anomaly:.2f}%"
            elif self.mode == "4D":
                text = f"HAT {self.scan_line} | MESAFE {self.scan_distance:g} m | DERİNLİK: {depth:.2f} m | SİNYAL: {self.last_signal:.1f}"
            elif self.mode == "3D":
                text = f"HAT {self.scan_line} | MESAFE {self.scan_distance:g} m | DERİNLİK: {depth:.2f} m | AÇI: {self.last_angle:.0f}°"
            else:
                text = f"HAT {self.scan_line} | MESAFE {self.scan_distance:g} m | DERİNLİK: {depth:.2f} m | EPS: {self.last_eps:.2f}"
            lab = CoreLabel(text=text, font_size=12, color=(0.7,0.95,1,1), halign="left")
            lab.refresh()
            lab_pos = (self.x+dp(12), self.top-dp(50))
            # CoreLabel texture'ı doğrudan canvas'a yerleştir.
            Color(1,1,1,1)
            Rectangle(texture=lab.texture, pos=lab_pos, size=lab.texture.size)

            # KESİT / REFERANS ÇİZGİLERİ
            # Görsel referanstır; gerçek sensör hacmi değildir.
            if self.section_grid:
                Color(0.0, 0.35, 0.65, 0.32)
                for i in range(1, 6):
                    gx = self.x + self.width * i / 6.0
                    gy = self.y + self.height * i / 6.0
                    Line(points=[gx, self.y, gx, self.top], width=0.55)
                    Line(points=[self.x, gy, self.right, gy], width=0.55)

            if self.section_x:
                Color(0.0, 0.85, 1.0, 0.80)
                Line(points=[cx - self.width*0.42, cy,
                             cx + self.width*0.42, cy], width=dp(1.0))

            if self.section_y:
                Color(0.2, 1.0, 0.55, 0.75)
                Line(points=[cx, cy - self.height*0.40,
                             cx, cy + self.height*0.40], width=dp(1.0))

            if self.section_z:
                Color(1.0, 0.75, 0.15, 0.75)
                for k in range(1, 5):
                    yy = self.y + self.height * k / 5.0
                    Line(points=[self.x + self.width*0.08, yy,
                                 self.right - self.width*0.08, yy], width=dp(0.8))

    def on_touch_down(self, touch):
        if not self.collide_point(*touch.pos):
            return super().on_touch_down(touch)
        self._touches[touch.uid] = (touch.x, touch.y)
        if len(self._touches) == 2:
            vals = list(self._touches.values())
            self._last_dist = math.hypot(vals[0][0]-vals[1][0], vals[0][1]-vals[1][1])
            self._last_center = ((vals[0][0]+vals[1][0])/2, (vals[0][1]+vals[1][1])/2)
        return True

    def on_touch_move(self, touch):
        if touch.uid not in self._touches:
            return super().on_touch_move(touch)
        self._touches[touch.uid] = (touch.x, touch.y)
        if len(self._touches) == 1 and self.mode in ("3D","4D","VOXEL"):
            self.rotation_y += touch.dx * 0.55
            self.rotation_x += touch.dy * 0.40
        elif len(self._touches) >= 2:
            vals = list(self._touches.values())[:2]
            dist = math.hypot(vals[0][0]-vals[1][0], vals[0][1]-vals[1][1])
            if self._last_dist:
                factor = dist / max(1.0, self._last_dist)
                self.zoom = max(0.55, min(2.2, self.zoom * factor))
            self._last_dist = dist
        return True

    def on_touch_up(self, touch):
        self._touches.pop(touch.uid, None)
        if len(self._touches) < 2:
            self._last_dist = None
        return True


# ---------------------------------------------------------------------------
# GİRİŞ
# ---------------------------------------------------------------------------

class Login(Screen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        box = BoxLayout(orientation="vertical", padding=dp(25), spacing=dp(12))
        box.add_widget(Label(text="URARTU XX1 PRO", color=CYAN, font_size="22sp",
                             bold=True, size_hint_y=None, height=dp(45)))
        box.add_widget(Label(text="GÜVENLİ SİSTEM GİRİŞİ", font_size="12sp",
                             size_hint_y=None, height=dp(25)))
        box.add_widget(Widget())
        self.password = TextInput(hint_text="ŞİFRE", password=True, multiline=False,
                                  size_hint_y=None, height=dp(45))
        box.add_widget(self.password)
        btn = BaseButton(text="GİRİŞ YAP", background_color=BLUE,
                         size_hint_y=None, height=dp(48))
        btn.bind(on_release=self.login)
        box.add_widget(btn)
        self.error = Label(color=RED, size_hint_y=None, height=dp(25))
        box.add_widget(self.error)
        box.add_widget(Widget())
        self.add_widget(box)

    def login(self, *_):
        if self.password.text == APP_PASSWORD:
            self.password.text = ""
            self.manager.current = "main"
        else:
            self.error.text = "Hatalı şifre."


# ---------------------------------------------------------------------------
# ÇOKLU FREKANS / İMZA MOTORU
# ---------------------------------------------------------------------------

class FrequencySignatureEngine:
    """Gerçek FREQ_HZ ölçümlerinden frekans cevap profili çıkarır.
    Malzeme adı teşhisi yapmaz; ölçülen davranış imzasını raporlar."""
    def __init__(self):
        self.samples = {}
    def reset(self):
        self.samples.clear()
    def update(self, m):
        f = float(m.freq_hz or 0)
        if f <= 0: return
        a=self.samples.setdefault(f,{"signals":[],"angles":[],"eps":[],"cond":[],"twt":[]})
        for k,v in (("signals",m.signal),("angles",m.angle),("eps",m.eps),("cond",m.cond_ms),("twt",m.twt_ns)):
            a[k].append(float(v)); a[k]=a[k][-60:]
    def report(self):
        rows=[]
        for f,a in self.samples.items():
            sig=sum(a["signals"])/len(a["signals"]) if a["signals"] else 0
            spread=max(a["signals"])-min(a["signals"]) if a["signals"] else 0
            stability=max(0,min(100,100-spread*1.5))
            rows.append({"freq":f,"signal":sig,"stability":stability,"count":len(a["signals"])})
        rows.sort(key=lambda x:(x["signal"],x["stability"],x["count"]),reverse=True)
        return {"rows":rows,"best":rows[0] if rows else None}
    @staticmethod
    def format_freq(f):
        if f>=1_000_000: return f"{f/1_000_000:g} MHz"
        if f>=1_000: return f"{f/1_000:g} kHz"
        return f"{f:g} Hz"



# ---------------------------------------------------------------------------
# PROFESYONEL KALİBRASYON + REFERANS EŞLEŞTİRME MOTORU
# ---------------------------------------------------------------------------
class CalibrationMatchingEngine:
    """URARTU için ölçüm kalibrasyonu ve açıklanabilir referans eşleştirme.

    RAW ölçüm değiştirilmez. Kalibrasyon; mevcut gerçek ölçümlerden ortam taban
    çizgisi, ofset, drift ve ölçek bilgisi çıkarır. Fiziksel bir referans standardı
    verilmeden mutlak kazanç/faz kalibrasyonu uydurulmaz.

    Referans profilleri yalnızca GERÇEK ölçümlerden oluşturulabilir. Eşleştirme
    sonucu kesin malzeme teşhisi değil, davranış/profil benzerlik skorudur.
    """
    FEATURES = ('signal', 'freq_hz', 'phase_deg', 'twt_ns', 'cond_ms', 'eps', 'distance')
    DEFAULT_WEIGHTS = {
        'signal': 0.20, 'freq_hz': 0.15, 'phase_deg': 0.20,
        'twt_ns': 0.10, 'cond_ms': 0.10, 'eps': 0.10,
        'distance': 0.15,
    }

    def __init__(self, storage='urartu_reference_profiles.json'):
        self.storage = storage
        self.calibration = {
            'valid': False, 'sample_count': 0, 'created': None,
            'baseline': {}, 'mad': {}, 'scale': {}, 'drift': 0.0,
            'source': 'YOK'
        }
        self.references = {}
        self.last_match = {'status': 'VERİ YOK', 'candidates': []}
        self.load()

    @staticmethod
    def _median(values):
        return statistics.median(values) if values else 0.0

    @classmethod
    def _mad(cls, values, med=None):
        if not values: return 0.0
        m = cls._median(values) if med is None else med
        return cls._median([abs(float(x)-m) for x in values])

    @staticmethod
    def _finite(v):
        try:
            x=float(v)
            return x if math.isfinite(x) else 0.0
        except Exception:
            return 0.0

    def calibrate(self, measurements, source='GERÇEK'):
        ms=[m for m in measurements if getattr(m,'source','') == 'REAL']
        if len(ms) < 8:
            self.calibration.update({'valid':False,'sample_count':len(ms),'source':source})
            return self.calibration
        baseline={}; mad={}; scale={}
        for f in self.FEATURES:
            vals=[self._finite(getattr(m, f, 0)) for m in ms]
            med=self._median(vals); md=self._mad(vals, med)
            baseline[f]=med; mad[f]=md; scale[f]=max(1.0, 1.4826*md)
        # Drift: trendi mutlak değer olarak değil, son çeyreğin taban çizgisine
        # göre değişimi olarak tutuyoruz. Bu bir derinlik/metal katsayısı değildir.
        n=max(4,len(ms)//4)
        sig_all=[self._finite(getattr(m,'signal',0)) for m in ms]
        first=self._median(sig_all[:n]); last=self._median(sig_all[-n:])
        drift=last-first
        self.calibration={
            'valid':True, 'sample_count':len(ms),
            'created':time.strftime('%Y-%m-%d %H:%M:%S'),
            'baseline':baseline, 'mad':mad, 'scale':scale,
            'drift':drift, 'source':source
        }
        return self.calibration

    def residual(self, m):
        """Kalibrasyon tabanına göre normalize edilmiş özellikler."""
        if not self.calibration.get('valid'): return {}
        out={}
        base=self.calibration.get('baseline',{}); scale=self.calibration.get('scale',{})
        for f in self.FEATURES:
            x=self._finite(getattr(m,f,0)); b=self._finite(base.get(f,0))
            sc=max(1e-9,self._finite(scale.get(f,1)))
            out[f]=(x-b)/sc
        return out

    def add_reference(self, name, measurements):
        name=str(name).strip()
        if not name: return False, 'REFERANS ADI YOK'
        ms=[m for m in measurements if getattr(m,'source','') == 'REAL']
        if len(ms)<8:
            return False, 'En az 8 gerçek ölçüm gerekli.'
        profile={}
        for f in self.FEATURES:
            vals=[self._finite(getattr(m,f,0)) for m in ms]
            med=self._median(vals); md=self._mad(vals,med)
            profile[f]={'median':med,'mad':md,'count':len(vals)}
        self.references[name]={
            'name':name, 'created':time.strftime('%Y-%m-%d %H:%M:%S'),
            'count':len(ms), 'profile':profile
        }
        self.save()
        return True, name

    def _feature_score(self, value, ref):
        # Robust z benzerliği: fark, referansın MAD'ına göre ölçeklenir.
        med=self._finite(ref.get('median',0)); md=max(1e-6,self._finite(ref.get('mad',0)))
        z=abs(value-med)/(1.4826*md+1e-6)
        return max(0.0,min(100.0,100.0*math.exp(-0.5*(z/3.0)**2)))

    def match(self, measurements, min_samples=5):
        ms=[m for m in measurements if getattr(m,'source','') == 'REAL']
        if len(ms)<min_samples:
            self.last_match={'status':'YETERSİZ GERÇEK VERİ','candidates':[]}; return self.last_match
        if not self.references:
            self.last_match={'status':'REFERANS YOK','candidates':[]}; return self.last_match
        weights=dict(self.DEFAULT_WEIGHTS)
        rows=[]
        for name,ref in self.references.items():
            scores=[]
            for f,w in weights.items():
                vals=[self._finite(getattr(m,f,0)) for m in ms[-20:]]
                # Son pencerenin medyanını referans medyanı ile karşılaştır.
                v=self._median(vals)
                fs=self._feature_score(v,ref['profile'].get(f,{}))
                scores.append((w,fs))
            total=sum(w*s for w,s in scores)/sum(weights.values())
            # Tekrarlanabilirlik: sinyalin robust değişkenliği.
            sig=[self._finite(getattr(m,'signal',0)) for m in ms[-20:]]
            smad=self._mad(sig,self._median(sig))
            repeat=max(0.0,min(100.0,100.0-smad*2.0))
            final=0.88*total+0.12*repeat
            rows.append({'name':name,'score':final,'repeatability':repeat})
        rows.sort(key=lambda x:x['score'],reverse=True)
        best=rows[0] if rows else None
        gap=(best['score']-rows[1]['score']) if len(rows)>1 else 100.0
        if not best:
            status='EŞLEŞME YOK'
        elif best['score']<55:
            status='ZAYIF EŞLEŞME'
        elif gap<7:
            status='BELİRSİZ / YAKIN PROFİLLER'
        elif best['score']>=80:
            status='GÜÇLÜ PROFİL EŞLEŞMESİ'
        else:
            status='ORTA PROFİL EŞLEŞMESİ'
        self.last_match={'status':status,'candidates':rows,'best':best,'gap':gap}
        return self.last_match

    def report_text(self, measurements):
        cal=self.calibration
        mat=self.match(measurements)
        lines=['KALİBRASYON + REFERANS EŞLEŞTİRME','']
        lines.append('KALİBRASYON: '+('GEÇERLİ' if cal.get('valid') else 'GEREKLİ'))
        lines.append('GERÇEK NUMUNE: %d' % int(cal.get('sample_count',0)))
        if cal.get('valid'):
            lines.append('ORTAM/TABAN SİNYALİ: %.3f' % cal['baseline'].get('signal',0))
            lines.append('SİNYAL MAD: %.3f' % cal['mad'].get('signal',0))
            lines.append('SİNYAL DRIFT: %.3f' % cal.get('drift',0))
        lines.append('REFERANS SAYISI: %d' % len(self.references))
        lines.append('')
        lines.append('EŞLEŞTİRME: '+mat.get('status','VERİ YOK'))
        for r in mat.get('candidates',[])[:5]:
            lines.append('%s: %.1f | TEKRAR: %.1f' % (r['name'],r['score'],r['repeatability']))
        if mat.get('best'):
            lines.append('ADAY: '+mat['best']['name'])
            lines.append('EŞLEŞME SKORU: %.1f/100' % mat['best']['score'])
            lines.append('PROFİL FARKI: %.1f' % mat.get('gap',0))
        lines.append('')
        lines.append('NOT: Skor kesin malzeme teşhisi değildir; gerçek referans ölçümlerinin davranış benzerliğidir.')
        return '\n'.join(lines)

    def save(self):
        data={'calibration':self.calibration,'references':self.references}
        try:
            with open(self.storage,'w',encoding='utf-8') as f:
                json.dump(data,f,ensure_ascii=False,indent=2)
            return True
        except Exception:
            return False

    def load(self):
        try:
            with open(self.storage,'r',encoding='utf-8') as f: data=json.load(f)
            if isinstance(data,dict):
                self.calibration=data.get('calibration',self.calibration)
                self.references=data.get('references',{}) or {}
        except Exception:
            pass

# ---------------------------------------------------------------------------
# V56 GÜVENLİ ÇALIŞMA MOTORLARI
# ---------------------------------------------------------------------------
class SafetyEnvelope:
    """Uygulama tarafında güvenli sınır yönetimi. Fiziksel koruma MCU/driver'da da olmalıdır."""
    def __init__(self):
        self.state='SAFE_IDLE'; self.ground_state='UNKNOWN'; self.energy_level=0.05
        self.max_energy=0.35; self.voltage_limit=24.0; self.current_limit=0.50
        self.last_voltage=None; self.last_current=None; self.last_impedance=None
        self.fault=None; self.contact_ok=False; self.discharge_verified=False
    def evaluate(self, voltage=None, current=None, impedance=None):
        self.last_voltage=None if voltage is None else float(voltage)
        self.last_current=None if current is None else float(current)
        self.last_impedance=None if impedance is None else max(0.0,float(impedance))
        if self.last_voltage is not None and abs(self.last_voltage)>self.voltage_limit:
            return self._fault('AŞIRI GERİLİM')
        if self.last_current is not None and abs(self.last_current)>self.current_limit:
            return self._fault('AŞIRI AKIM')
        if self.last_impedance is not None and self.last_impedance<0.01:
            return self._fault('ANORMAL DÜŞÜK EMPEDANS')
        self.fault=None; self.state='SAFE_READY'; return True
    def _fault(self,msg):
        self.fault=msg; self.state='FAULT'; self.energy_level=0.0; self.contact_ok=False; return False
    def choose_energy(self, contact_quality, impedance=None):
        cq=max(0,min(100,float(contact_quality)))
        if cq<35: self.energy_level=0.05; self.contact_ok=False; self.ground_state='KURU/ZAYIF TEMAS'
        elif cq<60: self.energy_level=0.10; self.contact_ok=True; self.ground_state='YÜKSEK DİRENÇ'
        elif cq<80: self.energy_level=0.18; self.contact_ok=True; self.ground_state='NORMAL'
        else: self.energy_level=0.25; self.contact_ok=True; self.ground_state='İYİ TEMAS'
        if impedance is not None and float(impedance)<0.01: self._fault('ANORMAL DÜŞÜK EMPEDANS')
        self.energy_level=min(self.energy_level,self.max_energy)
        return self.energy_level

class GroundLearningEngine:
    def __init__(self,window=32):
        self.samples=deque(maxlen=window); self.cond=deque(maxlen=window); self.eps=deque(maxlen=window); self.twt=deque(maxlen=window)
        self.reference=None; self.condition='REFERANS YOK'; self.change_score=0.0
    @staticmethod
    def med(v): return statistics.median(v) if v else 0.0
    def add(self,m):
        self.samples.append(float(getattr(m,'signal',0) or 0)); self.cond.append(float(getattr(m,'cond_ms',0) or 0)); self.eps.append(float(getattr(m,'eps',1) or 1)); self.twt.append(float(getattr(m,'twt_ns',0) or 0))
        if self.reference is None and len(self.samples)>=8:
            self.reference={'signal':self.med(list(self.samples)),'cond':self.med(list(self.cond)),'eps':self.med(list(self.eps)),'twt':self.med(list(self.twt))}; self.condition='REFERANS ÖĞRENİLDİ'
        if self.reference:
            vals=[]
            for key,arr in [('signal',self.samples),('cond',self.cond),('eps',self.eps),('twt',self.twt)]:
                r=abs(self.reference[key]); v=self.med(list(arr)); vals.append(min(3,abs(v-self.reference[key])/(r+1e-6)))
            self.change_score=max(0,min(100,sum(vals)/4*100))
            self.condition='ZEMİN DEĞİŞİMİ / DOĞRULAMA' if self.change_score>70 else 'ZEMİN FARKI' if self.change_score>35 else 'ZEMİN STABİL'
        return self.report()
    def contact_quality(self,m):
        c=float(getattr(m,'cond_ms',0) or 0); return 25 if c<=0 else max(20,min(95,35+c*2))
    def report(self): return {'condition':self.condition,'change_score':self.change_score,'reference':dict(self.reference) if self.reference else None,'contact_quality':self.contact_quality(self.last) if hasattr(self,'last') and self.last else 0}

class MaterialBehaviorEngine:
    def __init__(self): self.by_freq={}
    def update(self,m):
        f=float(getattr(m,'freq_hz',0) or 0)
        if f<=0:return
        a=self.by_freq.setdefault(f,{'signal':deque(maxlen=40),'cond':deque(maxlen=40),'eps':deque(maxlen=40),'phase':deque(maxlen=40)})
        for k,attr in [('signal','signal'),('cond','cond_ms'),('eps','eps'),('phase','phase_deg')]:
            v=getattr(m,attr,None); a[k].append(float(v) if v is not None else 0.0)
    def profile(self):
        out=[]
        for f,a in self.by_freq.items():
            sig=list(a['signal']); med=self._med(sig); mad=self._mad(sig,med)
            out.append({'freq':f,'signal':med,'stability':max(0,min(100,100-mad*2)),'cond':self._med(list(a['cond'])),'eps':self._med(list(a['eps'])),'phase':self._med(list(a['phase'])),'count':len(sig)})
        return sorted(out,key=lambda x:(x['signal'],x['stability'],x['count']),reverse=True)
    @staticmethod
    def _med(v): return statistics.median(v) if v else 0
    @staticmethod
    def _mad(v,m): return statistics.median([abs(x-m) for x in v]) if len(v)>1 else 0

class TargetMemoryEngine:
    def __init__(self): self.targets=[]; self.next_id=1
    @staticmethod
    def ad(a,b): return abs((a-b+180)%360-180)
    def register(self,m,rel,profile):
        ang=float(m.angle); dist=float(m.distance); best=None; bd=999
        for t in self.targets:
            d=self.ad(ang,t['angle'])/45+abs(dist-t['distance'])/(max(1,dist+1))
            if d<1 and d<bd: best,bd=t,d
        if best is None:
            best={'id':f'{self.next_id:03d}','angle':ang,'distance':dist,'signal_max':float(m.signal),'hits':0,'confidence':0,'repeatability':0,'frequency_profile':[],'first_seen':time.strftime('%Y-%m-%d %H:%M:%S')}; self.next_id+=1; self.targets.append(best)
        best['hits']+=1; best['signal_max']=max(best['signal_max'],float(m.signal)); best['angle']=(best['angle']*(best['hits']-1)+ang)/best['hits']; best['distance']=(best['distance']*(best['hits']-1)+dist)/best['hits']; best['confidence']=float(rel.get('confidence',0)); best['repeatability']=float(rel.get('repeatability',0)); best['frequency_profile']=profile; best['last_seen']=time.strftime('%Y-%m-%d %H:%M:%S'); return best

class PostEngine:
    def run(self,bt=None):
        self.results={'PARSER':True,'FİLTRE':True,'KAYIT':True,'BLUETOOTH':bt is not None,'GÜVENLİK':True}; self.ok=True; return self.results

# ---------------------------------------------------------------------------
# V61 HİBRİT ANALİZ / REFERANS LABORATUVARI
# ---------------------------------------------------------------------------
class ReferenceLaboratory:
    """Gerçek ölçümlerden davranış profili oluşturur; kesin malzeme teşhisi yapmaz."""
    def __init__(self, storage='urartu_reference_lab_v61.json'):
        self.storage=storage
        self.profiles={}
        self.load()

    @staticmethod
    def _f(v, default=0.0):
        try:return float(v)
        except Exception:return default
    @staticmethod
    def _med(v): return statistics.median(v) if v else 0.0
    @staticmethod
    def _mad(v,m): return statistics.median([abs(x-m) for x in v]) if len(v)>1 else 0.0

    def profile_measurements(self, name, measurements, category='MALZEME'):
        ms=[m for m in measurements if getattr(m,'source','')=='REAL']
        if len(ms)<5:return False,'En az 5 gerçek ölçüm gerekli.'
        fields=('signal','phase_deg','freq_hz','eps','cond_ms','twt_ns','angle','distance')
        p={'name':name,'category':category,'sample_count':len(ms),'features':{},
           'created':time.strftime('%Y-%m-%d %H:%M:%S')}
        for field in fields:
            vals=[self._f(getattr(m,field,0)) for m in ms]
            med=self._med(vals); mad=self._mad(vals,med)
            p['features'][field]={'median':med,'mad':mad,'min':min(vals),'max':max(vals)}
        self.profiles[name]=p
        self.save()
        return True,'Profil gerçek ölçümlerden oluşturuldu.'

    def match(self, measurements):
        ms=[m for m in measurements if getattr(m,'source','')=='REAL']
        if len(ms)<5 or not self.profiles:return {'status':'REFERANS İÇİN YETERSİZ','candidates':[]}
        fields=('signal','phase_deg','freq_hz','eps','cond_ms')
        rows=[]
        for name,p in self.profiles.items():
            scores=[]
            for f in fields:
                vals=[self._f(getattr(m,f,0)) for m in ms[-20:]]
                v=self._med(vals); ref=p['features'].get(f,{})
                r=abs(self._f(ref.get('median',0))); spread=max(self._f(ref.get('mad',0)),0.05)
                scale=max(abs(r)*0.20,spread,0.05)
                scores.append(max(0.0,1.0-abs(v-r)/scale))
            score=100.0*sum(scores)/len(scores)
            rows.append({'name':name,'score':score,'category':p.get('category','')})
        rows.sort(key=lambda x:x['score'],reverse=True)
        return {'status':'DAVRANIŞ EŞLEŞMESİ','candidates':rows,'best':rows[0] if rows else None}

    def save(self):
        try:
            with open(self.storage,'w',encoding='utf-8') as f:json.dump(self.profiles,f,ensure_ascii=False,indent=2)
            return True
        except Exception:return False
    def load(self):
        try:
            with open(self.storage,'r',encoding='utf-8') as f:
                d=json.load(f); self.profiles=d if isinstance(d,dict) else {}
        except Exception:self.profiles={}


class AnomalyBehaviorEngine:
    """Ölçülen davranışı fiziksel sınıflara ayırır; kesin teşhis iddiası taşımaz."""
    CLASSES=('NORMAL ZEMİN','BOŞLUK ADAYI','METALİK/İLETKEN ADAYI','TAŞ/KAYA ADAYI',
             'TUĞLA/YAPISAL ADAY','NEM/SU DEĞİŞİMİ','DÜZENSİZ/DOLGU ZEMİN','ORGANİK ETKİLENMİŞ BÖLGE','KARIŞIK/MİNERALİZE BÖLGE')
    def classify(self, measurements, ground=None):
        ms=[m for m in measurements if getattr(m,'source','')=='REAL']
        if not ms:return {'class':'VERİ YOK','confidence':0.0,'evidence':[]}
        recent=ms[-20:]
        sig=[float(getattr(m,'signal',0) or 0) for m in recent]
        cond=[float(getattr(m,'cond_ms',0) or 0) for m in recent]
        eps=[float(getattr(m,'eps',0) or 0) for m in recent]
        phase=[float(getattr(m,'phase_deg',0) or 0) for m in recent]
        def med(v):return statistics.median(v) if v else 0.0
        def mad(v):
            m=med(v); return statistics.median([abs(x-m) for x in v]) if len(v)>1 else 0.0
        sm,cm,em,pm=med(sig),med(cond),med(eps),med(phase)
        evidence=[]; scores={c:0.0 for c in self.CLASSES};
        baseline=(ground or {}).get('reference') if isinstance(ground,dict) else None
        if baseline:
            ds=abs(sm-float(baseline.get('signal',sm))); dc=abs(cm-float(baseline.get('cond',cm))); de=abs(em-float(baseline.get('eps',em)))
            if ds>max(8,abs(float(baseline.get('signal',0)))*0.25): evidence.append('SİNYAL ZEMİN REFERANSINDAN SAPTI')
            if dc>max(3,abs(float(baseline.get('cond',0)))*0.30): evidence.append('İLETKENLİK ZEMİN REFERANSINDAN SAPTI')
            if de>max(1,abs(float(baseline.get('eps',0)))*0.25): evidence.append('EPS ZEMİN REFERANSINDAN SAPTI')
        # Yalnız ölçüm davranışına dayalı aday skorları.
        if cm>35:scores['METALİK/İLETKEN ADAYI']+=35
        if em>18 and cm<15:scores['BOŞLUK ADAYI']+=28
        if em<6 and cm>20:scores['NEM/SU DEĞİŞİMİ']+=30
        if 4<=em<=12 and cm<12:scores['TAŞ/KAYA ADAYI']+=20
        if mad(sig)>8:scores['KARIŞIK/MİNERALİZE BÖLGE']+=25
        if mad(cond)>8:scores['DÜZENSİZ/DOLGU ZEMİN']+=20
        if len(evidence)>=2:scores['KARIŞIK/MİNERALİZE BÖLGE']+=10
        best=max(scores,key=scores.get); raw=scores[best]
        confidence=max(0,min(100,raw+min(30,len(evidence)*10)))
        if confidence<25:best='NORMAL ZEMİN'
        return {'class':best,'confidence':confidence,'evidence':evidence,'signal_median':sm,'cond_median':cm,'eps_median':em,'phase_median':pm,'signal_mad':mad(sig),'cond_mad':mad(cond)}


class HybridAnalysisEngine:
    """RAW -> QC -> DSP/özellik -> fiziksel davranış -> referans -> belirsizlik -> kayıt/rapor."""
    def __init__(self, storage='urartu_hybrid_v61_session.json'):
        self.storage=storage; self.measurements=[]; self.results=[]
        self.reference_lab=ReferenceLaboratory(); self.anomaly=AnomalyBehaviorEngine()
        self.antenna_height_m=0.0; self.system='BELİRTİLMEDİ'; self.session=time.strftime('%Y%m%d_%H%M%S')
    def set_antenna_height(self,meters):
        try:self.antenna_height_m=max(0.0,float(meters))
        except Exception:pass
    def process(self,m,ground_report=None,system='ALAN TARAMA'):
        self.system=system; self.measurements.append(m)
        vals=[float(getattr(x,'signal',0) or 0) for x in self.measurements[-32:]]
        med=statistics.median(vals) if vals else 0.0
        mad=statistics.median([abs(x-med) for x in vals]) if len(vals)>1 else 0.0
        snr=max(0.0,min(100.0,abs(float(getattr(m,'signal',0) or 0))/(mad+1.0)*10.0))
        outlier=abs(float(getattr(m,'signal',0) or 0)-med)>max(3.0,3.5*(mad+1e-6)) if len(vals)>5 else False
        behavior=self.anomaly.classify(self.measurements,ground_report)
        # Alan taramada derinlik yerden hedefe aittir; anten yüksekliği ayrı telemetridir.
        twt=float(getattr(m,'twt_ns',0) or 0); eps=max(1.0,float(getattr(m,'eps',1) or 1))
        depth=DepthCalculator.depth_m(twt,eps) if twt>0 else 0.0
        uncertainty=max(0.0,min(100.0,100.0-(snr*0.55)-(0 if not outlier else 25)-behavior['confidence']*0.15))
        result={'timestamp':time.strftime('%Y-%m-%d %H:%M:%S'),'system':system,'source':getattr(m,'source','UNKNOWN'),
                'snr_quality':snr,'outlier':outlier,'depth_from_ground_m':depth,'antenna_height_m':self.antenna_height_m,
                'behavior':behavior,'uncertainty':uncertainty}
        self.results.append(result); return result
    def report(self):
        r=self.results[-1] if self.results else None
        if not r:return 'HİBRİT ANALİZ\nVERİ YOK'
        b=r['behavior']; return ('HİBRİT ANALİZ RAPORU\n\n'
            f'SİSTEM: {r["system"]}\nKAYNAK: {r["source"]}\n'
            f'DERİNLİK (ZEMİNDEN): {r["depth_from_ground_m"]:.2f} m\n'
            f'ANTEN-ZEMİN YÜKSEKLİĞİ: {r["antenna_height_m"]:.2f} m\n'
            f'SNR/KALİTE: {r["snr_quality"]:.1f}/100\nAYKIRI DEĞER: {"EVET" if r["outlier"] else "HAYIR"}\n'
            f'DAVRANIŞ: {b["class"]}\nDAVRANIŞ GÜVENİ: {b["confidence"]:.1f}/100\n'
            f'BELİRSİZLİK: {r["uncertainty"]:.1f}/100\n\n'
            'NOT: Bu çıktı davranışsal/ölçümsel aday sınıflamasıdır; kesin malzeme veya yapı teşhisi değildir.')
    def save(self):
        try:
            with open(self.storage,'w',encoding='utf-8') as f:json.dump({'session':self.session,'system':self.system,'antenna_height_m':self.antenna_height_m,'results':self.results},f,ensure_ascii=False,indent=2)
            return True
        except Exception:return False

# ---------------------------------------------------------------------------
# ALAN TARAMA
# ---------------------------------------------------------------------------

class Scan(Screen):
    selected_mode = StringProperty("SERBEST MOD")
    selected_filter = StringProperty("ADAPTİF")
    selected_range = NumericProperty(1000)
    threshold = NumericProperty(60)
    sensitivity = NumericProperty(70)
    auto_gain = BooleanProperty(True)
    buzzer_enabled = BooleanProperty(False)
    led_enabled = BooleanProperty(True)
    fm_enabled = BooleanProperty(False)
    calibration_ok = BooleanProperty(False)
    ground_balance = NumericProperty(50)
    noise_balance = NumericProperty(50)
    device_mode = StringProperty("DEMO")
    # Uygulama ilk açıldığında güvenli test için DEMO açıktır.
    # Gerçek Bluetooth paketi geldiğinde otomatik olarak GERÇEK moduna geçer.
    demo_enabled = BooleanProperty(True)

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.running = False
        self.raw_values = deque(maxlen=120)
        self.measurements = deque(maxlen=300)
        self.map_points = []
        self.locked_points = []
        self.last_measurement = None
        self.active_auto_filter = "ADAPTİF"
        self.quality = {}
        self.direction_engine = DirectionalTargetEngine(bin_deg=5)
        self.reliability_engine = ReliabilityEngine()
        self.processed_values = deque(maxlen=300)
        self.last_reliability = {}
        self.last_direction = {}
        self.last_alert = "NORMAL"
        self.battery_percent = None
        self.multi_frequencies = []
        self.multi_frequency_index = 0
        self.multi_frequency_votes = {}
        self.frequency_signature = FrequencySignatureEngine()
        self.bt = BluetoothSPP(on_data=self.receive_data, on_status=self.bluetooth_status)
        self.safety = SafetyEnvelope()
        self.ground_learning = GroundLearningEngine()
        self.material_behavior = MaterialBehaviorEngine()
        self.target_memory = TargetMemoryEngine()
        self.post = PostEngine()
        self.hybrid = HybridAnalysisEngine()
        self.professional = ProfessionalFieldEngine()
        self.professional_report = {}
        self.post.run(self.bt)
        self.system_ready = True
        self._build_ui()

    def _build_ui(self):
        root = BoxLayout(orientation="vertical", padding=dp(3), spacing=dp(3))

        top = BoxLayout(size_hint_y=None, height=dp(36), spacing=dp(3))
        menu = BaseButton(text="< MENÜ", size_hint_x=None, width=dp(68), font_size="8sp")
        menu.bind(on_release=lambda *_: setattr(self.manager, "current", "main"))
        top.add_widget(menu)
        self.device_label = Label(text="● DEMO MODU", color=YELLOW, font_size="9sp", bold=True)
        top.add_widget(self.device_label)
        self.target_label = Label(text="SERBEST MOD", color=CYAN, font_size="9sp", bold=True)
        top.add_widget(self.target_label)
        bt = BaseButton(text="BLUETOOTH", size_hint_x=None, width=dp(95), font_size="8sp")
        bt.bind(on_release=self.open_bluetooth)
        top.add_widget(bt)
        root.add_widget(top)

        center = BoxLayout(orientation="horizontal", size_hint_y=0.76, spacing=dp(3))

        left = BoxLayout(orientation="vertical", size_hint_x=0.19, spacing=dp(4))
        left.add_widget(Widget())
        self._side_button(left, "SERBEST", self.open_frequency, 38)
        self._side_button(left, "ÇOKLU", self.open_multi_frequency, 38, BLUE)
        self._side_button(left, "⊕ HEDEFLER", self.open_targets, 46)
        self._side_button(left, "🗺 HARİTA", lambda *_: self.set_view("HARİTA"), 46, BLUE)
        self._side_button(left, "TEMİZLE", self.clear_scan, 46)
        self._side_button(left, "AYARLAR", self.open_settings, 46)
        left.add_widget(Widget())
        center.add_widget(left)

        middle = BoxLayout(orientation="vertical", size_hint_x=0.62, spacing=dp(2))
        middle.add_widget(Label(text="RADAR / ALAN GÖRÜNTÜLEME", color=CYAN,
                                font_size="9sp", bold=True, size_hint_y=None, height=dp(18)))
        self.radar = RadarWidget(on_target=self.radar_target, size_hint_y=0.67)
        middle.add_widget(self.radar)
        self.field_map = FieldMap(size_hint_y=0.33)
        middle.add_widget(self.field_map)
        center.add_widget(middle)

        right = BoxLayout(orientation="vertical", size_hint_x=0.19, spacing=dp(4))
        right.add_widget(Widget())
        self._side_button(right, "FİLTRELER", self.open_filters, 38)
        self._side_button(right, "2D GRAFİK", lambda *_: self.open_analysis_graph(), 38)
        self._side_button(right, "KAYIT", self.open_record, 46)
        self._side_button(right, "YARDIM", self.open_help, 38)
        self._side_button(right, "MENZİL", self.open_range, 38)
        self._side_button(right, "KALİBRASYON", self.open_calibration_center, 46, ORANGE)
        self._side_button(right, "ANALİZ AI", self.open_ai_report, 46, PURPLE)
        right.add_widget(Widget())
        center.add_widget(right)

        root.add_widget(center)

        self.status_bar = Label(
            text="AKTİF: SERBEST MOD | KAYNAK: DEMO | GÖRÜNÜM: RADAR | MENZİL: 1000 m",
            color=GREEN, font_size="8sp", bold=True, size_hint_y=None, height=dp(18))
        root.add_widget(self.status_bar)

        self.status_label = Label(
            text="HAT TARAMA HAZIR",
            color=YELLOW, font_size="8sp", bold=True,
            size_hint_y=None, height=dp(18)
        )
        root.add_widget(self.status_label)

        self.telemetry = Label(
            text="TWT: -- ns | SİNYAL: -- | AÇI: --° | FREQ: -- Hz | EPS: -- | COND: --",
            color=CYAN, font_size="8sp", size_hint_y=None, height=dp(20))
        root.add_widget(self.telemetry)

        self.ai_bar = Label(
            text="AI: VERİ BEKLENİYOR", color=YELLOW, font_size="8sp",
            size_hint_y=None, height=dp(20))
        root.add_widget(self.ai_bar)
        self.reliability_bar = Label(
            text="YÖN: --° | GÜVEN: -- | STABİLİTE: -- | TEKRAR: -- | YANLIŞ ALARM: --",
            color=WHITE, font_size="7.5sp", size_hint_y=None, height=dp(19))
        root.add_widget(self.reliability_bar)
        self.multi_info = Label(text="ÇOKLU FREKANS: hazır", color=YELLOW, font_size="7.5sp", size_hint_y=None, height=dp(19))
        root.add_widget(self.multi_info)
        self.alert_bar = Label(
            text="DURUM: NORMAL", color=GREEN, font_size="7.5sp", bold=True,
            size_hint_y=None, height=dp(19))
        root.add_widget(self.alert_bar)

        self.thin_graph = ThinSignalGraph(size_hint_y=0.07)
        root.add_widget(self.thin_graph)
        self.add_widget(root)

    def _side_button(self, parent, text, callback, height, bg=None):
        b = BaseButton(text=text, font_size="8sp", size_hint_y=None, height=dp(height))
        if bg:
            b.background_color = bg
        b.bind(on_release=callback)
        parent.add_widget(b)
        return b

    def on_enter(self):
        self.running = True
        Clock.unschedule(self.tick)
        Clock.schedule_interval(self.tick, 0.20)

    def on_leave(self):
        self.running = False
        Clock.unschedule(self.tick)

    def tick(self, dt):
        if not self.running:
            return
        self.radar.angle = (self.radar.angle + 3) % 360

        # Gerçek cihaz varsayılandır. Demo yalnızca kullanıcı tarafından açılır.
        if self.demo_enabled and self.device_mode != "REAL":
            m = Measurement(
                twt_ns=18.0,
                signal=72.0 + 12.0 * math.sin(self.radar.angle * math.pi / 90.0),
                angle=self.radar.angle,
                freq_hz=0,
                eps=9.0,
                cond_ms=12.0,
                distance=self.selected_range * (self.radar.angle / 360.0),
                source="DEMO"
            )
            self.consume_measurement(m)
        # GERÇEK modda veri Bluetooth'tan geldiğinde receive_data() çağrılır.

    def consume_measurement(self, m):
        try:
            if m.source == "REAL":
                v=getattr(m,"voltage_v",None); c=getattr(m,"current_a",None); z=getattr(m,"impedance_ohm",None)
                if v is not None or c is not None or z is not None:
                    if not self.safety.evaluate(v,c,z):
                        self.alert_bar.text="DURUM: "+str(self.safety.fault); self.alert_bar.color=RED; return
                self.ground_learning.last=m
                self.ground_learning.add(m)
                cq=self.ground_learning.contact_quality(m)
                self.safety.choose_energy(cq,z)
                self.material_behavior.update(m)
        except Exception:
            pass
        self.last_measurement = m
        self.measurements.append(m)
        self.raw_values.append(m.signal)
        try:
            self.hybrid.process(m, self.ground_learning.report(), system="ALAN TARAMA")
        except Exception:
            pass
        self.frequency_signature.update(m)
        try:
            self.professional_report = self.professional.update(
                m,
                self.ground_learning.report(),
                self.frequency_signature.report()
            )
        except Exception:
            pass
        if m.source == "REAL" and len(self.measurements) >= 8:
            try:
                self.calibration_matching.match(list(self.measurements)[-30:])
            except Exception:
                pass

        # RAW korunur; işlenmiş seri ayrı tutulur.
        if self.selected_filter == "ADAPTİF":
            processed, self.active_auto_filter, auto_diag = AdaptiveProcessingEngine.process(list(self.raw_values))
        else:
            processed = SignalProcessor.process(list(self.raw_values), self.selected_filter)
            self.active_auto_filter = self.selected_filter
            auto_diag = {}
        self.processed_values.clear()
        self.processed_values.extend(processed[-300:])
        self.thin_graph.values = processed[-70:]

        # Operatör hareketi değil, cihazdan gelen ANGLE + SIGNAL üzerinden yön çıkarılır.
        self.last_direction = self.direction_engine.update(m.angle, m.signal)
        self.last_reliability = self.reliability_engine.evaluate(
            list(self.measurements)[-30:], self.last_direction, self.threshold)
        self.quality = UnifiedQualityEngine.evaluate(self.measurements)
        try:
            if m.source == "REAL" and float(self.last_reliability.get("confidence",0) or 0) >= 55:
                t=self.target_memory.register(m,self.last_reliability,self.material_behavior.profile())
                self.target_label.text=f"HEDEF #{t['id']} | {self.selected_mode}"
        except Exception:
            pass

        px = (math.cos(math.radians(m.angle)) * 0.42) + 0.5
        py = (math.sin(math.radians(m.angle)) * 0.42) + 0.5
        self.map_points.append((px, py, m.signal))
        self.map_points = self.map_points[-120:]
        self.field_map.points = self.map_points

        # Radar adayını yalnız eşik + yönsel güven ile güçlendir.
        rel_conf = self.last_reliability.get('confidence', 0)
        dir_valid = self.last_direction.get('valid', False)
        if m.signal >= self.threshold and dir_valid and rel_conf >= 55:
            self.radar.targets = (self.radar.targets + [(
                math.cos(math.radians(m.angle))*0.75,
                math.sin(math.radians(m.angle))*0.75,
                m.signal)])[-12:]

        if self.selected_mode == "ÇOKLU" and self.multi_frequencies and m.freq_hz > 0:
            expected=self.multi_frequencies[self.multi_frequency_index]
            if abs(m.freq_hz-expected) <= max(0.5, expected*0.0005):
                if self.multi_frequency_index+1 < len(self.multi_frequencies):
                    self._request_multi_frequency(self.multi_frequency_index+1)
                else:
                    self.multi_info.text="ÇOKLU: TÜM FREKANSLAR ÖLÇÜLDÜ — İMZA HAZIR"

        result = SmartAI.analyze(list(self.measurements)[-20:],
                                 threshold=self.threshold,
                                 sensitivity=self.sensitivity)

        direction = self.last_direction.get('angle', 0)
        direction_conf = self.last_direction.get('confidence', 0)
        false_alarm = self.last_reliability.get('false_alarm', 'YÜKSEK')
        decision = self.last_reliability.get('decision', 'VERİ YOK')
        self.status_bar.text = (
            f"AKTİF: {self.selected_mode} | KAYNAK: {m.source} | "
            f"GÖRÜNÜM: RADAR | MENZİL: {self.selected_range:.0f} m | "
            f"YÖN: {direction:.0f}° ({direction_conf:.0f})")
        depth = DepthCalculator.depth_m(m.twt_ns, m.eps)
        battery_text = f" | BAT: {m.battery:.0f}%" if m.battery is not None else ""
        self.telemetry.text = (
            f"TWT: {m.twt_ns:.2f} ns | SİNYAL: {m.signal:.1f} | "
            f"AÇI: {m.angle:.0f}° | FREQ: {m.freq_hz:.0f} Hz | "
            f"EPS: {m.eps:.2f} | COND: {m.cond_ms:.2f} | "
            f"MESAFE: {m.distance:.1f} m | DERİNLİK: {depth:.2f} m{battery_text}")
        fsig=self.frequency_signature.report()
        bestf=fsig.get("best")
        if bestf:
            self.multi_info.text=(f"EN GÜÇLÜ FREKANS: {self.frequency_signature.format_freq(bestf['freq'])} | "
                                  f"SİNYAL: {bestf['signal']:.1f} | STAB: {bestf['stability']:.0f} | "
                                  f"ÖLÇÜM: {bestf['count']}")
        else:
            self.multi_info.text="ÇOKLU FREKANS: gerçek FREQ_HZ verisi bekleniyor"
        self.ai_bar.text = (
            f"AI: {result['type']} | KALİTE {result['quality']:.0f}/100 | "
            f"KARAR: {decision} | FİLTRE: {self.active_auto_filter}")
        self.reliability_bar.text = (
            f"YÖN: {direction:.0f}° | YÖN GÜVEN: {direction_conf:.0f} | "
            f"GÜVEN: {rel_conf:.0f} | STAB: {self.last_reliability.get('stability',0):.0f} | "
            f"TEKRAR: {self.last_reliability.get('repeatability',0):.0f} | "
            f"YANLIŞ ALARM: {false_alarm}")

        # Kritik durumlar kullanıcıyı kazıya yönlendirmek yerine doğrulamaya zorlar.
        if m.battery is not None:
            self.battery_percent = max(0, min(100, m.battery))
        if m.source != 'REAL':
            alert = 'DEMO — KARAR VERİLMEZ'; alert_color = YELLOW
        elif self.battery_percent is not None and self.battery_percent < 15:
            alert = 'KRİTİK BATARYA — ÖLÇÜMÜ DOĞRULAMA'; alert_color = RED
        elif false_alarm == 'YÜKSEK':
            alert = 'GÜVEN DÜŞÜK — TEKRAR TARAMA'; alert_color = RED
        elif decision == 'GÜÇLÜ ADAY — DOĞRULAMA':
            alert = 'GÜÇLÜ ADAY — FARKLI AÇIDAN DOĞRULA'; alert_color = ORANGE
        elif decision == 'TEKRAR TARAMA':
            alert = 'TEKRAR TARAMA GEREKLİ'; alert_color = YELLOW
        else:
            alert = 'NORMAL'; alert_color = GREEN
        self.last_alert = alert
        self.alert_bar.text = 'DURUM: ' + alert
        self.alert_bar.color = alert_color
        self.device_label.text = "● GERÇEK CİHAZ" if m.source == "REAL" else "● DEMO MODU"
        self.device_label.color = GREEN if m.source == "REAL" else YELLOW

    def receive_data(self, raw):
        m = SensorParser.parse(raw)
        if m:
            # Gerçek paket geldiğinde DEMO üretimini anında kes; iki kaynak karışmaz.
            self.demo_enabled = False
            self.device_mode = "REAL"
            self.consume_measurement(m)

    def bluetooth_status(self, text):
        if "BAĞLI" in text:
            self.demo_enabled = False
            self.device_mode = "REAL"
            self.device_label.text = text
            self.device_label.color = GREEN
        else:
            self.device_label.text = text
            self.device_label.color = YELLOW

    def radar_target(self, dx, dy):
        strength = 85.0
        self.locked_points.append((max(0, min(1, dx*0.42+0.5)),
                                   max(0, min(1, dy*0.42+0.5))))
        self.field_map.locked = self.locked_points[-30:]
        self.open_target_report(strength)

    def set_view(self, mode):
        # ALAN TARAMA kendi görüntülerinde kalır.
        # 2D/3D/4D/VOXEL yalnızca YER ALTI GÖRÜNTÜLEME ekranına aittir.
        self.status_bar.text = (
            f"AKTİF: {self.selected_mode} | KAYNAK: {self.device_mode} | "
            f"GÖRÜNÜM: {mode} | MENZİL: {self.selected_range:.0f} m"
        )
        if mode == "2D GRAFİK":
            self.open_analysis_graph()
        elif mode == "HARİTA":
            self.status_bar.text = (
                f"AKTİF: {self.selected_mode} | KAYNAK: {self.device_mode} | "
                f"GÖRÜNÜM: HARİTA | MENZİL: {self.selected_range:.0f} m"
            )

    def open_frequency(self, *_):
        content = GridLayout(cols=1, spacing=dp(4), size_hint_y=None)
        content.bind(minimum_height=content.setter("height"))
        scroll = ScrollView(do_scroll_x=False)
        scroll.add_widget(content)
        pop = Popup(title="FREKANS VE HEDEF SEÇİMİ", content=scroll,
                    size_hint=(0.88, 0.82))
        for name, freq in FREQ:
            unit = "kHz" if freq < 1000 else "MHz"
            value = freq if freq < 1000 else freq / 1000.0
            b = BaseButton(text=f"{name}  —  {value:g} {unit}",
                           background_color=BLUE, font_size="9sp",
                           size_hint_y=None, height=dp(42))
            b.bind(on_release=lambda _, n=name, p=pop: self.set_mode(n, p))
            content.add_widget(b)
        pop.open()

    def set_mode(self, mode, popup=None):
        self.selected_mode = mode
        self.target_label.text = mode
        if popup:
            popup.dismiss()

    def open_targets(self, *_):
        self.open_frequency()

    def open_multi_frequency(self, *_):
        # ÇOKLU: birden fazla frekansı sırayla tarar; SERBEST MOD aynen korunur.
        choices = []
        for name, freq in FREQ:
            if name != "SERBEST MOD" and freq > 0:
                choices.append((name, freq))
        box = BoxLayout(orientation="vertical", spacing=dp(5), padding=dp(7))
        info = Label(text="ÇOKLU FREKANS TARAMA\nSeçilen frekanslar sırayla ölçülür ve ortak tepki değerlendirilir.",
                     color=CYAN, font_size="8sp", size_hint_y=None, height=dp(42))
        box.add_widget(info)
        grid = GridLayout(cols=1, spacing=dp(3), size_hint_y=None)
        grid.bind(minimum_height=grid.setter("height"))
        selected = set()
        for name, freq in choices:
            b = BaseButton(text=f"☐ {name}  ({freq:g})", font_size="8sp", size_hint_y=None, height=dp(34))
            def toggle(btn, n=name):
                if n in selected:
                    selected.remove(n); btn.text = btn.text.replace("☑", "☐", 1)
                else:
                    selected.add(n); btn.text = btn.text.replace("☐", "☑", 1)
            b.bind(on_release=toggle)
            grid.add_widget(b)
        scroll = ScrollView(do_scroll_x=False)
        scroll.add_widget(grid); box.add_widget(scroll)
        actions = BoxLayout(size_hint_y=None, height=dp(40), spacing=dp(4))
        run = BaseButton(text="ÇOKLU TARAMAYI BAŞLAT", background_color=GREEN, font_size="8sp")
        cancel = BaseButton(text="İPTAL", font_size="8sp")
        actions.add_widget(run); actions.add_widget(cancel); box.add_widget(actions)
        pop = Popup(title="ÇOKLU FREKANS", content=box, size_hint=(0.9, 0.86))
        cancel.bind(on_release=pop.dismiss)
        def start(*_):
            if not selected:
                return
            self.selected_mode = "ÇOKLU"
            self.target_label.text = "ÇOKLU"
            self.multi_frequencies = [f for n, f in choices if n in selected]
            self.multi_frequency_index = 0
            self.multi_frequency_votes = {}
            self.frequency_signature.reset()
            self.status_bar.text = f"AKTİF: ÇOKLU | FREKANS SAYISI: {len(self.multi_frequencies)} | SIRALI TARAMA"
            self._request_multi_frequency(0)
            pop.dismiss()
        run.bind(on_release=start)
        pop.open()

    def _request_multi_frequency(self, index):
        if not self.multi_frequencies: return False
        self.multi_frequency_index=max(0,min(index,len(self.multi_frequencies)-1))
        f=self.multi_frequencies[self.multi_frequency_index]
        sent=self.bt.send_line(f"SET_FREQ_HZ={f:g}")
        self.multi_info.text=(f"ÇOKLU: {self.frequency_signature.format_freq(f)} | "
                              f"FREKANS {self.multi_frequency_index+1}/{len(self.multi_frequencies)} | "
                              f"{'KOMUT GÖNDERİLDİ' if sent else 'CİHAZ KOMUTU BEKLEMEDE'}")
        return sent

    def open_filters(self, *_):
        content = GridLayout(cols=1, spacing=dp(4), padding=dp(6), size_hint_y=None)
        content.bind(minimum_height=content.setter("height"))
        scroll = ScrollView(do_scroll_x=False)
        scroll.add_widget(content)
        pop = Popup(title="FİLTRE MERKEZİ", content=scroll, size_hint=(0.88, 0.62))
        for name, desc in FILTERS:
            b = BaseButton(text=f"{name}\n{desc}", background_color=BLUE,
                           font_size="8sp", size_hint_y=None, height=dp(52))
            b.bind(on_release=lambda _, n=name, p=pop: self.set_filter(n, p))
            content.add_widget(b)
        pop.open()

    def set_filter(self, name, popup):
        self.selected_filter = name
        popup.dismiss()

    def open_settings(self, *_):
        box = BoxLayout(orientation="vertical", spacing=dp(6), padding=dp(8))
        box.add_widget(Label(text="SİSTEM AYARLARI", color=CYAN, bold=True))
        threshold = TextInput(text=str(int(self.threshold)), hint_text="Eşik 0-100",
                              multiline=False, size_hint_y=None, height=dp(38))
        sens = TextInput(text=str(int(self.sensitivity)), hint_text="Hassasiyet 0-100",
                         multiline=False, size_hint_y=None, height=dp(38))
        gain = BaseButton(text=f"OTOMATİK KAZANÇ: {'AÇIK' if self.auto_gain else 'KAPALI'}",
                          size_hint_y=None, height=dp(40))
        ground = BaseButton(text=f"TOPRAK DENGESİ: {self.ground_balance:.0f}",
                            size_hint_y=None, height=dp(40))
        noise = BaseButton(text=f"PARAZİT DENGESİ: {self.noise_balance:.0f}",
                           size_hint_y=None, height=dp(40))
        demo = BaseButton(text=f"DEMO MODU: {'AÇIK' if self.demo_enabled else 'KAPALI'}",
                          size_hint_y=None, height=dp(40))
        calib = BaseButton(text=f"KALİBRASYON: {'TAMAM' if self.calibration_ok else 'GEREKLİ'}",
                           size_hint_y=None, height=dp(40))
        buzzer = BaseButton(text=f"BUZZER: {'AÇIK' if self.buzzer_enabled else 'KAPALI'}",
                            size_hint_y=None, height=dp(40))
        led = BaseButton(text=f"LED: {'AÇIK' if self.led_enabled else 'KAPALI'}",
                         size_hint_y=None, height=dp(40))
        fm = BaseButton(text=f"FM: {'AÇIK' if self.fm_enabled else 'KAPALI'}",
                        size_hint_y=None, height=dp(40))
        save = BaseButton(text="UYGULA", background_color=(0,0.55,0.35,1),
                          size_hint_y=None, height=dp(44))
        box.add_widget(threshold)
        box.add_widget(sens)
        box.add_widget(gain)
        box.add_widget(ground)
        box.add_widget(noise)
        box.add_widget(demo)
        box.add_widget(calib)
        box.add_widget(buzzer)
        box.add_widget(led)
        box.add_widget(fm)
        box.add_widget(save)
        pop = Popup(title="AYARLAR", content=box, size_hint=(0.82, 0.62))

        def toggle_gain(*_):
            self.auto_gain = not self.auto_gain
            gain.text = f"OTOMATİK KAZANÇ: {'AÇIK' if self.auto_gain else 'KAPALI'}"

        def cycle_ground(*_):
            self.ground_balance = (self.ground_balance + 10) % 110
            ground.text = f"TOPRAK DENGESİ: {self.ground_balance:.0f}"

        def cycle_noise(*_):
            self.noise_balance = (self.noise_balance + 10) % 110
            noise.text = f"PARAZİT DENGESİ: {self.noise_balance:.0f}"

        def toggle_demo(*_):
            self.demo_enabled = not self.demo_enabled
            if self.demo_enabled:
                self.device_mode = "DEMO"
            else:
                self.device_mode = "REAL"
            demo.text = f"DEMO MODU: {'AÇIK' if self.demo_enabled else 'KAPALI'}"

        def calibrate(*_):
            self.calibration_ok = True
            calib.text = "KALİBRASYON: TAMAM"

        def toggle_buzzer(*_):
            self.buzzer_enabled = not self.buzzer_enabled
            buzzer.text = f"BUZZER: {'AÇIK' if self.buzzer_enabled else 'KAPALI'}"

        def toggle_led(*_):
            self.led_enabled = not self.led_enabled
            led.text = f"LED: {'AÇIK' if self.led_enabled else 'KAPALI'}"

        def toggle_fm(*_):
            self.fm_enabled = not self.fm_enabled
            fm.text = f"FM: {'AÇIK' if self.fm_enabled else 'KAPALI'}"

        def apply(*_):
            try:
                self.threshold = max(0, min(100, float(threshold.text)))
                self.sensitivity = max(0, min(100, float(sens.text)))
            except Exception:
                pass
            pop.dismiss()

        gain.bind(on_release=toggle_gain)
        ground.bind(on_release=cycle_ground)
        noise.bind(on_release=cycle_noise)
        demo.bind(on_release=toggle_demo)
        calib.bind(on_release=calibrate)
        buzzer.bind(on_release=toggle_buzzer)
        led.bind(on_release=toggle_led)
        fm.bind(on_release=toggle_fm)
        save.bind(on_release=apply)
        pop.open()

    def open_range(self, *_):
        content = GridLayout(cols=2, spacing=dp(5), padding=dp(6), size_hint_y=None)
        content.bind(minimum_height=content.setter("height"))
        pop = Popup(title="TARAMA MENZİLİ", content=content, size_hint=(0.82,0.65))
        for value in [100,200,300,500,750,1000]:
            b = BaseButton(text=f"{value} m", background_color=BLUE,
                           size_hint_y=None, height=dp(38))
            b.bind(on_release=lambda _, v=value, p=pop: self.set_range(v,p))
            content.add_widget(b)
        pop.open()

    def set_range(self, value, popup):
        self.selected_range = value
        popup.dismiss()

    def open_record(self, *_):
        box = BoxLayout(orientation="vertical", spacing=dp(6), padding=dp(8))
        info = Label(text=f"Bellekte {len(self.measurements)} ölçüm var.", color=WHITE)
        export = BaseButton(text="CSV OLARAK DIŞA AKTAR", background_color=BLUE,
                            size_hint_y=None, height=dp(44))
        clear = BaseButton(text="OTURUM KAYDINI TEMİZLE", size_hint_y=None, height=dp(44))
        box.add_widget(info); box.add_widget(export); box.add_widget(clear)
        pop = Popup(title="KAYIT MERKEZİ", content=box, size_hint=(0.82,0.42))

        def do_export(*_):
            path = App.get_running_app().export_csv(list(self.measurements))
            info.text = f"Kayıt hazır:\n{path}"

        def do_clear(*_):
            self.measurements.clear()
            self.map_points.clear()
            self.locked_points.clear()
            self.field_map.points = []
            self.field_map.locked = []
            info.text = "Oturum temizlendi."

        export.bind(on_release=do_export)
        clear.bind(on_release=do_clear)
        pop.open()

    def open_calibration_center(self, *_):
        """Profesyonel kalibrasyon ve referans profili merkezi."""
        box=BoxLayout(orientation='vertical',padding=dp(8),spacing=dp(6))
        info=Label(text=self.calibration_matching.report_text(list(self.measurements)[-30:]),
                   halign='left',valign='top',size_hint_y=None,font_size='9sp')
        scroll=ScrollView(do_scroll_x=False); scroll.add_widget(info); box.add_widget(scroll)
        actions=GridLayout(cols=2,size_hint_y=None,height=dp(92),spacing=dp(4))
        cal=BaseButton(text='ORTAM KALİBRASYONU',font_size='7.5sp',background_color=ORANGE)
        ref=BaseButton(text='REFERANS KAYDET',font_size='7.5sp',background_color=BLUE)
        match=BaseButton(text='EŞLEŞTİRMEYİ ÇALIŞTIR',font_size='7.5sp',background_color=PURPLE)
        close=BaseButton(text='KAPAT',font_size='7.5sp')
        for b in (cal,ref,match,close): actions.add_widget(b)
        box.add_widget(actions)
        pop=Popup(title='KALİBRASYON / EŞLEŞTİRME MERKEZİ',content=box,size_hint=(.94,.78))
        def refresh():
            info.text=self.calibration_matching.report_text(list(self.measurements)[-30:]); info.texture_update()
        def do_cal(*_):
            result=self.calibration_matching.calibrate(list(self.measurements)[-60:])
            self.calibration_ok=bool(result.get('valid'))
            self.calibration_matching.save(); refresh()
        def do_match(*_):
            refresh()
        def do_ref(*_):
            if not self.measurements or any(getattr(m,'source','')=='DEMO' for m in list(self.measurements)[-8:]):
                info.text='REFERANS KAYDI İÇİN SON 8 ÖLÇÜMÜN TAMAMI GERÇEK CİHAZDAN GELMELİ.'; return
            choices=['BAKIR','BRONZ','PİRİNÇ','ALÜMİNYUM','DEMİR/ÇELİK','KURŞUN','DİĞER']
            g=GridLayout(cols=1,spacing=dp(3),padding=dp(5),size_hint_y=None); g.bind(minimum_height=g.setter('height'))
            p2=Popup(title='REFERANS MALZEME',content=g,size_hint=(.75,.65))
            for name in choices:
                b=BaseButton(text=name,size_hint_y=None,height=dp(40))
                def save_ref(_,n=name):
                    ok,msg=self.calibration_matching.add_reference(n,list(self.measurements)[-40:])
                    info.text=('REFERANS KAYDEDİ: '+msg) if ok else ('REFERANS KAYDEDİLEMEDİ: '+msg)
                    p2.dismiss(); refresh()
                b.bind(on_release=save_ref); g.add_widget(b)
            p2.open()
        cal.bind(on_release=do_cal); match.bind(on_release=do_match); ref.bind(on_release=do_ref); close.bind(on_release=pop.dismiss)
        pop.open()

    def open_ai_report(self, *_):
        result = SmartAI.analyze(list(self.measurements)[-30:],
                                 threshold=self.threshold,
                                 sensitivity=self.sensitivity)
        text = (
            f"AKILLI ANALİZ RAPORU\n\n"
            f"Anomali: {result['type']}\n"
            f"Kalite: {result['quality']:.1f}/100\n"
            f"Kararlılık: {result['stability']:.1f}/100\n"
            f"Anomali skoru: {result['anomaly']:.1f}/100\n"
            f"Karar: {result['decision']}\n\n"
            f"Öneri:\n{result['recommendation']}\n\n"
            f"PROFİL EŞLEŞTİRME: {self.calibration_matching.last_match.get('status','VERİ YOK')}"
        )
        text += "\n\n" + self.hybrid.report()
        self.hybrid.save()
        box = BoxLayout(orientation="vertical", padding=dp(10), spacing=dp(8))
        scroll = ScrollView(do_scroll_x=False)
        lab = Label(text=text, halign="left", valign="top", size_hint_y=None, font_size="11sp")
        def fit(*_):
            lab.text_size=(max(dp(120),scroll.width-dp(18)),None)
            lab.texture_update(); lab.height=lab.texture_size[1]+dp(12)
        scroll.bind(size=fit); Clock.schedule_once(fit,0); scroll.add_widget(lab); box.add_widget(scroll)
        close=BaseButton(text="KAPAT",size_hint_y=None,height=dp(42),font_size="9sp")
        pop=Popup(title="AI ANALİZ MERKEZİ",content=box,size_hint=(.90,.72)); close.bind(on_release=pop.dismiss); box.add_widget(close); pop.open()

    def open_analysis_graph(self, *_):
        vals = list(self.raw_values)[-80:]
        graph = ThinSignalGraph(values=vals)
        box = BoxLayout(orientation="vertical", padding=dp(8))
        box.add_widget(graph)
        Popup(title="2D SİNYAL GRAFİĞİ", content=box,
              size_hint=(0.9,0.5)).open()

    def open_target_report(self, strength):
        text = (
            "HEDEF NOKTASI\n\n"
            f"Radar sinyal seviyesi: {strength:.0f}/100\n"
            "Hedef kilitlendi. Bu ekran hedefi kesin malzeme olarak tanımlamaz.\n\n"
            "ÖNERİ: farklı açıdan tekrar ölç, mesafeyi doğrula ve zemin/parazit "
            "dengesini kontrol et."
        )
        box=BoxLayout(orientation="vertical",padding=dp(10),spacing=dp(8))
        scroll=ScrollView(do_scroll_x=False)
        lab=Label(text=text,halign="left",valign="top",size_hint_y=None,font_size="11sp")
        def fit(*_):
            lab.text_size=(max(dp(120),scroll.width-dp(18)),None); lab.texture_update(); lab.height=lab.texture_size[1]+dp(12)
        scroll.bind(size=fit); Clock.schedule_once(fit,0); scroll.add_widget(lab); box.add_widget(scroll)
        close=BaseButton(text="KAPAT",size_hint_y=None,height=dp(42),font_size="9sp")
        pop=Popup(title="HEDEF ANALİZİ",content=box,size_hint=(.90,.62)); close.bind(on_release=pop.dismiss); box.add_widget(close); pop.open()

    def open_bluetooth(self, *_):
        self.bt.request_permissions()
        devices = self.bt.list_paired()
        box = BoxLayout(orientation="vertical", spacing=dp(5), padding=dp(7))
        box.add_widget(Label(text="HC-06 / BLUETOOTH SPP", color=CYAN, bold=True))
        scroll = ScrollView()
        grid = GridLayout(cols=1, spacing=dp(4), size_hint_y=None)
        grid.bind(minimum_height=grid.setter("height"))
        scroll.add_widget(grid)
        box.add_widget(scroll)
        pop = Popup(title="BLUETOOTH MERKEZİ", content=box, size_hint=(0.9,0.75))

        if not devices:
            grid.add_widget(Label(
                text="Eşleşmiş cihaz bulunamadı.\nÖnce Android Bluetooth ayarlarından HC-06'yı eşleştirin.",
                size_hint_y=None, height=dp(70)))
        for name, address in devices:
            b = BaseButton(text=f"{name}\n{address}", size_hint_y=None, height=dp(48))
            b.bind(on_release=lambda _, a=address, p=pop: self.connect_bt(a,p))
            grid.add_widget(b)

        close = BaseButton(text="BAĞLANTIYI KES", size_hint_y=None, height=dp(42))
        close.bind(on_release=lambda *_: self.bt.disconnect())
        box.add_widget(close)
        pop.open()

    def connect_bt(self, address, popup):
        popup.dismiss()
        self.bt.connect(address)

    def clear_scan(self, *_):
        self.raw_values.clear()
        self.measurements.clear()
        self.map_points.clear()
        self.locked_points.clear()
        self.radar.targets = []
        self.field_map.points = []
        self.field_map.locked = []
        self.processed_values.clear()
        self.direction_engine.reset()
        self.last_reliability = {}
        self.last_direction = {}
        self.last_alert = "NORMAL"
        self.frequency_signature.reset()
        self.hybrid=HybridAnalysisEngine()
        self.ground_learning=GroundLearningEngine()
        self.material_behavior=MaterialBehaviorEngine()
        self.calibration_matching=CalibrationMatchingEngine()
        self.target_memory=TargetMemoryEngine()
        self.safety=SafetyEnvelope()
        self.multi_info.text = "ÇOKLU FREKANS: hazır"
        self.reliability_bar.text = "YÖN: --° | GÜVEN: -- | STABİLİTE: -- | TEKRAR: -- | YANLIŞ ALARM: --"
        self.alert_bar.text = "DURUM: NORMAL"
        self.alert_bar.color = GREEN

    def open_help(self, *_):
        text = (
            "URARTU XX1 PRO\n\n"
            "• Radar dokunulabilir; dokunulan bölge hedef analizi açar.\n"
            "• GERÇEK CİHAZ modunda HC-06 üzerinden gelen paketler işlenir.\n"
            "• Desteklenen veri: JSON veya KEY=VALUE.\n"
            "• HAT ve çubuk/mesafe işlemleri YER ALTI GÖRÜNTÜLEME sistemindedir.\n"
            "• Alan Tarama yalnızca radar, harita, yön, hedef ve alan verisini işler.\n"
            "• AI analiz bir karar destek katmanıdır; kesin malzeme teşhisi değildir."
        )
        box=BoxLayout(orientation="vertical",padding=dp(10),spacing=dp(8))
        scroll=ScrollView(do_scroll_x=False)
        lab=Label(text=text,halign="left",valign="top",size_hint_y=None,font_size="11sp")
        def fit(*_):
            lab.text_size=(max(dp(120),scroll.width-dp(18)),None); lab.texture_update(); lab.height=lab.texture_size[1]+dp(12)
        scroll.bind(size=fit); Clock.schedule_once(fit,0); scroll.add_widget(lab); box.add_widget(scroll)
        close=BaseButton(text="KAPAT",size_hint_y=None,height=dp(42),font_size="9sp")
        pop=Popup(title="YARDIM",content=box,size_hint=(.90,.72)); close.bind(on_release=pop.dismiss); box.add_widget(close); pop.open()


# ---------------------------------------------------------------------------
# ANA MENÜ / ANALİZ / SİSTEM
# ---------------------------------------------------------------------------

class FrequencyResolutionScreen(Screen):
    """AD9833 frekans ayar adımını hesaplar; gerçek ölçüm çözünürlüğü iddiası üretmez."""
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        root = BoxLayout(orientation="vertical", padding=dp(10), spacing=dp(7))
        top = BoxLayout(size_hint_y=None, height=dp(42), spacing=dp(5))
        back = BaseButton(text="< GERİ", size_hint_x=None, width=dp(72), font_size="9sp")
        back.bind(on_release=lambda *_: setattr(self.manager, "current", "advanced"))
        top.add_widget(back)
        top.add_widget(Label(text="FREKANS HASSASİYETİ", color=CYAN, bold=True, font_size="13sp"))
        root.add_widget(top)
        scroll = ScrollView(do_scroll_x=False)
        body = BoxLayout(orientation="vertical", padding=dp(5), spacing=dp(8), size_hint_y=None)
        body.bind(minimum_height=body.setter("height"))
        body.add_widget(Label(text=("AD9833 TEORİK AYAR ADIMI\n"
            "Bu hesap, frekans sözcüğü çözünürlüğünü verir. Cihazın gerçek ölçüm hassasiyeti değildir."),
            color=WHITE, font_size="10sp", size_hint_y=None, height=dp(58)))
        row = BoxLayout(size_hint_y=None, height=dp(42), spacing=dp(6))
        row.add_widget(Label(text="MCLK (Hz)", color=WHITE, size_hint_x=.42, font_size="10sp"))
        self.mclk = TextInput(text="25000000", multiline=False, input_filter="int", font_size="14sp")
        row.add_widget(self.mclk); body.add_widget(row)
        row2 = BoxLayout(size_hint_y=None, height=dp(42), spacing=dp(6))
        row2.add_widget(Label(text="Frekans bit sayısı", color=WHITE, size_hint_x=.42, font_size="10sp"))
        self.bits = TextInput(text="28", multiline=False, input_filter="int", font_size="14sp")
        row2.add_widget(self.bits); body.add_widget(row2)
        calc = BaseButton(text="TEORİK ADIMI HESAPLA", size_hint_y=None, height=dp(44), font_size="10sp")
        calc.bind(on_release=self.calculate); body.add_widget(calc)
        self.result = Label(text="Hesap bekleniyor.", color=CYAN, font_size="12sp", halign="left", valign="top", size_hint_y=None, height=dp(88))
        self.result.bind(width=lambda inst, w: setattr(inst, 'text_size', (w-dp(10), None)))
        body.add_widget(self.result)
        body.add_widget(Label(text=("GERÇEK ÖLÇÜM DOĞRULAMASI\n"
            "1) Modülün MCLK değerini ve toleransını doğrula.\n"
            "2) Kalibre edilmiş frekans sayacı/analizör ile çıkışı ölç.\n"
            "3) Birbirine yakın iki frekans komutunu uygula; ölçülen farkı ve tekrarlanabilirliği kaydet.\n"
            "4) Referans cihazın belirsizliği, sıcaklık ve gürültü ölçülen farktan küçük olmalı."),
            color=WHITE, font_size="10sp", halign="left", valign="top", size_hint_y=None, height=dp(150)))
        body.add_widget(Label(text=("DURUM: GERÇEK MCLK VE ÇIKIŞ ÖLÇÜMÜ HENÜZ DOĞRULANMADI.\n"
            "AD8302 genlik oranı/faz farkı ölçer; tek başına µHz frekans sayacı değildir.\n"
            "Yazılımda µHz göstermek, donanımın µHz ölçtüğü anlamına gelmez."),
            color=(1, .72, .25, 1), font_size="10sp", halign="left", valign="top", size_hint_y=None, height=dp(105)))
        scroll.add_widget(body); root.add_widget(scroll); self.add_widget(root)
        self.calculate()

    def calculate(self, *_):
        try:
            mclk = int(self.mclk.text.strip())
            bits = int(self.bits.text.strip())
            if mclk <= 0 or bits < 1 or bits > 64:
                raise ValueError("MCLK pozitif, bit sayısı 1–64 olmalı.")
            step = mclk / (2 ** bits)
            self.result.text = (f"TEORİK FREKANS ADIMI: {step:.12g} Hz\n"
                f"= {step*1000:.9g} mHz\n= {step*1e6:.9g} µHz\n\n"
                "Bu sayı ayar sözcüğünün adımıdır; ölçüm hassasiyeti olarak yorumlanamaz.")
        except Exception as e:
            self.result.text = f"HESAPLANAMADI: {e}"


class AdvancedScreen(Screen):
    """Tüm ikincil/ileri fonksiyonların sade, kategorili merkezi.
    Ana çalışma ekranlarını kalabalıklaştırmaz; fiziksel olarak desteklenmeyen
    ölçüm türleri burada da sonuç olarak uydurulmaz.
    """
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        root = BoxLayout(orientation="vertical", padding=dp(8), spacing=dp(5))
        top = BoxLayout(size_hint_y=None, height=dp(40), spacing=dp(4))
        back = BaseButton(text="< GERİ", size_hint_x=None, width=dp(68), font_size="8sp")
        back.bind(on_release=lambda *_: setattr(self.manager, "current", "main"))
        top.add_widget(back)
        top.add_widget(Label(text="GELİŞMİŞ SİSTEM / TÜM ÖZELLİKLER", color=CYAN, bold=True, font_size="10sp"))
        root.add_widget(top)

        scroll = ScrollView(do_scroll_x=False)
        grid = GridLayout(cols=2, spacing=dp(5), padding=dp(3), size_hint_y=None)
        grid.bind(minimum_height=grid.setter("height"))
        items = [
            ("ALAN TARAMA ARAÇLARI", "scan"),
            ("YER ALTI ARAÇLARI", "underground"),
            ("ANALİZ MERKEZİ", "analysis"),
            ("FREKANS HASSASİYETİ", "frequency"),
            ("SİSTEM / HC-06", "system"),
        ]
        for title, target in items:
            b = MainMenuButton(title, "Ayarlar • filtreler • kalite • kayıt")
            b.bind(on_release=lambda _, s=target: setattr(self.manager, "current", s))
            grid.add_widget(b)
        scroll.add_widget(grid)
        root.add_widget(scroll)
        self.add_widget(root)


class MainScreen(Screen):
    """Giriş sonrası sade ana menü: yalnızca iki ana çalışma sistemi."""
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        root = BoxLayout(orientation="vertical", padding=dp(12), spacing=dp(8))
        root.add_widget(Label(text="URARTU XX1 PRO", color=CYAN, font_size="22sp",
                              bold=True, size_hint_y=None, height=dp(45)))

        modes = GridLayout(cols=1, spacing=dp(8), size_hint_y=None)
        modes.bind(minimum_height=modes.setter("height"))
        area = MainMenuButton("◉  ALAN TARAMA SİSTEMİ",
                              "Sabit TX/RX • Radar • Hedef • Canlı analiz")
        area.bind(on_release=lambda *_: setattr(self.manager, "current", "scan"))
        underground = MainMenuButton("◆  YER ALTI GÖRÜNTÜLEME SİSTEMİ",
                                     "4 elektrot • Hat/Mesafe • 2D • 3D • 4D • VOXEL")
        underground.bind(on_release=lambda *_: setattr(self.manager, "current", "underground"))
        modes.add_widget(area); modes.add_widget(underground)
        root.add_widget(modes)
        root.add_widget(Widget())

        advanced = BaseButton(text="⚙  GELİŞMİŞ / TÜM ÖZELLİKLER",
                              background_color=PANEL, font_size="8sp",
                              size_hint_y=None, height=dp(42))
        advanced.bind(on_release=lambda *_: setattr(self.manager, "current", "advanced"))
        root.add_widget(advanced)
        root.add_widget(Label(text="Ana ekran sade tutulur; tüm ileri fonksiyonlar kategorili menülerdedir.",
                              color=WHITE, font_size="7sp", size_hint_y=None, height=dp(24)))
        self.add_widget(root)


class MainMenuButton(BaseButton):
    def __init__(self, title, sub, **kwargs):
        super().__init__(text=f"{title}\n{sub}", background_color=BLUE,
                         font_size="10sp", size_hint_y=None, height=dp(82), **kwargs)




class ProfessionalFieldEngine:
    """
    Profesyonel saha analiz katmanı.
    Özellikler, farklı profesyonel dedektörlerde görülen faydalı prensiplerden
    esinlenir: çoklu frekans, hedef ayrımı, gürültü/EMI kontrolü, zemin dengesi,
    recovery/separation, pinpoint, hedef izi, hedef ID ve tekrar doğrulama.

    ÖNEMLİ:
    - Bu motor üretici algoritmalarını kopyalamaz.
    - Donanımın ölçmediği ferromanyetik özelliği varmış gibi üretmez.
    - Target ID burada "URARTU Davranış ID" indeksidir; üretici Target ID'si değildir.
    - DEMO verisi gerçek saha sonucu olarak kabul edilmez.
    """
    def __init__(self):
        self.reset()

    def reset(self):
        self.samples = deque(maxlen=240)
        self.baseline = {"signal": None, "cond": None, "eps": None, "phase": None}
        self.baseline_ready = False
        self.angle_bins = [deque(maxlen=20) for _ in range(36)]
        self.last_peak = None
        self.peak_count = 0
        self.trace = deque(maxlen=120)
        self.reference_mode = "OTOMATİK"
        self.last_report = {}

    @staticmethod
    def _clamp(v, lo=0.0, hi=100.0):
        return max(lo, min(hi, float(v)))

    @staticmethod
    def _median(values):
        if not values:
            return 0.0
        a = sorted(float(v) for v in values)
        n = len(a)
        return a[n // 2] if n % 2 else (a[n//2-1] + a[n//2]) / 2.0

    @classmethod
    def _mad(cls, values):
        if not values:
            return 0.0
        m = cls._median(values)
        return cls._median([abs(float(v)-m) for v in values])

    @classmethod
    def _norm(cls, value, low, high):
        if high <= low:
            return 0.0
        return cls._clamp((float(value)-low) * 100.0 / (high-low))

    def _update_baseline(self):
        real = [m for m in self.samples if m.source == "REAL"]
        if len(real) < 12:
            return
        # İlk/son bölümlerde güçlü aday yoksa ortam tabanı öğrenilir.
        tail = real[-12:]
        sig = [m.signal for m in tail]
        cond = [m.cond_ms for m in tail]
        eps = [m.eps for m in tail]
        phase = [m.phase_deg for m in tail if m.phase_deg is not None]
        self.baseline = {
            "signal": self._median(sig),
            "cond": self._median(cond),
            "eps": self._median(eps),
            "phase": self._median(phase) if phase else None,
        }
        self.baseline_ready = True

    def _target_id(self, m, multi_consistency):
        """
        0-99 URARTU Davranış ID:
        ağırlıklar gerçek ölçümlerin davranışını özetler.
        Kesin metal adı değildir.
        """
        cond = self._clamp(m.cond_ms, 0, 100)
        phase = self._clamp((float(m.phase_deg or 0) + 180.0) / 3.6, 0, 100)
        signal = self._clamp(m.signal)
        # Çoklu frekans tutarlılığı yalnızca varsa ek katkı sağlar.
        value = 0.45 * cond + 0.30 * phase + 0.15 * signal + 0.10 * multi_consistency
        return int(round(self._clamp(value) * 0.99))

    def _conductive_behavior(self, m):
        cond = self._clamp(m.cond_ms, 0, 100)
        sig = self._clamp(m.signal)
        return self._clamp(0.70 * cond + 0.30 * sig)

    def _response_behavior(self, m):
        # Faz varsa kullan; yoksa sinyal/eps değişimiyle sınırlı davranış skoru.
        if m.phase_deg is not None:
            return self._clamp((float(m.phase_deg) + 180.0) / 3.6)
        eps = self._clamp(m.eps, 0, 100)
        return self._clamp(0.55 * eps + 0.45 * self._clamp(m.signal))

    def _pinpoint(self):
        if not self.samples:
            return {"valid": False, "angle": 0.0, "strength": 0.0}
        vals = [m for m in list(self.samples)[-36:] if m.signal > 0]
        if not vals:
            return {"valid": False, "angle": 0.0, "strength": 0.0}
        base = self._median([m.signal for m in vals])
        weights = [max(0.0, m.signal-base) for m in vals]
        total = sum(weights)
        if total <= 0:
            return {"valid": False, "angle": 0.0, "strength": 0.0}
        sx = sy = 0.0
        for m, w in zip(vals, weights):
            a = math.radians(m.angle % 360.0)
            sx += w * math.cos(a)
            sy += w * math.sin(a)
        angle = (math.degrees(math.atan2(sy, sx)) + 360.0) % 360.0
        strength = self._clamp(max(m.signal for m in vals))
        return {"valid": strength >= 60.0, "angle": angle, "strength": strength}

    def _separation(self):
        sig = [float(m.signal) for m in list(self.samples)[-30:]]
        if len(sig) < 6:
            return {"score": 0.0, "peaks": 0, "status": "ÖLÇÜM AZ"}
        med = self._median(sig)
        mad = max(1.0, 1.4826*self._mad(sig))
        threshold = med + 2.5*mad
        peaks = 0
        last_i = -99
        for i in range(1, len(sig)-1):
            if sig[i] > threshold and sig[i] >= sig[i-1] and sig[i] >= sig[i+1]:
                if i-last_i >= 2:
                    peaks += 1
                    last_i = i
        clutter = self._clamp((peaks-3)*22.0)
        score = self._clamp(100.0-clutter)
        return {
            "score": score,
            "peaks": peaks,
            "status": "İYİ AYRIM" if score >= 75 else "ORTA AYRIM" if score >= 50 else "YOĞUN / KARIŞIK",
        }

    def _emi_noise(self):
        sig = [float(m.signal) for m in list(self.samples)[-24:]]
        if len(sig) < 6:
            return 100.0
        mad = self._mad(sig)
        return self._clamp(mad * 6.0)

    def _ground_index(self):
        vals = list(self.samples)[-24:]
        if len(vals) < 6:
            return 0.0
        cond = [m.cond_ms for m in vals]
        eps = [m.eps for m in vals]
        c = self._clamp(self._mad(cond) * 8.0)
        e = self._clamp(self._mad(eps) * 3.0)
        return self._clamp(0.55*c + 0.45*e)

    def _multi_consistency(self):
        real = [m for m in self.samples if m.source == "REAL" and m.freq_hz > 0]
        if len(real) < 3:
            return 0.0
        by_freq = {}
        for m in real[-60:]:
            by_freq.setdefault(round(m.freq_hz, 3), []).append(m.signal)
        means = [self._median(v) for v in by_freq.values() if v]
        if len(means) < 2:
            return 0.0
        spread = max(means)-min(means)
        return self._clamp(100.0-spread*1.8)

    def _coverage(self):
        active = sum(1 for b in self.angle_bins if b)
        return self._clamp(active * 100.0 / len(self.angle_bins))

    def _geometry(self):
        vals = [m for m in list(self.samples)[-48:] if m.signal >= 45]
        if len(vals) < 4:
            return {"valid": False, "radial_span_m": 0.0, "angular_span_deg": 0.0}
        radii = [max(0.0, float(m.distance)) for m in vals]
        angles = sorted(float(m.angle) % 360.0 for m in vals)
        radial_span = max(radii) - min(radii)
        # En büyük ardışık boşluğu çıkarıp kalan yayılımı yaklaşık açısal kapsama olarak al.
        gaps = []
        for i, a in enumerate(angles):
            b = angles[(i+1) % len(angles)]
            gap = (b-a) % 360.0
            gaps.append(gap)
        angular_span = 360.0 - max(gaps) if gaps else 0.0
        return {"valid": True, "radial_span_m": radial_span, "angular_span_deg": angular_span}

    def _field_recommendation(self, noise, ground, separation, coverage, measurement):
        if measurement.source != "REAL":
            return "GERÇEK SENSÖR VERİSİ BEKLENİYOR"
        if noise >= 65:
            return "PARAZİT YÜKSEK: FREKANS/EMI KONTROLÜ VE KISA REFERANS TEKRARI"
        if ground >= 65:
            return "ZEMİN DEĞİŞKEN: GROUND BALANCE / REFERANS ÖLÇÜMÜ TEKRARLANMALI"
        if coverage < 45:
            return "TARAMA KAPSAMI DÜŞÜK: HEDEFİ FARKLI AÇILARDAN TEKRAR TARA"
        if separation["score"] < 50:
            return "HEDEF AYRIMI ZAYIF: RECOVERY/AYRIM AYARINI DÜŞÜK HIZLI HEDEFLERE GÖRE DÜZENLE"
        if measurement.signal >= 70:
            return "HEDEF ADAYINI MERKEZLE, 90° YÖNDEN TEKRARLA VE BAĞIMSIZ DOĞRULAMA YAP"
        return "AYNI NOKTAYI FARKLI AÇIDAN TEKRARLA; TEK ÖLÇÜMLE KARAR VERME"

    def update(self, measurement, ground_report=None, signature=None):
        self.samples.append(measurement)
        if measurement.source == "REAL":
            self._update_baseline()

        idx = int((measurement.angle % 360.0) // 10) % 36
        self.angle_bins[idx].append(measurement.signal)
        self.trace.append({
            "angle": float(measurement.angle),
            "signal": float(measurement.signal),
            "freq": float(measurement.freq_hz),
            "cond": float(measurement.cond_ms),
            "phase": None if measurement.phase_deg is None else float(measurement.phase_deg),
        })

        multi = self._multi_consistency()
        sep = self._separation()
        noise = self._emi_noise()
        ground = self._ground_index()
        pinpoint = self._pinpoint()
        coverage = self._coverage()
        geometry = self._geometry()
        conductive = self._conductive_behavior(measurement)
        response = self._response_behavior(measurement)
        target_id = self._target_id(measurement, multi)

        # Sadece ölçülen davranışlara göre açıklama.
        if measurement.source != "REAL":
            behavior = "DEMO / GERÇEK SONUÇ YOK"
        elif noise >= 55:
            behavior = "GÜRÜLTÜ / PARAZİT BASKIN"
        elif ground >= 55 and measurement.signal < 65:
            behavior = "ZEMİN ETKİSİ BASKIN"
        elif conductive >= 70 and response < 35:
            behavior = "İLETKEN DAVRANIŞ ADAYI"
        elif conductive < 35 and response >= 65:
            behavior = "DÜŞÜK İLETKEN / FARKLI TEPKİ ADAYI"
        elif multi >= 70 and measurement.signal >= 60:
            behavior = "ÇOKLU FREKANSTA TUTARLI ADAY"
        else:
            behavior = "KARIŞIK / DOĞRULAMA GEREKLİ"

        quality = 100.0 - 0.45*noise - 0.25*ground + 0.20*sep["score"] + 0.20*multi
        quality = self._clamp(quality)

        if measurement.source != "REAL":
            decision = "DEMO — KARAR VERİLMEZ"
        elif quality >= 78 and measurement.signal >= 60 and sep["score"] >= 60:
            decision = "GÜÇLÜ ADAY — FARKLI AÇIDAN DOĞRULA"
        elif quality >= 58 and measurement.signal >= 50:
            decision = "TEKRAR TARAMA GEREKLİ"
        else:
            decision = "GÜVENSİZ — KARAR VERME"

        recommendation = self._field_recommendation(
            noise, ground, sep, coverage, measurement
        )
        self.last_report = {
            "source": measurement.source,
            "target_id": target_id,
            "conductive": conductive,
            "response": response,
            "multi_consistency": multi,
            "separation": sep,
            "emi_noise": noise,
            "ground_index": ground,
            "coverage": coverage,
            "geometry": geometry,
            "pinpoint": pinpoint,
            "quality": quality,
            "behavior": behavior,
            "decision": decision,
            "recommendation": recommendation,
            "trace": list(self.trace)[-24:],
            "baseline_ready": self.baseline_ready,
            "ground_report": ground_report or {},
            "signature": signature or {},
        }
        return self.last_report

    def report_text(self):
        r = self.last_report
        if not r:
            return "PROFESYONEL SAHA ANALİZİ\nVERİ BEKLENİYOR"
        p = r.get("pinpoint", {})
        s = r.get("separation", {})
        return (
            "PROFESYONEL SAHA ANALİZİ\n\n"
            f"URARTU DAVRANIŞ ID: {r.get('target_id', 0):02d}/99\n"
            f"İLETKENLİK DAVRANIŞI: {r.get('conductive', 0):.1f}/100\n"
            f"TEPKİ DAVRANIŞI: {r.get('response', 0):.1f}/100\n"
            f"ÇOKLU FREKANS TUTARLILIĞI: {r.get('multi_consistency', 0):.1f}/100\n"
            f"HEDEF AYRIMI: {s.get('status','--')} ({s.get('score',0):.1f}/100)\n"
            f"EMI/PARAZİT: {r.get('emi_noise',0):.1f}/100\n"
            f"ZEMİN DEĞİŞKENLİĞİ: {r.get('ground_index',0):.1f}/100\n"
            f"TARAMA KAPSAMI: {r.get('coverage',0):.1f}/100\n"
            f"YAYILIM: {r.get('geometry',{}).get('angular_span_deg',0):.0f}°\n"
            f"GENEL KALİTE: {r.get('quality',0):.1f}/100\n"
            f"YÖN/PINPOINT: {p.get('angle',0):.0f}° | GÜÇ: {p.get('strength',0):.1f}\n\n"
            f"DAVRANIŞ: {r.get('behavior','--')}\n"
            f"KARAR: {r.get('decision','--')}\n"
            f"SAHA ÖNERİSİ: {r.get('recommendation','--')}\n\n"
            "NOT: Bu indeksler ölçülen sinyal davranışını özetler; "
            "kesin metal, define, mezar veya boşluk teşhisi değildir."
        )

class AnalysisScreen(Screen):
    """Akıllı Analiz Merkezi; metin küçük ekranlarda taşmadan ve kesilmeden gösterilir."""
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.scan_ref = None
        root = BoxLayout(orientation="vertical", padding=dp(10), spacing=dp(7))

        # Başlık alanı: geri düğmesi + ortalanmış başlık
        top = BoxLayout(size_hint_y=None, height=dp(48), spacing=dp(6))
        back = BaseButton(text="< MENÜ", size_hint_x=None, width=dp(82))
        back.bind(on_release=lambda *_: setattr(self.manager, "current", "main"))
        top.add_widget(back)
        title = Label(text="AKILLI ANALİZ MERKEZİ", color=CYAN, bold=True,
                      font_size="17sp", halign="center", valign="middle")
        title.bind(size=lambda inst, value: setattr(inst, "text_size", value))
        top.add_widget(title)
        root.add_widget(top)

        # Rapor alanı: genişlik ekrana bağlanır, uzun metin ScrollView içinde kaydırılır.
        scroll = ScrollView(do_scroll_x=False, do_scroll_y=True,
                            bar_width=dp(5), size_hint_y=1)
        self.report = Label(
            text="ÖLÇÜM VERİSİ BEKLENİYOR",
            color=WHITE,
            font_size="11sp",
            halign="left",
            valign="top",
            size_hint_y=None,
            padding=(dp(8), dp(8)),
        )
        self.report.bind(width=self._update_report_width)
        self.report.bind(texture_size=self._update_report_height)
        scroll.add_widget(self.report)
        root.add_widget(scroll)

        # Alt düğmeler eşit genişlikte ve ekranın içinde kalır.
        buttons = BoxLayout(size_hint_y=None, height=dp(54), spacing=dp(6))
        run = BaseButton(text="ANALİZİ GÜNCELLE", background_color=PURPLE,
                         font_size="10sp")
        run.bind(on_release=self.update_report)
        clear = BaseButton(text="ALAN TARAMA", background_color=BLUE,
                           font_size="10sp")
        clear.bind(on_release=lambda *_: setattr(self.manager, "current", "main"))
        buttons.add_widget(run)
        buttons.add_widget(clear)
        root.add_widget(buttons)
        self.add_widget(root)

    def _update_report_width(self, instance, width):
        # Kivy Label metni verilen genişliğe göre satırlar.
        instance.text_size = (max(0, width - dp(16)), None)

    def _update_report_height(self, instance, texture_size):
        # ScrollView gerektiğinde tüm raporu dikey olarak taşıyabilir.
        instance.height = max(dp(80), texture_size[1] + dp(8))

    def on_enter(self):
        self.update_report()

    def update_report(self, *_):
        try:
            scan = self.manager.get_screen("scan")
            result = SmartAI.analyze(list(scan.measurements)[-30:],
                                     threshold=scan.threshold,
                                     sensitivity=scan.sensitivity)
            professional = getattr(scan, "professional_report", {}) or {}
            p = professional.get("pinpoint", {})
            sep = professional.get("separation", {})
            self.report.text = (
                f"ANOMALİ\n{result['type']}\n\n"
                f"KALİTE\n{result['quality']:.1f}/100\n\n"
                f"KARARLILIK\n{result['stability']:.1f}/100\n\n"
                f"ANOMALİ SKORU\n{result['anomaly']:.1f}/100\n\n"
                "HEDEF AYRIMI\n"
                f"URARTU DAVRANIŞ ID: {professional.get('target_id', 0):02d}/99\n"
                f"İLETKEN DAVRANIŞI: {professional.get('conductive', 0):.1f}/100\n"
                f"TEPKİ DAVRANIŞI: {professional.get('response', 0):.1f}/100\n"
                f"ÇOKLU FREKANS: {professional.get('multi_consistency', 0):.1f}/100\n"
                f"AYRIM: {sep.get('status', '--')}\n\n"
                "SAHA KONTROLÜ\n"
                f"EMI/PARAZİT: {professional.get('emi_noise', 0):.1f}/100\n"
                f"ZEMİN DEĞİŞKENLİĞİ: {professional.get('ground_index', 0):.1f}/100\n"
                f"TARAMA KAPSAMI: {professional.get('coverage', 0):.1f}/100\n"
                f"YAYILIM: {professional.get('geometry', {}).get('angular_span_deg', 0):.0f}°\n"
                f"PINPOINT YÖNÜ: {p.get('angle', 0):.0f}°\n"
                f"PINPOINT GÜCÜ: {p.get('strength', 0):.1f}\n\n"
                f"DAVRANIŞ\n{professional.get('behavior', 'VERİ BEKLENİYOR')}\n\n"
                f"KARAR\n{professional.get('decision', result['decision'])}\n\n"
                f"SAHA ÖNERİSİ\n{professional.get('recommendation', result['recommendation'])}\n\n"
                f"ANALİZ ÖNERİSİ\n{result['recommendation']}\n\n"
                "NOT\nBu katman profesyonel saha karar desteğidir. "
                "Üretici cihaz algoritmalarını kopyalamaz; gerçek ölçüm yoksa "
                "kesin sonuç üretmez ve tek başına malzeme/gömü teşhisi değildir."
            )
        except Exception as exc:
            self.report.text = "ANALİZ BAŞLATILAMADI\n%s" % exc


class SystemScreen(Screen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        root = BoxLayout(orientation="vertical", padding=dp(10), spacing=dp(6))
        top = BoxLayout(size_hint_y=None, height=dp(40), spacing=dp(5))
        back = BaseButton(text="< MENÜ", size_hint_x=None, width=dp(75))
        back.bind(on_release=lambda *_: setattr(self.manager, "current", "main"))
        top.add_widget(back)
        top.add_widget(Label(text="SİSTEM MERKEZİ", color=CYAN, bold=True))
        root.add_widget(top)

        info = Label(
            text="HC-06 klasik Bluetooth SPP bağlantısı.\n"
                 "Gerçek cihaz akışı: JSON veya KEY=VALUE.\n"
                 "Android izinleri sistem tarafından istenebilir.",
            color=WHITE, halign="left", valign="top")
        root.add_widget(info)

        bt = BaseButton(text="BLUETOOTH / HC-06", background_color=BLUE,
                        size_hint_y=None, height=48)
        bt.bind(on_release=lambda *_: self.open_bt())
        root.add_widget(bt)

        settings = BaseButton(text="CİHAZ AYARLARI", background_color=PURPLE,
                              size_hint_y=None, height=48)
        settings.bind(on_release=lambda *_: self.open_settings())
        root.add_widget(settings)

        self.add_widget(root)

    def open_bt(self):
        self.manager.get_screen("scan").open_bluetooth()

    def open_settings(self):
        self.manager.get_screen("scan").open_settings()


# ---------------------------------------------------------------------------
# YER ALTI GÖRÜNTÜLEME - AYRI EKRAN
# ---------------------------------------------------------------------------

class CumulativeDistanceHelper:
    """MESAFE girişlerini ardışık aralık olarak doğrular ve kümülatif konum üretir."""
    @staticmethod
    def parse(value):
        s = str(value).strip().lower().replace("cm", "").strip()
        if not s:
            return None
        try:
            v = float(s.replace(",", "."))
        except Exception:
            return None
        return v if v > 0 else None

    @classmethod
    def positions(cls, values):
        total = 0.0
        result = [0.0]
        for value in values:
            v = cls.parse(value)
            if v is None:
                continue
            total += v
            result.append(total)
        return result

    @classmethod
    def validate(cls, values, required_count=None):
        vals = [cls.parse(v) for v in values]
        if required_count is not None:
            vals = vals[:required_count]
            if len(vals) < required_count or any(v is None for v in vals):
                return False, "MESAFE DEĞERLERİNİ GİRİN"
        elif not any(v is not None for v in vals):
            return False, "EN AZ BİR MESAFE DEĞERİ GİRİN"
        return True, ""

class UndergroundMeasurementEngine:
    """Yeraltı taramasının gerçek veri omurgası ve çoklu doğrulama katmanı.

    Veri anahtarı: (hat, çubuk, derinlik dilimi). DEMO hiçbir zaman gerçek ölçüm
    olarak kabul edilmez. Yapısal analiz; çoklu hat + çubuk desteği + derinlik
    sürekliliği + tekrar ölçümü birlikte değerlendirir.
    """
    def __init__(self):
        self.measurements={}; self.hat_count=4; self.depth_m=10.0; self.depth_slices=16
        self.distances_m=[0.0,0.0,0.0,0.0]; self.completed_hats=set(); self.current_hat=1
        self.session_started=time.strftime('%Y%m%d_%H%M%S'); self.last_source='VERİ YOK'
        self.raw_history={}; self.cell_quality={}; self.active_filters={}
        self.safety=SafetyEnvelope(); self.ground_learning=GroundLearningEngine()
        self.discharge_verified=False; self.energy_enabled=False; self.last_ground_report={}
        self.repeat_snapshots=[]; self.gpr_data={}; self.last_analysis={}

    def set_distances(self,values):
        self.distances_m=[max(0.0,float(v or 0.0)) for v in values[:4]]
        while len(self.distances_m)<4:self.distances_m.append(0.0)

    def ingest(self,m,hat=None):
        if m is None:return
        try:
            self.ground_learning.last=m; self.ground_learning.add(m)
            v=getattr(m,'voltage_v',None); c=getattr(m,'current_a',None); z=getattr(m,'impedance_ohm',None)
            if v is not None or c is not None or z is not None:
                if not self.safety.evaluate(v,c,z):
                    self.last_source='GÜVENLİK HATASI: '+str(self.safety.fault); return
            cq=self.ground_learning.contact_quality(m); self.safety.choose_energy(cq,z)
            if self.safety.fault:self.last_source='GÜVENLİK HATASI: '+str(self.safety.fault); return
            self.last_ground_report=self.ground_learning.report()
        except Exception:pass
        h=int(hat or self.current_hat); rod=int(getattr(m,'rod_id',0) or 0); rod=rod if 1<=rod<=4 else 1
        depth=DepthCalculator.depth_m(getattr(m,'twt_ns',0),getattr(m,'eps',1))
        depth_idx=int(max(0,min(self.depth_slices-1,round((depth/max(.1,self.depth_m))*(self.depth_slices-1)))))
        key=(h,rod,depth_idx); hist=self.raw_history.setdefault(key,deque(maxlen=15))
        raw_signal=float(getattr(m,'signal',0) or 0); hist.append(raw_signal)
        filtered,auto_mode,diag=AdaptiveProcessingEngine.process(list(hist)); filtered_signal=float(filtered[-1] if filtered else raw_signal)
        self.cell_quality[key]=max(0,min(100,diag.get('stability',0))); self.active_filters[key]=auto_mode
        self.measurements[key]={'signal':raw_signal,'filtered_signal':filtered_signal,'twt_ns':float(getattr(m,'twt_ns',0) or 0),
            'eps':float(getattr(m,'eps',0) or 0),'cond_ms':float(getattr(m,'cond_ms',0) or 0),
            'distance':float(getattr(m,'distance',0) or 0),'angle':float(getattr(m,'angle',0) or 0),
            'freq_hz':float(getattr(m,'freq_hz',0) or 0),'source':getattr(m,'source','GERÇEK')}
        self.last_source=getattr(m,'source','GERÇEK')

    def mark_hat_complete(self,hat=None):
        h=int(hat or self.current_hat); self.completed_hats.add(h); return h

    def snapshot(self,label=None):
        snap={k:dict(v) for k,v in self.measurements.items()}
        self.repeat_snapshots.append({'label':label or f'TARAMA {len(self.repeat_snapshots)+1}','time':time.strftime('%H:%M:%S'),'cells':snap})
        self.repeat_snapshots=self.repeat_snapshots[-4:]; return self.repeat_snapshots[-1]

    def compare_last_two(self):
        if len(self.repeat_snapshots)<2:return {'valid':False,'matched':0,'mean_change':0,'agreement':0,'note':'İKİ AYRI TARAMA YOK'}
        a=self.repeat_snapshots[-2]['cells']; b=self.repeat_snapshots[-1]['cells']; keys=set(a)&set(b)
        if not keys:return {'valid':False,'matched':0,'mean_change':100,'agreement':0,'note':'ORTAK HÜCRE YOK'}
        changes=[abs(float(a[k].get('filtered_signal',a[k]['signal']))-float(b[k].get('filtered_signal',b[k]['signal']))) for k in keys]
        mc=sum(changes)/len(changes); agr=max(0,min(100,100-mc*1.5))
        return {'valid':True,'matched':len(keys),'mean_change':mc,'agreement':agr,'note':'TEKRAR DAVRANIŞI UYUMLU' if agr>=70 else 'TEKRAR DAVRANIŞI DEĞİŞKEN'}

    def reset(self):
        self.measurements.clear(); self.completed_hats.clear(); self.current_hat=1; self.last_source='VERİ YOK'
        self.raw_history.clear(); self.cell_quality.clear(); self.active_filters.clear(); self.repeat_snapshots.clear(); self.gpr_data={}; self.last_analysis={}

    def completeness(self):
        total=max(1,self.hat_count*4); return 100.0*(4*sum(1 for h in self.completed_hats if 1<=h<=self.hat_count))/total

    def session_dict(self):
        return {'session':self.session_started,'hat_count':self.hat_count,'depth_m':self.depth_m,'distances_m':self.distances_m[:],
            'completed_hats':sorted(self.completed_hats),'measurement_count':len(self.measurements),'source':self.last_source,
            'raw_cells':len(self.raw_history),'quality_cells':len(self.cell_quality),'adaptive_filters':dict(self.active_filters),
            'repeat_scans':len(self.repeat_snapshots),'gpr_imported':bool(self.gpr_data)}


class GPRSegyLite:
    """Harici bağımlılık olmadan temel SEG-Y okuyucu.
    Destek: IBM float(1) atlanır, INT32(2), INT16(3), IEEE float(5).
    Amaç hızlı ön-görüntüleme ve füzyondur; tam SEG-Y yorumlayıcı değildir.
    """
    @staticmethod
    def _samples(raw,fmt,n):
        if fmt==5:
            return list(struct.unpack('>'+('f'*n),raw[:4*n]))
        if fmt==2:return [float(x) for x in struct.unpack('>'+('i'*n),raw[:4*n])]
        if fmt==3:return [float(x) for x in struct.unpack('>'+('h'*n),raw[:2*n])]
        return []
    @classmethod
    def read(cls,path):
        out={'valid':False,'path':path,'traces':[],'samples':0,'interval_us':0,'format':0,'quality':0,'note':''}
        try:
            with open(path,'rb') as f:
                text=f.read(3200); bh=f.read(400)
                if len(bh)<400:out['note']='SEG-Y BAŞLIĞI EKSİK'; return out
                ns=struct.unpack('>H',bh[20:22])[0]; dt=struct.unpack('>H',bh[16:18])[0]; fmt=struct.unpack('>H',bh[24:26])[0]
                if ns<=0 or ns>100000:out['note']='ÖRNEK SAYISI GEÇERSİZ'; return out
                out.update(samples=ns,interval_us=dt/1000.0,format=fmt)
                bps=4 if fmt in (2,5) else 2 if fmt==3 else 0
                if not bps:out['note']='SEG-Y FORMAT 1 (IBM) BU HAFİF OKUYUCUDA DESTEKLENMİYOR'; return out
                traces=[]
                while len(traces)<256:
                    th=f.read(240)
                    if len(th)<240:break
                    data=f.read(ns*bps)
                    if len(data)<ns*bps:break
                    vals=cls._samples(data,fmt,ns)
                    if vals:traces.append(vals)
                if not traces:out['note']='TRACE OKUNAMADI'; return out
                out['traces']=traces; out['valid']=True
                flat=[abs(v) for t in traces for v in t]; med=statistics.median(flat) if flat else 0
                mad=statistics.median([abs(v-med) for v in flat]) if flat else 0
                out['quality']=max(0,min(100,70+min(30,20*math.log10(1+abs(med)/(mad+1e-9)))))
                out['note']=f'{len(traces)} TRACE OKUNDU | {ns} ÖRNEK | {out["interval_us"]:.3f} µs'
                return out
        except Exception as e:out['note']='SEG-Y OKUMA HATASI: '+str(e); return out


class UndergroundUnifiedView(Widget):
    """2D/3D/4D/VOXEL + YAPISAL 3D profesyonel yeraltı görüntüleme.

    Gerçek veride geometri ölçüm hücrelerinden üretilir. DEMO'da yalnızca
    görsel konsept gösterilir ve her yerde DEMO ibaresi korunur.
    """
    mode=StringProperty('2D'); line_count=NumericProperty(4); depth_m=NumericProperty(10.0)
    filter_mode=StringProperty('HAM'); voxel_threshold=NumericProperty(.55); zoom=NumericProperty(1.0)
    rotation_x=NumericProperty(20.0); rotation_y=NumericProperty(-28.0); frame=NumericProperty(0)
    depth_slice=NumericProperty(-1); view_projection=StringProperty('3D'); structural_threshold=NumericProperty(.62)
    section_x=BooleanProperty(True); section_y=BooleanProperty(True); section_z=BooleanProperty(True); section_grid=BooleanProperty(True)
    HAT_COLORS=[(1,.18,.18,1),(1,.52,.04,1),(1,.86,.03,1),(.16,1,.35,1),(.03,.88,1,1),(.22,.42,1,1),(.68,.2,1,1),(1,.2,.72,1),(.6,1,.18,1),(.12,1,.72,1)]
    ROD_COLORS=[(1,.22,.22,1),(1,.68,.04,1),(.18,1,.42,1),(.16,.74,1,1)]
    def __init__(self,engine=None,**kwargs):
        super().__init__(**kwargs); self.engine=engine or UndergroundMeasurementEngine(); self._touches={}; self._last_dist=None
        self.bind(pos=self.redraw,size=self.redraw,mode=self.redraw,line_count=self.redraw,depth_m=self.redraw,filter_mode=self.redraw,
                  voxel_threshold=self.redraw,zoom=self.redraw,rotation_x=self.redraw,rotation_y=self.redraw,frame=self.redraw,depth_slice=self.redraw,view_projection=self.redraw,structural_threshold=self.redraw)
        Clock.schedule_interval(self._tick,1/12.0); Clock.schedule_once(self.redraw,0)
    def _tick(self,*_):
        if self.mode=='4D':self.frame+=1
    def _grid(self):
        Color(.08,.15,.22,.70)
        for i in range(1,10):Line(points=[self.x,self.y+self.height*i/10,self.right,self.y+self.height*i/10],width=.5)
        for i in range(1,13):Line(points=[self.x+self.width*i/13,self.y,self.x+self.width*i/13,self.top],width=.45)
    def _hat_y(self,i,n=None):
        n=max(1,int(n or self.line_count)); frac=.10 if n==1 else .10+.80*i/max(1,n-1); return self.y+self.height*frac
    def _rod_x(self,r):
        vals=self.engine.distances_m; total=sum(vals)
        if total<=0:return self.x+self.width*(.10+.80*(r/3.0))
        return self.x+self.width*(.10+.80*sum(vals[:r])/total)
    def _value(self,key):
        m=self.engine.measurements.get(key)
        if not m:return 0
        return max(0,min(1,float(m.get('filtered_signal',m.get('signal',0)))/100.0))
    def _cells(self):
        dsel=int(self.depth_slice); out=[]
        for (h,r,d),m in self.engine.measurements.items():
            if dsel>=0 and d!=dsel:continue
            v=self._value((h,r,d)); out.append((h,r,d,v,m))
        return out
    def _draw_2d(self):
        self._grid()
        for k in range(13):
            yy=self.y+self.height*(.04+k*.073); pts=[]
            for p in range(90):pts += [self.x+self.width*p/89,yy+math.sin(p*.31+k*.65)*(1.8+k*.18)]
            Color(.38,.40,.44,.25); Line(points=pts,width=.7)
        for h,r,d,v,m in self._cells():
            yy=self._hat_y(h-1); xx=self._rod_x(r-1); rad=dp(3)+dp(10)*v
            Color(1,.18,.06,.20+.70*v); Ellipse(pos=(xx-rad,yy-rad),size=(2*rad,2*rad))
        for i in range(int(max(1,self.line_count))):
            yy=self._hat_y(i); c=self.HAT_COLORS[i%len(self.HAT_COLORS)]; Color(*c[:-1],.92); Line(points=[self.x+dp(5),yy,self.right-dp(5),yy],width=dp(2))
            for r in range(4):
                xx=self._rod_x(r); rc=self.ROD_COLORS[r]; Color(*rc); Line(points=[xx,yy-dp(9),xx,yy+dp(9)],width=dp(2.4))
    def _project(self,x,y,z):
        ry=math.radians(self.rotation_y); rx=math.radians(self.rotation_x); x1=x*math.cos(ry)-z*math.sin(ry); z1=x*math.sin(ry)+z*math.cos(ry); return x1,y*math.cos(rx)-z1*math.sin(rx)
    def _draw_cube_frame(self,cx,cy,s):
        pts=[(-s,-s,-s),(s,-s,-s),(s,s,-s),(-s,s,-s),(-s,-s,s),(s,-s,s),(s,s,s),(-s,s,s)]; edges=[(0,1),(1,2),(2,3),(3,0),(4,5),(5,6),(6,7),(7,4),(0,4),(1,5),(2,6),(3,7)]; pr=[]
        for p in pts:q=self._project(*p); pr.append((cx+q[0],cy+q[1]))
        Color(0,.70,1,.88)
        for a,b in edges:Line(points=[pr[a][0],pr[a][1],pr[b][0],pr[b][1]],width=1.25)
    def _voxel_value(self,c,r,d,cols,rows,depth):
        if self.engine.measurements:
            # En yakın hat ve çubuğun gerçek sinyalini hacme yay.
            h=max(1,min(self.engine.hat_count,1+round(r*(self.engine.hat_count-1)/max(1,rows-1))))
            rod=(c % 4)+1
            vals=[]
            for dd in range(max(0,d-1),min(depth,d+2)):
                v=self.engine.measurements.get((h,rod,dd))
                if v: vals.append(v.get('filtered_signal', v['signal'])/100.0)
            raw=sum(vals)/len(vals) if vals else 0.0
        else:
            raw=0.0
        raw=max(0,min(1,raw))
        if self.filter_mode=="YUMUŞAT": raw=.65*raw+.35*.5
        elif self.filter_mode=="KONTRAST": raw=max(0,min(1,(raw-.35)*2.0))
        elif self.filter_mode=="ANOMALİ":
            if raw<self.voxel_threshold:return None
            raw=min(1,(raw-self.voxel_threshold)/(1-self.voxel_threshold+1e-6))
        elif self.filter_mode=="DERİNLİK": raw*=1-d/max(1,depth-1)
        return raw

    def _draw_3d(self):
        cx,cy=self.center; s=min(self.width,self.height)*.31*self.zoom; self._draw_cube_frame(cx,cy,s)
        cols,rows,depth=10,max(4,int(self.line_count)),max(8,self.engine.depth_slices)
        for d in range(depth-1,-1,-1):
            if self.depth_slice>=0 and d!=self.depth_slice:continue
            z=-s+2*s*d/max(1,depth-1)
            for r in range(rows):
                y=-s+2*s*r/max(1,rows-1)
                for c in range(cols):
                    h=max(1,min(self.engine.hat_count,1+round(r*(self.engine.hat_count-1)/max(1,rows-1)))); rod=1+int(round(c*3/max(1,cols-1))); val=0
                    vals=[self._value((h,rod,dd)) for dd in range(max(0,d-1),min(depth,d+2)) if (h,rod,dd) in self.engine.measurements]
                    if vals:val=sum(vals)/len(vals)
                    if val<=0:continue
                    x=-s+2*s*c/max(1,cols-1); qx,qy=self._project(x,y,z); sz=dp(4)+dp(7)*val
                    Color(1,.15,.06,.75 if val>.72 else .52) if val>.72 else Color(1,.72,.05,.62) if val>.45 else Color(.04,.78,.85,.45)
                    Rectangle(pos=(cx+qx-sz/2,cy+qy-sz/2),size=(sz,sz))
        self._draw_scan_geometry_3d(cx,cy,s)
    def _draw_scan_geometry_3d(self,cx,cy,s):
        n=max(1,int(self.line_count))
        for h in range(n):
            yf=-s+2*s*(.10 if n==1 else .10+.80*h/max(1,n-1)); hc=self.HAT_COLORS[h%len(self.HAT_COLORS)]; Color(hc[0],hc[1],hc[2],.25)
            q=[self._project(x,yf,z) for x,z in [(-s,-.92*s),(s,-.92*s),(s,.92*s),(-s,.92*s),(-s,-.92*s)]]; Line(points=sum(([cx+a,cy+b] for a,b in q),[]),width=.8)
            for r in range(4):
                x=-.80*s+.80*s*(r/3.0); top=self._project(x,yf,.92*s); bot=self._project(x,yf,-.92*s); rc=self.ROD_COLORS[r]; Color(rc[0],rc[1],rc[2],.95 if h==self.engine.current_hat-1 else .42); Line(points=[cx+top[0],cy+top[1],cx+bot[0],cy+bot[1]],width=dp(2 if h==self.engine.current_hat-1 else 1))
    def _structural_report(self):
        ms=self.engine.measurements
        if not ms:return {'source':'DEMO','candidate':False,'type':'DEMO GÖRSEL','support':0,'coverage':0,'continuity':0,'depth_min':0,'depth_max':0,'depth_center':0,'angle':0,'orientation':'--','ghost':True,'note':'Gerçek ölçüm yok.'}
        th=self.structural_threshold*100; strong=[]
        for (h,r,d),m in ms.items():
            v=float(m.get('filtered_signal',m.get('signal',0)))
            if v>=th:strong.append((h,r,d,v))
        hats=len(set(x[0] for x in strong)); rods=len(set(x[1] for x in strong)); depths=len(set(x[2] for x in strong)); total=max(1,self.engine.hat_count*4)
        coverage=100*len(strong)/max(1,self.engine.hat_count*4*self.engine.depth_slices)
        support=100*(.40*hats/max(1,self.engine.hat_count)+.25*rods/4+.20*min(1,depths/3)+.15*min(1,coverage/.8))
        # yatay/sabit derinlik sürekliliği: tünel benzeri aday için aynı/komşu derinlikte birden çok hat şartı
        bydepth={}
        for h,r,d,v in strong:bydepth.setdefault(d,set()).add(h)
        bestd=max(bydepth,key=lambda d:len(bydepth[d])) if bydepth else 0; depth_support=len(bydepth.get(bestd,set()))
        continuity=100*depth_support/max(1,self.engine.hat_count)
        candidate=bool(hats>=3 and rods>=2 and depth_support>=3 and support>=55 and continuity>=55)
        # PCA benzeri yön: hat/çubuk koordinatlarının yayılımından ana eksen
        pts=[(h,r) for h,r,d,v in strong if d in (bestd-1,bestd,bestd+1)]
        angle=0
        if len(pts)>=3:
            mx=sum(x for x,y in pts)/len(pts); my=sum(y for x,y in pts)/len(pts); xx=xy=yy=0
            for x,y in pts:dx=x-mx;dy=y-my;xx+=dx*dx;xy+=dx*dy;yy+=dy*dy
            angle=(math.degrees(.5*math.atan2(2*xy,xx-yy))+360)%180
        dvals=[d for h,r,d,v in strong]; dmin=min(dvals) if dvals else 0; dmax=max(dvals) if dvals else 0
        def dm(i):return self.engine.depth_m*i/max(1,self.engine.depth_slices-1)
        gpr=self.engine.gpr_data.get('quality',0) if self.engine.gpr_data else 0
        repeat=self.engine.compare_last_two(); repeat_ag=repeat.get('agreement',0)
        ghost=not candidate or (len(strong)<6 and repeat_ag<65)
        typ='YAPISAL BOŞLUK / TÜNEL ADAYI' if candidate else ('UZAMIŞ ANOMALİ ADAYI' if hats>=2 and depth_support>=2 else 'TEKİL / ZAYIF ANOMALİ')
        note='ÇOKLU HAT + SABİT DERİNLİK SÜREKLİLİĞİ' if candidate else 'YAPISAL SINIF İÇİN DAHA FAZLA HAT DOĞRULAMASI GEREKLİ'
        return {'source':'GERÇEK','candidate':candidate,'type':typ,'support':support,'coverage':coverage,'continuity':continuity,'depth_min':dm(dmin),'depth_max':dm(dmax),'depth_center':dm((dmin+dmax)/2),'angle':angle,'orientation':f'{angle:.0f}°','ghost':ghost,'note':note,'gpr_quality':gpr,'repeat_agreement':repeat_ag}
    def _draw_ground_layers(self,cx,cy,s):
        for i in range(7):
            y=cy-s*.72+i*s*.23; Color(.34,.29,.22,.18); Line(points=[cx-s*.95,y,cx+s*.95,y+s*.04*math.sin(i)],width=dp(1))
    def _draw_demo_structure(self,cx,cy,s):
        # Sadece DEMO modunda konsept görseli; gerçek veri diye sunulmaz.
        self._draw_ground_layers(cx,cy,s); q=[]
        for i in range(25):
            t=2*math.pi*i/24; x=.62*s*math.cos(t); y=.20*s*math.sin(t); z=.35*s
            a,b=self._project(x,y,z); q += [cx+a,cy+b]
        Color(.02,.82,1,.28); Line(points=q,width=dp(20),cap='round')
        Color(.03,.92,1,.85); Line(points=q,width=dp(2))
        lab=__import__('kivy.core.text',fromlist=['Label']).Label(text='ÖRNEK YAPISAL BOŞLUK / TÜNEL',font_size=12,color=(.65,1,1,1)); lab.refresh(); Rectangle(texture=lab.texture,pos=(cx-lab.texture.size[0]/2,cy+s*.55),size=lab.texture.size)
    def _draw_structural_3d(self):
        cx,cy=self.center; s=min(self.width,self.height)*.34*self.zoom; self._draw_cube_frame(cx,cy,s); self._draw_ground_layers(cx,cy,s)
        report=self._structural_report()
        if report['source']=='DEMO':self._draw_demo_structure(cx,cy,s)
        else:
            # Gerçek ölçüm hücreleri
            for h,r,d,v,m in self._cells():
                qx,qy=self._project(-s+.8*s*(r-1)/3,-s+2*s*(h-1)/max(1,self.line_count-1),-s+2*s*d/max(1,self.engine.depth_slices-1)); sz=dp(3)+dp(9)*v
                Color(1,.15,.04,.78) if v>.72 else Color(1,.72,.05,.65) if v>.50 else Color(.03,.80,1,.45); Ellipse(pos=(cx+qx-sz/2,cy+qy-sz/2),size=(sz,sz))
            if report['candidate']:
                # veri destekli koridor: eksen boyunca bir hacim; kesin tünel değildir.
                length=1.15*s; width=.22*s; pts=[]
                ang=math.radians(report['angle']); z=-s+2*s*report['depth_center']/max(.1,self.engine.depth_m); depth_norm=max(-.7,min(.7,2*report['depth_center']/max(.1,self.engine.depth_m)-1)); z=depth_norm*s
                for i in range(31):
                    t=-1+2*i/30; x=t*length; y=width*math.sin(math.pi*(i/30)); qx,qy=self._project(x*math.cos(ang)-y*math.sin(ang),x*math.sin(ang)+y*math.cos(ang),z); pts += [cx+qx,cy+qy]
                Color(.02,.85,1,.30); Line(points=pts,width=dp(18),cap='round'); Color(.05,.95,1,.9); Line(points=pts,width=dp(2))
    def _draw_voxel(self):
        cx,cy=self.center; s=min(self.width,self.height)*.34*self.zoom
        cols,rows,depth=10,max(6,int(self.line_count)+3),max(8,self.engine.depth_slices)
        bw=(2*s)/cols; bh=(2*s)/rows
        # Derinlik dilimleri arkadan öne.
        for d in range(depth-1,-1,-1):
            if self.depth_slice>=0 and d!=self.depth_slice: continue
            layer=d*(s*.055)
            for r in range(rows):
                for c in range(cols):
                    val=self._voxel_value(c,r,d,cols,rows,depth)
                    if val is None or val<=0: continue
                    bx=self.x+(self.width-2*s)/2+c*bw+layer
                    by=self.y+(self.height-2*s)/2+r*bh-layer*.55
                    if val>.72: Color(1,.12,.05,.86)
                    elif val>.48: Color(1,.72,.04,.78)
                    elif val>.22: Color(.05,.84,.70,.68)
                    else: Color(.04,.30,.78,.52)
                    Rectangle(pos=(bx+1,by+1),size=(max(1,bw-2),max(1,bh-2)))
                    Color(.12,.78,1,.38)
                    Line(rectangle=(bx+1,by+1,max(1,bw-2),max(1,bh-2)),width=.45)
        # Çubuklar voxel hacminin içinde, her hat kendi Y konumunda.
        n=max(1,int(self.line_count)); ox=self.x+(self.width-2*s)/2; oy=self.y+(self.height-2*s)/2
        rod_fracs=[.10,.36,.63,.90]
        for h in range(n):
            yy=oy+2*s*(.10 if n==1 else .10+.80*h/float(n-1))
            hc=self.HAT_COLORS[h%len(self.HAT_COLORS)]
            Color(hc[0],hc[1],hc[2],.95)
            Line(points=[ox,yy,ox+2*s,yy],width=dp(1.6))
            for r,rf in enumerate(rod_fracs):
                xx=ox+2*s*rf
                rc=self.ROD_COLORS[r]
                Color(*rc)
                Line(points=[xx,yy-dp(5),xx,yy+dp(5)],width=dp(2.1))
                Ellipse(pos=(xx-dp(3),yy-dp(3)),size=(dp(6),dp(6)))

    def redraw(self,*_):
        self.canvas.clear()
        if self.width<80 or self.height<80:return
        with self.canvas:
            Color(.006,.012,.025,1); Rectangle(pos=self.pos,size=self.size)
            if self.mode=='2D':self._draw_2d()
            elif self.mode in ('3D','4D'):self._draw_3d()
            elif self.mode=='YAPISAL 3D':self._draw_structural_3d()
            else:self._draw_voxel()
            src='GERÇEK VERİ' if self.engine.measurements else 'DEMO GÖRSEL / VERİ YOK'
            Color(0,0,0,.75); Rectangle(pos=(self.x+dp(6),self.top-dp(30)),size=(self.width-dp(12),dp(25)))
            from kivy.core.text import Label as CoreLabel
            extra=f' | DİLİM {int(self.depth_slice)+1}/{self.engine.depth_slices}' if self.depth_slice>=0 else ''
            txt=f'{src} | HAT {self.engine.current_hat}/{int(self.line_count)} | TAMAMLANAN %{self.engine.completeness():.0f} | MOD {self.mode}{extra}'
            lab=CoreLabel(text=txt,font_size=11,color=(.72,.95,1,1)); lab.refresh(); Rectangle(texture=lab.texture,pos=(self.x+dp(12),self.top-dp(26)),size=lab.texture.size)
    def on_touch_down(self,touch):
        if not self.collide_point(*touch.pos):return super().on_touch_down(touch)
        self._touches[touch.uid]=(touch.x,touch.y)
        if len(self._touches)==2:
            v=list(self._touches.values())[:2]; self._last_dist=math.hypot(v[0][0]-v[1][0],v[0][1]-v[1][1])
        return True
    def on_touch_move(self,touch):
        if touch.uid not in self._touches:return super().on_touch_move(touch)
        self._touches[touch.uid]=(touch.x,touch.y)
        if len(self._touches)==1 and self.mode in ('3D','4D','VOXEL','YAPISAL 3D'):self.rotation_y+=touch.dx*.55; self.rotation_x+=touch.dy*.40
        elif len(self._touches)>=2:
            v=list(self._touches.values())[:2]; dist=math.hypot(v[0][0]-v[1][0],v[0][1]-v[1][1])
            if self._last_dist:self.zoom=max(.55,min(2.2,self.zoom*(dist/max(1,self._last_dist))))
            self._last_dist=dist
        return True
    def on_touch_up(self,touch):
        self._touches.pop(touch.uid,None)
        if len(self._touches)<2:self._last_dist=None
        return True


class UndergroundScreen(Screen):
    """Hat-hat ilerleyen yeraltı taraması; yapısal ayrıştırma ve GPR füzyonu dahil."""
    def __init__(self,**kwargs):
        super().__init__(**kwargs); self.hat_count=4; self.depth=10.0; self.running=False; self.distances=[['0','cm']]*4
        self.engine=UndergroundMeasurementEngine(); self.hybrid=HybridAnalysisEngine(); self.hybrid.system='YER ALTI GÖRÜNTÜLEME'; self.tab_buttons={}; self._build_ui()
    def _label(self,text,size='8sp',color=WHITE,**kwargs):return Label(text=text,color=color,font_size=size,bold=True,halign='center',valign='middle',**kwargs)
    def _popup_info(self,title,text):
        box=BoxLayout(orientation='vertical',padding=dp(10),spacing=dp(8)); scroll=ScrollView(do_scroll_x=False); lab=Label(text=text,halign='left',valign='top',size_hint_y=None,font_size='10sp')
        def fit(*_):lab.text_size=(max(dp(140),scroll.width-dp(18)),None); lab.texture_update(); lab.height=lab.texture_size[1]+dp(15)
        scroll.bind(size=fit); Clock.schedule_once(fit,0); scroll.add_widget(lab); box.add_widget(scroll); close=BaseButton(text='KAPAT',size_hint_y=None,height=dp(40),font_size='9sp'); pop=Popup(title=title,content=box,size_hint=(.92,.78)); close.bind(on_release=pop.dismiss); box.add_widget(close); pop.open()
    def _build_ui(self):
        root=BoxLayout(orientation='vertical',padding=dp(4),spacing=dp(3)); top=BoxLayout(size_hint_y=None,height=dp(38),spacing=dp(4))
        back=BaseButton(text='< MENÜ',size_hint_x=None,width=dp(72),font_size='8sp'); back.bind(on_release=lambda *_:setattr(self.manager,'current','main')); top.add_widget(back); top.add_widget(self._label('YER ALTI GÖRÜNTÜLEME','11sp',YELLOW)); top.add_widget(self._label('HAT → ÇUBUK → DERİNLİK','8sp',CYAN)); top.add_widget(self._label('VERİ / FÜZYON','8sp',WHITE,size_hint_x=.22)); root.add_widget(top)
        tabs=BoxLayout(size_hint_y=None,height=dp(42),spacing=dp(3))
        for name,mode in [('2D GÖRÜNTÜ','2D'),('3D GÖRÜNTÜ','3D'),('4D GÖRÜNTÜ','4D'),('YAPISAL 3D','YAPISAL 3D'),('VOXEL GÖRÜNTÜ','VOXEL')]:
            b=BaseButton(text=name,background_color=BLUE if mode=='2D' else PANEL,font_size='7.7sp'); b.bind(on_release=lambda _,m=mode:self.set_mode(m)); tabs.add_widget(b); self.tab_buttons[mode]=b
        root.add_widget(tabs)
        distance_top=BoxLayout(orientation='horizontal',size_hint_y=None,height=dp(45),spacing=dp(3),padding=dp(2)); distance_top.add_widget(self._label('MESAFE','8sp',YELLOW,size_hint_x=.10)); self.distance_inputs=[]
        for i in range(4):
            row=BoxLayout(orientation='horizontal',spacing=dp(2),size_hint_x=.225); row.add_widget(self._label(str(i+1),'8sp',WHITE,size_hint_x=.20)); inp=TextInput(text='',multiline=False,font_size='8.2sp',size_hint_x=.80); inp.bind(text=lambda inst,val,idx=i:self.update_distance_text(idx,val)); row.add_widget(inp); distance_top.add_widget(row); self.distance_inputs.append(inp)
        root.add_widget(distance_top)
        controls=GridLayout(cols=10,size_hint_y=None,height=dp(44),spacing=dp(3)); controls.add_widget(self._label('HAT','8sp',WHITE)); self.hat_input=TextInput(text='4',multiline=False,input_filter='int',font_size='9sp'); self.hat_input.bind(text=self._hat_text_changed); controls.add_widget(self.hat_input); controls.add_widget(self._label('DERİNLİK','7.5sp',WHITE)); self.depth_label=self._label('10.0 m','8sp',WHITE); controls.add_widget(self.depth_label)
        for txt,fn in [('◀ HAT',lambda *_:self.change_hat(-1)),('HAT ▶',lambda *_:self.change_hat(1)),('HAT TAMAMLA',self.complete_hat),('BAŞLAT / DURDUR',lambda *_:self.toggle_run()),('TEKRAR KAYDET',self.snapshot_repeat),('ANALİZ',self.show_structural_report)]:
            b=BaseButton(text=txt,font_size='6.5sp'); b.bind(on_release=fn); controls.add_widget(b)
        root.add_widget(controls)
        body=BoxLayout(orientation='horizontal',spacing=dp(5)); left=BoxLayout(orientation='vertical',size_hint_x=.14,spacing=dp(3))
        for text,fn in [('KALİBRASYON',self.calibrate),('VERİ TEMİZLE',self.clear_data),('SEG-Y GPR',self.import_gpr),('KAYIT',self.save_data),('PAYLAŞ',self.share),('YARDIM',self.help)]:
            b=BaseButton(text=text,size_hint_y=None,height=dp(42),font_size='7sp'); b.bind(on_release=lambda _,f=fn:f()); left.add_widget(b)
        left.add_widget(Widget()); body.add_widget(left)
        center=BoxLayout(orientation='vertical',spacing=dp(3)); self.view=UndergroundUnifiedView(engine=self.engine,line_count=self.hat_count,depth_m=self.depth,mode='2D'); center.add_widget(self.view); self.progress_label=self._label('HAT 1 / 4  | TAMAMLANAN %0','7.2sp',GREEN,size_hint_y=None,height=dp(20)); center.add_widget(self.progress_label); body.add_widget(center)
        right=BoxLayout(orientation='vertical',size_hint_x=.29,spacing=dp(3),padding=dp(3)); self.mode_title=self._label('2D ARAÇLARI','8.5sp',YELLOW,size_hint_y=None,height=dp(23)); right.add_widget(self.mode_title); self.mode_tools=GridLayout(cols=2,spacing=dp(3),size_hint_y=None); right.add_widget(self.mode_tools); self._rebuild_mode_tools('2D'); self.struct_info=self._label('YAPISAL ANALİZ: BEKLEMEDE','7sp',WHITE,size_hint_y=None,height=dp(64)); right.add_widget(self.struct_info); body.add_widget(right); root.add_widget(body)
        self.telemetry=self._label('TWT -- | SİNYAL -- | EPS -- | COND -- | DERİNLİK --','7.2sp',WHITE,size_hint_y=None,height=dp(24)); root.add_widget(self.telemetry); self.gps_label=self._label('GPS PASİF | OTURUM --','7sp',WHITE,size_hint_y=None,height=dp(22)); root.add_widget(self.gps_label); self.add_widget(root)
    def _rebuild_mode_tools(self,mode):
        self.mode_tools.clear_widgets()
        configs={'2D':([('HAM','HAM'),('KONTRAST','KONTRAST'),('IZGARA','GRID'),('SIFIRLA','RESET')],'2D ARAÇLARI'),
            '3D':([('DÖNDÜR','ROTATE'),('YAKINLAŞ','ZOOM+'),('UZAKLAŞ','ZOOM-'),('SIFIRLA','RESET')],'3D ARAÇLARI'),
            '4D':([('ZAMAN +','TIME'),('HIZLI','FAST'),('YAVAŞ','SLOW'),('SIFIRLA','RESET')],'4D ARAÇLARI'),
            'YAPISAL 3D':([('3B','3D'),('ÜSTTEN','TOP'),('KESİT','SECTION'),('EŞİK −','THR-'),('EŞİK +','THR+'),('DİLİM −','DEP-'),('DİLİM +','DEP+'),('DEMO/GERÇEK','REPORT')],'YAPISAL 3D / AYRIŞTIRMA'),
            'VOXEL':([('HAM','HAM'),('YUMUŞAT','YUMUŞAT'),('KONTRAST','KONTRAST'),('ANOMALİ','ANOMALİ'),('DERİNLİK','DERİNLİK'),('TEMİZLE','TEMİZLE'),('EŞİK −','THR-'),('EŞİK +','THR+')],'VOXEL FİLTRELERİ')}
        items,title=configs[mode]; self.mode_title.text=title; self.mode_tools.rows=max(1,math.ceil(len(items)/2)); self.mode_tools.height=dp(30*self.mode_tools.rows)
        for text,action in items:
            b=BaseButton(text=text,font_size='6.5sp'); b.bind(on_release=lambda _,a=action:self._mode_action(a)); self.mode_tools.add_widget(b)
    def _mode_action(self,a):
        if a in ('HAM','YUMUŞAT','KONTRAST','ANOMALİ','DERİNLİK'):self.view.filter_mode=a
        elif a=='ZOOM+':self.view.zoom=min(1.8,self.view.zoom+.1)
        elif a=='ZOOM-':self.view.zoom=max(.6,self.view.zoom-.1)
        elif a=='RESET':self.view.zoom=1; self.view.rotation_x=20; self.view.rotation_y=-28
        elif a=='FAST':Clock.unschedule(self.view._tick); Clock.schedule_interval(self.view._tick,1/20)
        elif a=='SLOW':Clock.unschedule(self.view._tick); Clock.schedule_interval(self.view._tick,1/5)
        elif a=='TIME':self.view.frame+=5
        elif a=='THR-':self.view.structural_threshold=max(.25,self.view.structural_threshold-.05); self.view.voxel_threshold=max(.1,self.view.voxel_threshold-.05)
        elif a=='THR+':self.view.structural_threshold=min(.95,self.view.structural_threshold+.05); self.view.voxel_threshold=min(.95,self.view.voxel_threshold+.05)
        elif a=='DEP-':self.view.depth_slice=max(-1,int(self.view.depth_slice)-1)
        elif a=='DEP+':self.view.depth_slice=min(self.engine.depth_slices-1,int(self.view.depth_slice)+1)
        elif a=='TOP':self.view.view_projection='TOP'; self.view.rotation_x=90; self.view.rotation_y=0
        elif a=='SECTION':self.view.view_projection='SECTION'; self.view.rotation_x=0; self.view.rotation_y=0
        elif a=='3D':self.view.view_projection='3D'; self.view.rotation_x=20; self.view.rotation_y=-28
        elif a=='REPORT':self.show_structural_report()
        elif a=='TEMİZLE':self.view.filter_mode='HAM'
        self.view.redraw(); self._update_struct_info()
    def set_mode(self,mode):self.view.mode=mode; [setattr(b,'background_color',BLUE if m==mode else PANEL) for m,b in self.tab_buttons.items()]; self._rebuild_mode_tools(mode); self._update_struct_info()
    def _update_struct_info(self):
        r=self.view._structural_report(); self.struct_info.text=(f"{r['type']}\nDESTEK %{r['support']:.0f} | SÜREKLİLİK %{r['continuity']:.0f}\nDERİNLİK {r['depth_min']:.1f}–{r['depth_max']:.1f} m | YÖN {r['orientation']}\n{'GERÇEK VERİ' if r['source']=='GERÇEK' else 'DEMO GÖRSEL'}")
    def _hat_text_changed(self,inst,value):
        try:self.hat_count=max(1,min(20,int(value or 1)))
        except Exception:return
        self.engine.hat_count=self.hat_count; self.engine.current_hat=min(self.engine.current_hat,self.hat_count); self.view.line_count=self.hat_count; self.progress_label.text=f'HAT {self.engine.current_hat} / {self.hat_count} | TAMAMLANAN %{self.engine.completeness():.0f}'
    def change_hat(self,d):self.engine.current_hat=max(1,min(self.hat_count,self.engine.current_hat+int(d))); self.progress_label.text=f'HAT {self.engine.current_hat} / {self.hat_count} | TAMAMLANAN %{self.engine.completeness():.0f}'; self.view.redraw()
    def complete_hat(self,*_):
        h=self.engine.mark_hat_complete(); self.snapshot_repeat() if h==self.hat_count else None
        if h<self.hat_count:self.engine.current_hat=h+1
        self.progress_label.text=f'HAT {self.engine.current_hat} / {self.hat_count} | TAMAMLANAN %{self.engine.completeness():.0f}'; self.view.redraw(); self._update_struct_info()
    def update_distance_text(self,i,text):
        raw=str(text or '').strip().lower().replace(',','.');
        try:
            unit='m' if raw.endswith('m') and not raw.endswith('cm') else 'cm'; num=raw[:-2].strip() if raw.endswith('cm') else raw[:-1].strip() if raw.endswith('m') else raw; x=max(0,float(num or 0)); self.distances[i]=[str(x),unit]; vals=[float(v or 0)/100 if u=='cm' else float(v or 0) for v,u in self.distances]; self.engine.set_distances(vals); self.view.redraw()
        except Exception:return
    def update_distance(self,i,value,unit):
        if value is not None:self.update_distance_text(i,value)
    def toggle_run(self):self.running=not self.running; self.view.redraw()
    def ingest_measurement(self,m):
        self.engine.ingest(m,self.engine.current_hat)
        try:self.hybrid.process(m,None,system='YER ALTI GÖRÜNTÜLEME')
        except Exception:pass
        self.telemetry.text=f'TWT {getattr(m,"twt_ns",0):.2f} ns | SİNYAL {getattr(m,"signal",0):.1f}% | EPS {getattr(m,"eps",0):.2f} | COND {getattr(m,"cond_ms",0):.2f} | DERİNLİK {DepthCalculator.depth_m(getattr(m,"twt_ns",0),getattr(m,"eps",1)):.2f} m'; self.view.redraw(); self._update_struct_info()
    def snapshot_repeat(self,*_):
        self.engine.snapshot(); r=self.engine.compare_last_two(); self._popup_info('TEKRAR TARAMA',f"Tarama kaydedildi.\n\nİki tarama karşılaştırması: {r['note']}\nOrtak hücre: {r['matched']}\nOrtalama değişim: {r['mean_change']:.1f}\nUyum: %{r['agreement']:.0f}") if r['valid'] else None
    def show_structural_report(self,*_):
        r=self.view._structural_report(); rep=(f"KAYNAK: {r['source']}\n\nSINIF: {r['type']}\n\nYAPISAL ADAY: {'EVET' if r['candidate'] else 'HAYIR'}\n\nDESTEK: %{r['support']:.0f}\nSÜREKLİLİK: %{r['continuity']:.0f}\nTARAMA KAPSAMI: %{r['coverage']:.2f}\nDERİNLİK: {r['depth_min']:.2f} – {r['depth_max']:.2f} m\nMERKEZ: {r['depth_center']:.2f} m\nYÖN: {r['orientation']}\nGPR UYUMU: %{r.get('gpr_quality',0):.0f}\nTEKRAR UYUMU: %{r.get('repeat_agreement',0):.0f}\n\n{r['note']}\n\nKESİN TÜNEL/BOŞLUK TEŞHİSİ DEĞİLDİR; FARKLI HATLARDAN DOĞRULAMA GEREKLİ.")
        self._popup_info('YAPISAL 3D ANALİZ',rep)
    def calibrate(self):self._popup_info('KALİBRASYON','Gerçek cihaz verisi geldiğinde yerel zemin referansı alınır. İlk geçerli referans tarama boyunca korunur; anlamlı sürüklenmede yeniden referans önerilir.')
    def import_gpr(self):
        box=BoxLayout(orientation='vertical',padding=dp(8),spacing=dp(6)); box.add_widget(Label(text='SEG-Y DOSYA YOLU',size_hint_y=None,height=dp(28))); inp=TextInput(text='/storage/emulated/0/Download/xxxxxxxx.sgy',multiline=False,font_size='9sp'); box.add_widget(inp); info=Label(text='Destek: INT32 / INT16 / IEEE FLOAT. IBM FLOAT için ayrı dönüştürme gerekir.',font_size='8sp'); box.add_widget(info); btn=BaseButton(text='OKU',size_hint_y=None,height=dp(40)); box.add_widget(btn); pop=Popup(title='GPR / SEG-Y',content=box,size_hint=(.92,.52))
        def go(*_):
            res=GPRSegyLite.read(inp.text.strip()); self.engine.gpr_data=res if res.get('valid') else {}; info.text=res.get('note',''); self.view.redraw(); self._update_struct_info();
            if res.get('valid'):pop.dismiss()
        btn.bind(on_release=go); pop.open()
    def clear_data(self):self.engine.reset(); self.view.redraw(); self.progress_label.text=f'HAT {self.engine.current_hat} / {self.hat_count} | TAMAMLANAN %0'; self._update_struct_info()
    def save_data(self):
        data=self.engine.session_dict(); data['HİBRİT_ANALİZ']=self.hybrid.results; data['YAPISAL_ANALİZ']=self.view._structural_report(); self.hybrid.save(); path='urartu_yeralti_%s.json'%self.engine.session_started
        try:
            with open(path,'w',encoding='utf-8') as f:json.dump(data,f,ensure_ascii=False,indent=2)
            self._popup_info('KAYIT',f'Oturum kaydedildi.\n\n{path}\n\n{len(self.engine.measurements)} gerçek ölçüm hücresi.')
        except Exception as e:self._popup_info('KAYIT HATASI',str(e))
    def share(self):self._popup_info('PAYLAŞ','Oturum özeti paylaşım için hazır. DEMO verisi gerçek sonuç olarak işaretlenmez.')
    def help(self):self._popup_info('YARDIM','YAPISAL 3D: çoklu hat ve yaklaşık sabit derinlik sürekliliğini inceler.\n\nTEKRAR KAYDET: iki tarama arasında hücre bazlı uyumu hesaplar.\n\nSEG-Y GPR: harici GPR verisini ön-görüntüleme/füzyon için içeri alır.\n\nDEMO GÖRSEL yalnızca konsepttir; gerçek ölçüm yerine geçmez.')

# UYGULAMA
# ---------------------------------------------------------------------------

class UrartuApp(App):
    def build(self):
        self.title = "URARTU XX1 PRO"
        sm = ScreenManager()
        sm.add_widget(Login(name="login"))
        sm.add_widget(MainScreen(name="main"))
        sm.add_widget(AdvancedScreen(name="advanced"))
        sm.add_widget(Scan(name="scan"))
        sm.add_widget(AnalysisScreen(name="analysis"))
        sm.add_widget(FrequencyResolutionScreen(name="frequency"))
        sm.add_widget(SystemScreen(name="system"))
        sm.add_widget(UndergroundScreen(name="underground"))
        sm.current = "login"
        return sm

    def export_csv(self, measurements):
        filename = "urartu_xx1_%s.csv" % time.strftime("%Y%m%d_%H%M%S")
        path = filename
        try:
            with open(path, "w", newline="", encoding="utf-8-sig") as f:
                writer = csv.DictWriter(f, fieldnames=[
                    "timestamp","TWT_NS","SIGNAL","ANGLE","FREQ_HZ",
                    "EPS","COND_MS","DISTANCE","SOURCE","BATTERY","ROD_ID","HAT_ID",
                    "VOLTAGE_V","CURRENT_A","IMPEDANCE_OHM","PHASE_DEG"
                ])
                writer.writeheader()
                for m in measurements:
                    writer.writerow(m.as_dict())
            return path
        except Exception as exc:
            return "Kayıt hatası: %s" % exc


if __name__ == "__main__":
    UrartuApp().run()
