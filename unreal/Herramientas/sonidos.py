"""Sonidos propios sintetizados (sin recursos externos):  python sonidos.py   -> ../Fuentes/Sonidos/*.wav"""
import numpy as np, wave, os
S = 44100; D = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "Fuentes", "Sonidos"); os.makedirs(D, exist_ok=True); R = np.random.default_rng(7); t = lambda d: np.arange(int(S*d))/S
def pb(x, f):                               # paso bajo por FFT
    X = np.fft.rfft(x); F = np.fft.rfftfreq(len(x), 1/S); return np.fft.irfft(X/(1+(F/f)**2), len(x))
def guarda(n, x, v=.9):
    x = x/np.abs(x).max()*v; x[-400:] *= np.linspace(1, 0, 400)
    with wave.open(os.path.join(D, n+".wav"), "wb") as w: w.setnchannels(1); w.setsampwidth(2); w.setframerate(S); w.writeframes((x*32767).astype("<i2").tobytes())
r = lambda T: R.normal(size=len(T))
def clic(T, t0, f, d=.012, v=1): u = np.clip(T-t0, 0, None); return v*(T >= t0)*np.exp(-u/d)*(np.sin(2*np.pi*f*u)+.6*r(T))
T = t(.55); guarda("disparo", np.tanh(3*(r(T)*np.exp(-T/.018)+1.2*pb(r(T), 900)*np.exp(-T/.07)*4+1.4*np.sin(2*np.pi*(70*T+60*.03*(1-np.exp(-T/.03))))*np.exp(-T/.06)))+.25*pb(r(T), 1500)*np.exp(-T/.18))
T = t(2.6); guarda("explosion", np.tanh(2.5*(pb(r(T), 260)*np.exp(-T/.55)*9+r(T)*np.exp(-T/.03)+1.5*np.sin(2*np.pi*(38*T+70*.05*(1-np.exp(-T/.05))))*np.exp(-T/.35))), .95)
T = t(2.4); guarda("recarga", clic(T, .40, 1900)+clic(T, .44, 900, .02, .6)+clic(T, 1.42, 1500, .02, 1.2)+clic(T, 1.46, 700, .025, .8)+clic(T, 1.86, 2300, .02, .8)+clic(T, 2.02, 1300, .02, 1.3), .6)
T = t(.12); guarda("vacio", clic(T, .004, 2600, .008), .4)
T = t(.16); guarda("impacto", pb(r(T), 700)*np.exp(-T/.03)*3+np.sin(2*np.pi*170*T)*np.exp(-T/.04), .7)
