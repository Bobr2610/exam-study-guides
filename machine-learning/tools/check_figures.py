#!/usr/bin/env python3
"""Check every new drawing and independently reproduce its numerical example."""
from pathlib import Path
from statistics import mean
from math import exp, log, isclose
import re
r = Path(__file__).resolve().parents[1]
names = {'q03','q04','q10','q12','q13','q14','q15','q19','q25','q26',
    'q02_residuals','q05_budgets','q05_shrink','q08_losses','q13_pr',
    'q16_tradeoff','q17_variance','q25_dbscan','q26_weights','q24_shap','q04_rates','q10_softmax','q19_validation','q23_grid'}
baseline_names = names
names = {p.stem for p in (r/'figures').glob('q*.tex')}
assert baseline_names <= names
assert len(names)==44
used = []
for p in sorted((r/'questions').glob('q*.tex')):
    used.extend(re.findall(r"\\mlfig\{(q\d+(?:_[a-z0-9_]+)?)\}",p.read_text()))
assert set(used) <= names and len(used)==len(set(used)) == 32
# Regression: points lie on fitted line.
assert all(1+2*x==y for x,y in [(0,1),(1,3),(2,5)])
# Gradient descent for (w-3)^2.
w = 0 - 0.1*2*(0-3)
assert isclose(w,.6) and isclose((w-3)**2,5.76)
# Logistic model: logit of 3:1 odds.
assert isclose(1/(1+exp(-log(3))),.75)
# Canonical SVM: w=(2,0), b=0.
assert abs(.5-(-.5))==2/2 and [2*x for x in (-.5,0,.5)]==[-1,0,1]
# Empirical ROC/AUC as the fraction of pairwise ranked positive/negative labels.
assert mean(p>n for p in (.9,.6) for n in (.7,.2))==.75
# Every block is held out once, four blocks train each fold.
assert all(sum(i!=j for j in range(5))==4 for i in range(5))
# Reduction in Gini impurity at a binary split.
g=lambda p:1-p*p-(1-p)**2
assert g(.5)-(g(.75)+g(.25))/2==.125
# Boosting residual correction.
truth=[2,6]; base=[4,4]; delta=[-1,1]
after=[a+b for a,b in zip(base,delta)]
mse=lambda p:mean((a-b)**2 for a,b in zip(truth,p))
assert after==[3,5] and (mse(base),mse(after))==(4,1)
# K-means updated centers; PCA opposite diagonal has zero projection.
assert [mean(c) for c in ((0,2),(8,10))]==[1,9]
assert all(x-y==0 for x,y in ((-1,-1),(0,0),(1,1)))
# Exact original residuals.
assert [a-b for a,b in zip([1,3],[2,1])]==[-1,2]
# Minimizers of the stated one-weight regularized problem.
for lam in (0,1,2,3,4):
    wl1=max(3-lam,0);wl2=3/(1+lam)
    assert isclose(wl2-3+lam*wl2,0,abs_tol=1e-10)
    assert (wl1==0 and lam>=3) or isclose(wl1-3+lam,0)
assert max(3-1,0)==2 and 3/(1+1)==1.5
# Unit budget boundary; ellipse/circle and diamond are genuinely different norms.
assert abs(.5)+abs(.5)==1
assert isclose((2**-.5)**2+(2**-.5)**2,1)
# Hinge and log at representative margins.
assert [max(0,1-m) for m in (-2,0,1,2)]==[3,1,0,0]
assert log(1+exp(-2))<log(2)<log(1+exp(2))
# Exact PR positives after four successive thresholds; AP not trapezoidal area.
correct=0; pr=[]
for i,y in enumerate([1,0,1,0],1):
    correct+=y;pr.append((correct/2,correct/i))
