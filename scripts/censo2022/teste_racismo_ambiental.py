# -*- coding: utf-8 -*-
"""Teste de racismo ambiental desenhado na v1.15, executado com o Censo 2022
por setor. Exposicao primaria: fracao da area do setor em poligono de risco de
inundacao do IG. Populacao exposta estimada por interpolacao areal.
Modelo: regressao logistica setorial ponderada pela populacao (IRLS proprio),
controles de renda mediana do responsavel, altitude e distancia ao rio.
Sensibilidade por limiar, recorte urbano e exposicoes alternativas.
Autocorrelacao espacial: I de Moran com permutacao sobre pct de negros."""
import json, math
import numpy as np
from scipy import stats
from shapely.geometry import shape
from shapely.validation import make_valid

A = json.load(open('/home/hatch/workspace/censo2022-setores/processado/setores_atributos.json'))
E = json.load(open('/home/hatch/workspace/censo2022-setores/processado/setores_espacial.json'))
linhas = []
for cod, s in A.items():
    e = E.get(cod)
    if not e or not s.get('pop_cor_declarada'): continue
    linhas.append(dict(cod=cod, pop=s['pessoas'] or 0, branca=s['branca'] or 0, negros=s['negros'] or 0,
        pct_negros=s['pct_negros'], renda=s['renda_mediana_resp'], sit=s['situacao'],
        frac_in=e['frac_inundacao_ig'], frac_es=e['frac_escorregamento_ig'], frac_mo=e['frac_mancha_mottas_c1'],
        dist=e['dist_rio_m'], alt=e['altitude_m'], area=e['area_km2_calc']))
print("setores na analise:", len(linhas))

def razao_exposicao(L, campo):
    eb = sum(l['branca'] * l[campo] for l in L); tb = sum(l['branca'] for l in L)
    en = sum(l['negros'] * l[campo] for l in L); tn = sum(l['negros'] for l in L)
    pb, pn = eb / tb, en / tn
    rr = pn / pb
    se = math.sqrt(max(0.0, 1/max(en,1) - 1/tn + 1/max(eb,1) - 1/tb))
    lo, hi = math.exp(math.log(rr) - 1.96*se), math.exp(math.log(rr) + 1.96*se)
    tab = np.array([[en, tn-en], [eb, tb-eb]])
    chi2, p, _, _ = stats.chi2_contingency(tab)
    return dict(exp_branca_pct=round(100*pb,2), exp_negros_pct=round(100*pn,2), rr=round(rr,3),
                ic95=[round(lo,3), round(hi,3)], qui2=round(float(chi2),1), p=float(p),
                exp_branca_n=round(eb), exp_negros_n=round(en))

prim = razao_exposicao(linhas, 'frac_in'); print("INUNDACAO IG:", prim)
mo = razao_exposicao(linhas, 'frac_mo'); print("MOTTAS C1:", mo)
es = razao_exposicao(linhas, 'frac_es'); print("ESCORREGAMENTO IG:", es)

def prepara(L0, minpop=50):
    return [l for l in L0 if l['pop'] >= minpop and l['renda'] and l['alt'] is not None]

