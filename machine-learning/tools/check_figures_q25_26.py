"""Recompute the synthetic geometry in figures q25–26 (no lecture data copied).
Optional --write regenerates the t-SNE scatter from deterministic exact KL optimization.
"""
from pathlib import Path
import math, itertools, sys
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
f=ROOT/'figures'

def tsne_stages():
    X=np.array([[-3,0],[-3.4,.4],[-2.8,-.4],[0,3],[-.3,3.3],[.4,2.7],[3,0],[3.4,.4],[2.8,-.4]])
    d=((X[:,None]-X[None,:])**2).sum(-1)
    p=np.exp(-d/(2*.65**2)); np.fill_diagonal(p,0)
    p/=p.sum(1,keepdims=True)
    p=(p+p.T)/(2*len(X))
    def calc(y):
        delta=y[:,None]-y[None,:]
        w=1/(1+(delta**2).sum(-1)); np.fill_diagonal(w,0)
        q=w/w.sum()
        mask=p>0
        loss=(p[mask]*np.log(p[mask]/q[mask])).sum()
        grad=4*((p-q)*w)[:,:,None]*delta
        return float(loss),grad.sum(1)
    Y=np.random.default_rng(42).normal(0,1.3,(9,2)); Y-=Y.mean(0)
    states=[Y.copy()]; losses=[calc(Y)[0]]
    for i in range(120):
        loss,g=calc(Y)
        step=20.0
        while step>1e-8:
            new=Y-step*g
            new-=new.mean(0)
            if calc(new)[0]<=loss+1e-12:break
            step/=2
        Y=new
        if i+1 in (12,120):
            states.append(Y.copy()); losses.append(calc(Y)[0])
    assert losses[0]>losses[1]>losses[2]
    return np.array(states),losses

def tsne_tex(states):
    # All panels use identical units, scaled once for typographic space.
    scale=1.15/max(abs(states).max(),1)
    out=[r'% Л, PDF 62: три стадии. Новые синтетические данные и точная KL-оптимизация в tools/check_figures_q25_26.py; не копия графика лекции.',
         r'\begin{tikzpicture}[mlfig]']
    names=['Начало','12 шагов','120 шагов']
    for i,stage in enumerate(states):
        out.extend([r'\begin{scope}[xshift='+str(i*4.4)+'cm]',
                    r'\draw[axis] (-1.35,-1.35)--(1.40,-1.35)node[right]{$z_{i1}$};',
                    r'\draw[axis] (-1.35,-1.35)--(-1.35,1.40)node[above]{$z_{i2}$};',
                    r'\node[font=\footnotesize\bfseries] at (0,1.72){'+names[i]+'};'])
        for j,(x,y) in enumerate(stage*scale):
            xy=f'({x:.4f},{y:.4f})'
            if j<3:out.append(r'\fill[mlblue] '+xy+r' circle (2.1pt);')
            elif j<6:out.append(r'\draw[mlorange,thick,fill=white] '+xy+r' circle (2.1pt);')
            else:out.append(r'\node[draw=mlteal,rectangle,fill=mltealpale,minimum size=4pt,inner sep=0pt] at '+xy+r' {};')
        out.append(r'\end{scope}')
    out.append(r'\end{tikzpicture}')
    return '\n'.join(out)+'\n'

