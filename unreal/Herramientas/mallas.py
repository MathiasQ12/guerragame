"""Genera rocas, montanas y coche en Fuentes/Mallas/*.obj (python normal con numpy)."""
import numpy as np, os
D = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "Fuentes", "Mallas"); G = np.random.default_rng(5)
class Ruido:
    def __init__(s, n=64): s.t = G.random((n, n, n)); s.n = n
    def __call__(s, p):
        i = np.floor(p).astype(int); f = p-i; f = f*f*(3-2*f); r = 0
        for a in (0, 1):
            for b in (0, 1):
                for c in (0, 1): r = r+s.t[(i[..., 0]+a) % s.n, (i[..., 1]+b) % s.n, (i[..., 2]+c) % s.n]*np.where(a, f[..., 0], 1-f[..., 0])*np.where(b, f[..., 1], 1-f[..., 1])*np.where(c, f[..., 2], 1-f[..., 2])
        return r*2-1
R = Ruido()
def fbm(p, o=5): return sum(R(p*2**k+k*7.3)*.5**k for k in range(o))
def riscos(p, o=6): return sum((1-np.abs(R(p*2**k+k*3.1)))**2*.5**k for k in range(o))
def guarda(n, V, F):
    if not n.startswith("Mon") and np.einsum("ij,ij->i", V[F[:, 0]], np.cross(V[F[:, 1]], V[F[:, 2]])).sum() < 0: F = F[:, ::-1]      # caras hacia fuera
    a, b, c = V[F[:, 0]], V[F[:, 1]], V[F[:, 2]]; fn = np.cross(b-a, c-a); N = np.zeros_like(V); [np.add.at(N, F[:, i], fn) for i in range(3)]; N /= np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-9)
    with open(os.path.join(D, n+".obj"), "w") as f:      # Unreal invierte Y al importar
        f.write("o %s\n" % n); [f.write("v %.3f %.3f %.3f\n" % (x, -y, z)) for x, y, z in V]; f.write("vt 0 0\nvt 1 0\nvt 0 1\n"); [f.write("vn %.4f %.4f %.4f\n" % (x, -y, z)) for x, y, z in N]; [f.write("f %d/1/%d %d/2/%d %d/3/%d\n" % (i, i, k, k, j, j)) for i, j, k in F+1]
    print(n, len(V), len(F), V.min(0).round(), V.max(0).round())
def rejilla(nx, ny): i = np.arange((nx-1)*(ny-1)); x, y = i % (nx-1), i//(nx-1); a = y*nx+x; return np.concatenate([np.stack([a, a+1, a+nx+1], 1), np.stack([a, a+nx+1, a+nx], 1)])
def esfera(n):
    V, F = [], []; u = np.linspace(-1, 1, n); X, Y = np.meshgrid(u, u)
    for e in range(3):
        for s in (1, -1):
            p = np.zeros((n*n, 3)); p[:, e] = s; p[:, (e+1) % 3] = np.tan(X.ravel()*np.pi/4); p[:, (e+2) % 3] = np.tan(Y.ravel()*np.pi/4); f = rejilla(n, n); F.append((f if s > 0 else f[:, ::-1])+len(V)*n*n); V.append(p)
    V = np.concatenate(V); V /= np.linalg.norm(V, axis=1, keepdims=True); F = np.concatenate(F); _, i, j = np.unique(V.round(5), axis=0, return_index=True, return_inverse=True); return V[i], j.ravel()[F]
for k in range(3):
    V, F = esfera(26); d = 1+.42*fbm(V*1.5+k*11, 5); c = np.array([G.normal(size=3) for _ in range(9)]); c /= np.linalg.norm(c, axis=1, keepdims=True); P = V*d[:, None]
    for q in c: s = P@q-.78; P = P-np.maximum(s, 0)[:, None]*q*.85      # caras planas, como piedra partida
    guarda("Roca%d" % (k+1), P*50, F)
for k in range(3):      # montana: base de 200 cm de lado, se escala en el mapa
    n = 120; x, y = np.meshgrid(np.linspace(-1, 1, n), np.linspace(-1, 1, n)); p = np.stack([x, y, 0*x], -1); w = p+.18*np.stack([fbm(p*2+5), fbm(p*2+9), 0*x], -1); r = np.sqrt(x*x+y*y)
    m = np.clip(1-r, 0, 1)**.9; z = m*(.35+.42*riscos(w*1.7+k*13+2))*np.clip((1-r)*4, 0, 1); guarda("Montana%d" % (k+1), np.stack([x.ravel(), y.ravel(), z.ravel()-.02], 1)*100, rejilla(n, n))
def tubo(n, E):      # E = estaciones en x: (x, [(y, z)...]) del lado derecho de abajo a arriba; se refleja y se cierra
    V, F = [], []; c = 2*len(E[0][1])
    for x, L in E: V += [(x, y, z) for y, z in L]+[(x, -y, z) for y, z in L[::-1]]
    for i in range(len(E)-1):
        for j in range(c): a, b = i*c+j, i*c+(j+1) % c; F += [(a, b+c, b), (a, a+c, b+c)]
    for i, s in ((0, 1), (len(E)-1, -1)): F += [(i*c, i*c+j, i*c+j+1)[::-s] for j in range(1, c-1)]
    V, F = np.array(V, float), np.array(F); V, F = V[F].reshape(-1, 3), np.arange(len(F)*3).reshape(-1, 3); guarda(n, V, F)      # caras planas
S = lambda x, a, h, w: (x, [(w-14, a), (w, a+10), (w, h-22), (w-7, h-5), (w-24, h)])
tubo("Coche_cuerpo", [S(-218, 42, 74, 74), S(-212, 30, 92, 84), S(-185, 26, 99, 89), S(-100, 26, 101, 91), S(60, 26, 100, 91), S(110, 26, 95, 90), S(190, 28, 82, 86), S(212, 32, 72, 80), S(219, 42, 60, 70)])
tubo("Coche_cabina", [(-150, [(78, 97), (77, 99)]), (-95, [(80, 97), (62, 141)]), (30, [(80, 97), (62, 144)]), (102, [(78, 95), (77, 97)])])
tubo("Coche_techo", [(-96, [(62, 140), (56, 145)]), (-60, [(64, 143), (54, 150)]), (0, [(64, 145), (54, 152)]), (34, [(62, 143), (56, 147)])])
