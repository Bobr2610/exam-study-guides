"""Reproduce the geometry and numbers in ML redrawn early figures; no lecture datasets are claimed."""
from math import cosh, log, sqrt, isclose
from fractions import Fraction as F
import numpy as np
from pathlib import Path
r=Path(__file__).resolve().parents[1]
# q02 exact analytic loss functions: Huber at and beyond δ=1, log-cosh even, growth.
Huber=lambda e: e*e/2 if abs(e)<=1 else abs(e)-.5
assert Huber(1)==.5 and Huber(2)==1.5
for e in [-2,-1,0,1,2]:
    assert isclose(log(cosh(e)),log(cosh(-e))) and Huber(e)==Huber(-e)
assert 2**2>abs(2) and isclose(log(cosh(0)),0)
# q03 exact least-squares lines, including a new outlier.
for xs,ys,expect in [([0,1,2],[1,3,5],(1,2)),([0,1,2,3],[1,3,5,15],(-.6,4.4))]:
    b,w=np.linalg.lstsq(np.c_[np.ones(len(xs)),xs],ys,rcond=None)[0]
    assert np.allclose([b,w],expect)
# q04 exact GD path, q04_rates uses same recurrences for steps .1 and .25.
for t in range(7):
    w=3*(1-.8**t)
    assert isclose((w-3)**2,9*.64**t)
# q04_contours, transformed spaces explain conditioning, same level curves.
w=np.array([1.,1.2]);u=np.array([3.,1.2])
for t in range(7):
    assert np.allclose(w,[(-.62)**t,1.2*.82**t])
    assert np.allclose(u,[3*.82**t,1.2*.82**t])
    w-=.18*np.array([9*w[0],w[1]])
    u-=.18*u
for a in [.5,.9,1.2]:
    assert isclose(9*a*a,(3*a)**2)
# q05_budgets: projection onto L1 diamond and L2 unit ball.
c=np.array([.55,1.65]); lasso=np.array([0.,1.]);ridge=c/np.linalg.norm(c)
assert c[1]-c[0]>1 and sum(abs(lasso))==1 and isclose(np.linalg.norm(ridge),1)
assert np.allclose(ridge,[.316227766,.948683298],atol=1e-8)
assert round(ridge[0],2)==.32 and round(ridge[1],2)==.95
# Dense boundary check against candidate solutions.
loss=lambda v:sum((c-v)**2)
theta=np.linspace(0,2*np.pi,10001);dirs=np.stack([np.cos(theta),np.sin(theta)],1)
assert min(map(loss,dirs))>=loss(ridge)-1e-9
dirs/=np.abs(dirs).sum(1)[:,None]
assert min(map(loss,dirs))>=loss(lasso)-1e-9
# q05_overfit exact same seven points and displayed polynomial coefficients.
x=np.array([-2,-1.3,-.6,.1,.8,1.5,2]);e=np.array([.35,-.6,.5,-.55,.65,-.45,.3]);y=x*x+e
assert np.allclose(y,[4.35,1.09,.86,-.54,1.29,1.8,4.3])
coeff=[ [.05464602,1.87466814],[1.04778597,.01002239,-.06054851],[.47487082,-.15786691,-2.70890297,.74212114,4.45380293,-.45511398,-.53949676] ]
test=np.linspace(-2,2,201);errors=[]
for k,c in zip([1,2,6],coeff):
    np.testing.assert_allclose(np.polyfit(x,y,k),c,atol=1e-7)
    errors.append(np.mean((np.polyval(c,test)-test**2)**2))
assert errors[1]<errors[0] and errors[1]<errors[2]
assert np.max(np.abs(np.polyval(coeff[-1],x)-y))<1e-5
# q06_scaling fixed train parameters, never recalculated on test.
train=np.array([[100,.5],[200,1],[400,1.5],[500,2]])
lo,hi=train.min(0),train.max(0)
assert np.allclose((train-lo)/(hi-lo),[[0,0],[.25,1/3],[.75,2/3],[1,1]])
assert np.allclose((np.array([600,2])-lo)/(hi-lo),[1.25,1])
print('OK: q01–06 visual formulas, fitted lines, optimization trajectories, constraints, interpolation, and scaling.')
# v6 optimizer indexing: t=0 denotes initial parameter; after gradient g0,
# Adam has one update and therefore uses the exponent 1 (not 0).
g0=np.array([2.,-3.]);b1,b2=.9,.999;m0=np.zeros(2);v0=np.zeros(2)
m1=b1*m0+(1-b1)*g0;v1=b2*v0+(1-b2)*g0*g0
assert np.allclose(m1/(1-b1),g0) and np.allclose(v1/(1-b2),g0*g0)
assert isclose(m1[0]/(1-b1**1),2.) and isclose(v1[0]/(1-b2**1),4.)
print('Adam first scalar component, g0=+2: mhat1=2, vhat1=4; bias-correction exponent 1.')
g1=np.array([1.,4.]);m2=b1*m1+(1-b1)*g1;v2=b2*v1+(1-b2)*g1*g1
assert np.allclose(m2/(1-b1**2),(b1*g0+g1)/(1+b1))
assert np.allclose(v2/(1-b2**2),(b2*g0*g0+g1*g1)/(1+b2))
# Ridge normalization: R(w)=||w||²/2, LASSO=||w||_1.
for lam in [0,.5,1,3]:
    opt=3/(1+lam)
    assert isclose((opt-3)+lam*opt,0,abs_tol=1e-12)
# Ordinary versus augmented design are different matrices; MНК residual sum identity.
X=np.array([[0.],[1.],[2.],[3.]])
X_aug=np.c_[np.ones(4),X];y=np.array([1,3,5,15])
theta=np.linalg.lstsq(X_aug,y,rcond=None)[0];e=y-X_aug@theta
assert X.shape==(4,1) and X_aug.shape==(4,2) and np.allclose(theta,[-.6,4.4])
assert np.allclose(X_aug.T@e,0) and abs(e.sum())<1e-10
print('OK v6: zero-based optimizer indexing, normalized L2, distinct X and augmented X.')
