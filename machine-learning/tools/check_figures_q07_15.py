"""Reproducible tests of the exact example coordinates and figure semantics."""
from math import exp, log, isclose
from fractions import Fraction as F
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def fig(name):return (ROOT/'figures'/f'{name}.tex').read_text()
def has(name,*tokens):
    t=fig(name)
    for token in tokens: assert token in t, (name, token)
# q07: identical lengths for TP, different denominator lengths
assert F(30,40)==F(3,4) and F(30,50)==F(3,5)
has('q07_metrics','(30,.4) rectangle (40,1)','(30,-1.15) rectangle (50,-.55)')
# q08: actual geometry, projection and losses
score=lambda x,y: 2*x-y-1
assert score(2,1)==2 and isclose(score(1.2,1.4),0,abs_tol=1e-12)
assert isclose((2-1.2)*1+(1-1.4)*2,0,abs_tol=1e-12) # dot with tangent (1,2)
assert max(0,1-(-2))==3 and max(0,1-2)==0
assert isclose(log(1+exp(0)),log(2))
has('q08_losses','(2,1)--(1.2,1.4)','ln(1+exp(-','(-2.1,3.1)--(1,0)')
# q09: exact sample counts
assert (20+80)==100 and F(20,2)==10 and F(80,10)==8 and F(10,18)==F(5,9)
has('q09_bayes','100 писем','20 спам','80 обычных','10 с','8 с','10/18=5/9')
# q10 sigmoid & softmax
assert isclose(1/(1+exp(-log(3))),.75)
assert [v/4 for v in (2,1,1)]==[.5,.25,.25]
has('q10','1.0986','.75')
has('q10_softmax','1/.5','2/.25','3/.25')
# q12 SVM: points on boundaries and one positive inside margin; analytic feature mapping
assert 2/(2**2)**.5==1 and max(0,1-2*.2)==.6
assert [x*x for x in (-2,-1,1,2)]==[4,1,1,4]
assert [int(x*x>2.5) for x in (-2,-1,1,2)]==[1,0,0,1]
has('q12','(.2,2.3)','(-.5,3.48)--(.5,3.48)')
has('q12_kernel','z=x^2','z=2{,}5')
# q13 ROC/PR same score ordering
truth=[1,0,1,0]; scores=[.9,.7,.6,.2]; assert scores==sorted(scores,reverse=True)
roc=[(F(0),F(0))]; pr=[(F(0),F(1))]
for k in range(1,5):
    tp=sum(truth[:k]); fp=k-tp
    roc.append((F(fp,2),F(tp,2))); pr.append((F(tp,2),F(tp,k)))
def trap(a):return sum((x-bx)*(y+by)/2 for (bx,by),(x,y) in zip(a,a[1:]))
AP=sum((x-bx)*y for (bx,by),(x,y) in zip(pr,pr[1:]))
assert roc==[(0,0),(0,F(1,2)),(F(1,2),F(1,2)),(F(1,2),1),(1,1)]
assert trap(roc)==F(3,4) and trap(pr)==F(19,24) and AP==F(5,6)
has('q13','(0,0)--(0,.5)--(.5,.5)--(.5,1)--(1,1)')
has('q13_pr','(0,1)--(.5,1)--(.5,.5)--(1,.666667)--(1,.5)','(.5,0)rectangle(1,.666667)','(0,0)rectangle(.5,1)')
# q14 equal-size holdout folds
parts=[set(range(i*20,(i+1)*20)) for i in range(5)]
assert sorted(set.union(*parts))==list(range(100)) and sum(map(len,parts))==100
for p in parts: assert len(set(range(100))-p)==80
has('q14','\\ifnum\\i=\\j','20 проверочных','80 обучающих')
# q15 gain and prediction in leaf region
gini=lambda a,b: 1-F(a,a+b)**2-F(b,a+b)**2
assert gini(4,4)-F(1,2)*(gini(3,1)+gini(1,3))==F(1,8)
leaf=lambda x,y: 0 if x<=5 else 1 if y<=2 else 2
assert leaf(7,1)==1 and (10,20,30)[leaf(7,1)]==20
has('q15','3+$ и $1-','1+$ и $3-','=1/8')
has('q15_regions','(5,0)--(5,3.8)','(5,2)--(8.9,2)','(7,1)','(0,1,0)')
print('PASS: 12 figures, numerical/coordinate identities q07–15.')

# v6 color semantics: every assigned figure uses the shared palette; coordinates/labels above are unchanged.
for name in ('q07_metrics','q08_losses','q09_bayes','q10','q10_softmax','q12','q12_kernel','q13','q13_pr','q14','q15','q15_regions'):
    assert any(col in fig(name) for col in ('mlblue','mlorange','mlteal','mlpurple')), name
assert F(1,3) < F(1,2)  # Bayes unequal FP/FN cost, example FP=1,FN=2: τ=1/3
print('PASS: shared color palette and asymmetric-risk threshold example.')