def main():
    x=[0,2,8,10]
    # Globally optimal WCSS among contiguous partitions on the line:
    def J(g):return sum((a-sum(g)/len(g))**2 for a in g)
    opt=[]
    for k in range(1,5):
        opt.append(min(sum(J(x[a:b]) for a,b in zip((0,)+cuts,cuts+(4,))) for cuts in itertools.combinations(range(1,4),k-1)))
    assert opt==[68,4,2,0]
    assert sum((a-(1 if a<5 else 9))**2 for a in x)==4
    # DBSCAN synthetic 2-D example: two dense components and border shared between tips.
    pts=[(0,0),(.4,0),(0,.3),(0,-.3),(2.4,0),(2,0),(2.4,.3),(2.4,-.3),(1.2,0),(1.2,1.7)]
    nbr=[{j for j,q in enumerate(pts) if math.dist(p,q)<=1+1e-9} for p in pts]
    core={i for i,n in enumerate(nbr) if len(n)>=4}
    assert core==set(range(8)) and nbr[8]=={1,5,8}
    assert nbr[9]=={9} and not any(nbr[i]&set(range(4,8)) for i in range(4))
    # OPTICS exact ordering starting at point 0, MinPts=3, full search radius.
    X=[0,.1,.2,.3,2,2.4,2.8,3.2,6]
    remaining=set(range(len(X))); reach=[math.inf]*len(X); order=[]
    while remaining:
        i=min(remaining,key=lambda j:(reach[j],j)); remaining.remove(i); order.append(i)
        cd=sorted(abs(X[i]-z) for z in X)[2]
        for j in remaining:reach[j]=min(reach[j],max(cd,abs(X[i]-X[j])))
    assert order==list(range(9))
    assert np.allclose(reach[1:],[.2,.1,.1,1.7,.8,.4,.4,2.8])
    # Rings: 2-nearest-neighbour graph, exact two connected components.
    rings=np.array([(r*math.cos(2*math.pi*i/12),r*math.sin(2*math.pi*i/12)) for r in (.35,1) for i in range(12)])
    D=((rings[:,None]-rings[None,:])**2).sum(-1);np.fill_diagonal(D,np.inf)
    idx=np.argsort(D,axis=1)[:,:2]
    assert all((idx[i]//12==i//12).all() for i in range(24))
    # Laplacian: component indicators are exact zero eigenvectors.
    W=np.zeros((24,24))
    for i,row in enumerate(idx):W[i,row]=1
    assert np.array_equal(W,W.T)
    L=np.eye(24)-W/2
    U=np.zeros((24,2)); U[:12,0]=1/math.sqrt(12);U[12:,1]=1/math.sqrt(12)
    assert np.allclose(L@U,0) and np.allclose(U.T@U,np.eye(2))
    # Complete-linkage dendrogram: pair heights 2,2; final height 10.
    assert max(abs(a-b) for a in (0,2) for b in (8,10))==10
    # Numeric silhouette of all four points.
    S=[]
    for i,a in enumerate(x):
        own=[b for j,b in enumerate(x) if j!=i and j//2==i//2]
        alt=[b for j,b in enumerate(x) if j//2!=i//2]
        aa=sum(abs(a-b) for b in own)/len(own);bb=sum(abs(a-b) for b in alt)/len(alt)
        S.append((bb-aa)/max(aa,bb))
    assert np.allclose(S,[7/9,5/7,5/7,7/9])
    # PCA and shown weights.
    X=np.array([[-1,-1],[0,0],[1,1]]);assert np.allclose(np.linalg.eigvalsh(np.cov(X.T)),[0,2])
    assert np.allclose(X@np.array([1,1])/math.sqrt(2),[-math.sqrt(2),0,math.sqrt(2)])
    assert abs(math.exp(-4.5)-.011109)<1e-6
    Ts,losses=tsne_stages(); expected=tsne_tex(Ts)
    dest=f/'q26_tsne.tex'
    if '--write' in sys.argv:dest.write_text(expected)
    else:assert dest.read_text()==expected, 't-SNE plot no longer matches deterministic optimization'
    # UMAP neighbor weights schematic: rho=.3 and sigma=.3; d=.3 ->1, d=.6 -> exp(-1)
    assert math.isclose(math.exp(-max(0,.3-.3)/.3),1)
    assert math.isclose(math.exp(-max(0,.6-.3)/.3),math.exp(-1))
    print('q25–26: WCSS, DBSCAN, OPTICS, spectral, dendrogram, silhouette, PCA, t-SNE, UMAP verified; KL stages=',losses)
if __name__=='__main__':main()