assert pr==[(.5,1),(.5,.5),(1,2/3),(1,.5)]
assert isclose(.5+1/3,5/6)
pr_with_origin=[(0,1)]+pr
trap=sum((r2-r1)*(p1+p2)/2 for (r1,p1),(r2,p2) in zip(pr_with_origin,pr_with_origin[1:]))
assert isclose(trap,19/24)
# The fourth scored observation adds only a vertical PR segment at recall=1.
# Hence the three-score prefix (+,-,+) yields the same AP and trapezoid area.
prefix=pr_with_origin[:-1]
prefix_ap=sum((r2-r1)*p2 for (r1,p1),(r2,p2) in zip(prefix,prefix[1:]))
prefix_trap=sum((r2-r1)*(p1+p2)/2 for (r1,p1),(r2,p2) in zip(prefix,prefix[1:]))
assert isclose(prefix_ap,5/6) and isclose(prefix_trap,19/24)
assert isclose(pr[-1][0],pr[-2][0])
print('PR check: three-score prefix and four-score sequence, AP=5/6, trapezoids=19/24, conventional start (0,1).')
# Zero 0–1 margin: conservative surrogate convention includes a tie.
assert [int(m<=0) for m in (-1,0,1)]==[1,1,0]
# Explicitly synthetic decomposition curve, min from derivative 1 - 9/(1+c)^2.
total=lambda c:9/(1+c)+c+1
assert total(2)==6 and 1-9/(1+2)**2==0
assert all(total(c)>=6 for c in range(7))
# Correlated base prediction variance used in the existing numerical exercise.
v=lambda B,rho:9*(rho+(1-rho)/B)
assert isclose(v(4,1/3),4.5) and v(4,0)==2.25 and v(4,1)==9
# DBSCAN neighborhood membership includes the point itself.
D=[0,.1,.2,4]
N=lambda x:[z for z in D if abs(z-x)<=.15]
assert [len(N(x)) for x in D]==[2,3,2,1]
# Unnormalized distance weights in t-SNE at d=3.
assert isclose(1/(1+3**2),.1) and isclose(exp(-9/2),.011109,rel_tol=1e-5)
assert 30+8+4-2==40
for eta,rate in ((.1,.64),(.25,.25)):
    weight=0
    for t in range(7):
        assert isclose((weight-3)**2,9*rate**t,abs_tol=1e-10)
        weight-=eta*2*(weight-3)
assert [2/4,1/4,1/4]==[.5,.25,.25]
assert min(zip([.42,.35,.38],[20,40,60]))==(.35,40)
assert len([(depth,lr) for depth in (3,6) for lr in (.01,.1,.3)])*5==30
# Additional arithmetic in the corrected edition.
# OLS with an intercept: non-zero individual residuals but zero sum.
r=[1-2,4-2,1-2]
assert r==[-1,2,-1] and sum(r)==0
# Smoothed categorical counts, different metric scales, XGBoost leaf/gain.
assert isclose((0+1)/(4+2),1/6) and isclose((2+1)/(4+2),.5)
assert isclose(.5*(4/2+16/2-36/3),-1)
assert (max(0,3-3),3/(1+3))==(0,.75)
# OPTICS: self-counting, 3rd neighbor distance and reachability in the DBSCAN example.
d=[0,.1,.2,4]; core=sorted(abs(.1-z) for z in d)[2]
assert isclose(core,.1) and all(isclose(max(core,abs(.1-z)),.1) for z in [0,.2])
# C-means example, two distances 1 and 2, fuzziness m=2.
u=[1/(1+(1/2)**2),1/(1+(2/1)**2)]
assert isclose(sum(u),1) and all(isclose(x,y) for x,y in zip(u,[.8,.2]))
# AdaGrad coordinate rate, units-invariant metrics, and λ=t possible.
assert 1/(9**.5+1e-8)<1/(4**.5+1e-8)
e=[1,-2]; assert sum((10*x)**2 for x in e)==100*sum(x*x for x in e)
assert abs(1)==1 and (1-2)+1==0
print(f'OK: {len(names)} preserved/new native vector figures; baseline example checks complete.')