def logistica(L0, campo='frac_in', limiar=0.10, ponderar=True):
    L = prepara(L0)
    y = np.array([1.0 if l[campo] >= limiar else 0.0 for l in L])
    X = np.column_stack([np.ones(len(L)),
        np.array([l['pct_negros'] for l in L]) / 10.0,
        np.log(np.array([l['renda'] for l in L], dtype=float)),
        np.array([l['alt'] for l in L], dtype=float) / 10.0,
        np.array([l['dist'] for l in L], dtype=float) / 100.0])
    w = np.array([l['pop'] for l in L], dtype=float) if ponderar else np.ones(len(L))
    beta = np.zeros(X.shape[1])
    for _ in range(200):
        eta = np.clip(X @ beta, -30, 30); p = 1/(1+np.exp(-eta))
        Wd = w * p * (1-p)
        z = eta + (y-p)/np.maximum(p*(1-p), 1e-10)
        XtW = X.T * Wd
        novo = np.linalg.solve(XtW @ X + 1e-8*np.eye(X.shape[1]), XtW @ z)
        if np.max(np.abs(novo-beta)) < 1e-10: beta = novo; break
        beta = novo
    eta = np.clip(X @ beta, -30, 30); p = 1/(1+np.exp(-eta))
    Wd = w * p * (1-p)
    cov = np.linalg.pinv((X.T * Wd) @ X + 1e-6*np.eye(X.shape[1]))
    se = np.sqrt(np.diag(cov))
    pval = 2*(1-stats.norm.cdf(abs(beta[1]/se[1])))
    return dict(n_setores=len(L), n_expostos=int(y.sum()),
                or_pct_negros_10pp=round(float(math.exp(beta[1])),3), p_pct_negros=float(pval),
                or_renda_log=round(float(math.exp(beta[2])),3),
                or_alt_10m=round(float(math.exp(beta[3])),3), or_dist_100m=round(float(math.exp(beta[4])),3))

base = logistica(linhas, ponderar=False); print("LOGISTICA base (setor como unidade):", base)
base_pond = logistica(linhas, ponderar=True); print("LOGISTICA ponderada pop (sensibilidade):", base_pond)
sens = {}
for lim in [0.01, 0.25, 0.50]:
    try: sens[f'limiar_{lim}'] = logistica(linhas, 'frac_in', lim)
    except Exception as ex: sens[f'limiar_{lim}'] = {'erro': str(ex)[:120]}
sens['urbano'] = logistica([l for l in linhas if l['sit'] == 'Urbana'], ponderar=False)
sens['mottas'] = logistica(linhas, 'frac_mo', 0.10, ponderar=False)
for lim in [0.01, 0.25, 0.50]:
    try: sens[f'limiar_{lim}'] = logistica(linhas, 'frac_in', lim, ponderar=False)
    except Exception as ex: sens[f'limiar_{lim}'] = {'erro': str(ex)[:120]}
print("SENSIBILIDADE:", json.dumps(sens, ensure_ascii=False))

malha = json.load(open('/home/hatch/workspace/censo2022-setores/processado/setores_malha.geojson'))
geoms = {}
for f in malha['features']:
    g = shape(f['geometry']); geoms[f['properties']['setor']] = g if g.is_valid else make_valid(g)
cl = [l['cod'] for l in linhas if l['cod'] in geoms]
vals = {l['cod']: l['pct_negros'] for l in linhas}
W = {c: [] for c in cl}
for i, a in enumerate(cl):
    for b in cl[i+1:]:
        if geoms[a].intersects(geoms[b]):
            W[a].append(b); W[b].append(a)
x = np.array([vals[c] for c in cl]); idx = {c:i for i,c in enumerate(cl)}
S0 = sum(len(W[a]) for a in cl)
def moran(v):
    vm = v - v.mean()
    num = sum(vm[idx[a]]*vm[idx[b]] for a in cl for b in W[a])
    return (len(cl)/S0) * (num/float((vm**2).sum()))
I = moran(x)
rng = np.random.default_rng(42); cont = 0
for _ in range(999):
    if abs(moran(rng.permutation(x))) >= abs(I): cont += 1
p_moran = (cont+1)/1000
print(f"MORAN pct_negros: I={I:.3f} p={p_moran}")

json.dump(dict(primario_inundacao=prim, mottas_c1=mo, escorregamento=es, logistica=base, logistica_ponderada_pop=base_pond,
               sensibilidade=sens, moran_pct_negros=dict(I=round(float(I),3), p_permutacao=p_moran),
               n_setores=len(linhas)),
          open('/home/hatch/workspace/censo2022-setores/processado/teste_resultado.json','w'), ensure_ascii=False, indent=1)
print("salvo")
